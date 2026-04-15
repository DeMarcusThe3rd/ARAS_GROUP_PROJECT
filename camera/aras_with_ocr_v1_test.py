import time
import cv2
import numpy as np
from hailo_platform import (
    HEF, HailoStreamInterface,
    ConfigureParams, InferVStreams,
    InputVStreamParams, OutputVStreamParams
)
from picamera2.devices import Hailo

from paddle_ocr_utils import (
    resize_with_padding,
    ocr_eval_postprocess,
    det_postprocess
)

# ---------------------------------------------
# CONFIG
# ---------------------------------------------
DET_HEF_PATH = "best.hef"
OCR_DET_HEF  = "hailo8l/ocr_det.hef"
OCR_REC_HEF  = "hailo8l/ocr.hef"

CONF_THRESHOLD = 0.4

LABELS = [
    'bus', 'car', 'person', 'rider', 'motorcycle',
    'truck', 'bump sign', 'speed limit sign', 'berhenti sign', 'bump'
]

MODEL_INPUT_SIZE = (640, 640)

OCR_DET_W = 960
OCR_DET_H = 544

MIN_CROP_W = 100
MIN_CROP_H = 100


# ---------------------------------------------
# LETTERBOX
# ---------------------------------------------
def letterbox(img, new_shape=(640, 640)):
    h, w = img.shape[:2]
    new_h, new_w = new_shape

    scale = min(new_h / h, new_w / w)
    nw, nh = int(w * scale), int(h * scale)

    resized = cv2.resize(img, (nw, nh))

    canvas = np.full((new_h, new_w, 3), 114, dtype=np.uint8)

    pad_x = (new_w - nw) // 2
    pad_y = (new_h - nh) // 2

    canvas[pad_y:pad_y+nh, pad_x:pad_x+nw] = resized

    return canvas, scale, pad_x, pad_y


def scale_coords(x1, y1, x2, y2, scale, pad_x, pad_y, orig_w, orig_h):
    x1 = int((x1 * 640 - pad_x) / scale)
    y1 = int((y1 * 640 - pad_y) / scale)
    x2 = int((x2 * 640 - pad_x) / scale)
    y2 = int((y2 * 640 - pad_y) / scale)

    return (
        max(0, min(x1, orig_w)),
        max(0, min(y1, orig_h)),
        max(0, min(x2, orig_w)),
        max(0, min(y2, orig_h))
    )


# ---------------------------------------------
# LOAD OCR
# ---------------------------------------------
def load_ocr_models(hailo):
    target = hailo.TARGET

    # DET
    det_hef = HEF(OCR_DET_HEF)
    det_group = target.configure(
        det_hef,
        ConfigureParams.create_from_hef(det_hef, HailoStreamInterface.PCIe)
    )[0]

    det_in  = det_group.get_input_vstream_infos()[0].name
    det_out = det_group.get_output_vstream_infos()[0].name

    # REC
    rec_hef = HEF(OCR_REC_HEF)
    rec_group = target.configure(
        rec_hef,
        ConfigureParams.create_from_hef(rec_hef, HailoStreamInterface.PCIe)
    )[0]

    rec_in  = rec_group.get_input_vstream_infos()[0].name
    rec_out = rec_group.get_output_vstream_infos()[0].name

    return det_group, det_in, det_out, rec_group, rec_in, rec_out


# ---------------------------------------------
# OCR
# ---------------------------------------------
def run_ocr_det(crop, det_group, det_in, det_out):
    resized = resize_with_padding(crop, OCR_DET_H, OCR_DET_W)
    batch = np.expand_dims(resized, 0)

    with InferVStreams(
        det_group,
        InputVStreamParams.make_from_network_group(det_group),
        OutputVStreamParams.make_from_network_group(det_group)
    ) as pipe:
        result = pipe.infer({det_in: batch})

    heatmap = result[det_out][0]
    return det_postprocess(heatmap, crop, OCR_DET_H, OCR_DET_W)


def run_ocr_rec(crop, rec_group, rec_in, rec_out):
    padded = resize_with_padding(crop, 48, 320).astype(np.uint8)
    batch = np.expand_dims(padded, 0)

    with InferVStreams(
        rec_group,
        InputVStreamParams.make_from_network_group(rec_group),
        OutputVStreamParams.make_from_network_group(rec_group)
    ) as pipe:
        result = pipe.infer({rec_in: batch})

    raw = np.array(result[rec_out]).astype(np.float32)

    info = rec_group.get_output_vstream_infos()[0]
    raw = (raw - info.quant_info.qp_zp) * info.quant_info.qp_scale

    raw = raw[0, 0]

    try:
        text, conf = ocr_eval_postprocess(raw)[0]
    except:
        return "", 0.0

    return text, conf


def read_speed(crop, det_group, det_in, det_out,
               rec_group, rec_in, rec_out):

    if crop is None or crop.size == 0:
        return "", 0.0

    crops, _ = run_ocr_det(crop, det_group, det_in, det_out)

    best_text, best_conf = "", 0.0

    for tc in crops:
        if tc.shape[1] < 40 or tc.shape[0] < 20:
            continue

        tc = cv2.cvtColor(tc, cv2.COLOR_RGB2BGR)
        text, conf = run_ocr_rec(tc, rec_group, rec_in, rec_out)

        digits = ''.join(c for c in text if c.isdigit())

        if len(digits) > len(best_text) or conf > best_conf:
            best_text, best_conf = digits, conf

    return best_text, best_conf


# ---------------------------------------------
# PROCESS FRAME
# ---------------------------------------------
def process_frame(frame, hailo, ocr_models):
    det_group, det_in, det_out, rec_group, rec_in, rec_out = ocr_models

    h, w = frame.shape[:2]

    frame_ai, scale, pad_x, pad_y = letterbox(frame)

    results = hailo.run_async(frame_ai).result()

    for class_id, detections in enumerate(results):
        for det in detections:
            y1, x1, y2, x2, score = det

            if score < CONF_THRESHOLD:
                continue

            label = LABELS[class_id]

            ix1, iy1, ix2, iy2 = scale_coords(
                x1, y1, x2, y2,
                scale, pad_x, pad_y,
                w, h
            )

            cv2.rectangle(frame, (ix1, iy1), (ix2, iy2), (0,255,0), 2)

            if label == "speed limit sign":
                crop = frame[iy1:iy2, ix1:ix2]

                speed, conf = read_speed(
                    crop,
                    det_group, det_in, det_out,
                    rec_group, rec_in, rec_out
                )

                if speed:
                    cv2.putText(frame, f"{speed} km/h",
                                (ix1, iy2+20),
                                cv2.FONT_HERSHEY_SIMPLEX,
                                0.7, (0,255,255), 2)

    return frame


# ---------------------------------------------
# IMAGE MODE
# ---------------------------------------------
def run_image(input_path, output_path):
    frame = cv2.imread(input_path)

    with Hailo(DET_HEF_PATH) as hailo:
        ocr_models = load_ocr_models(hailo)

        out = process_frame(frame, hailo, ocr_models)

    cv2.imwrite(output_path, out)
    print("Saved:", output_path)


# ---------------------------------------------
# VIDEO MODE
# ---------------------------------------------
def run_video(input_path, output_path):
    cap = cv2.VideoCapture(input_path)

    w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    fps = cap.get(cv2.CAP_PROP_FPS)

    out_vid = cv2.VideoWriter(
        output_path,
        cv2.VideoWriter_fourcc(*'mp4v'),
        fps, (w, h)
    )

    with Hailo(DET_HEF_PATH) as hailo:
        ocr_models = load_ocr_models(hailo)

        while True:
            ret, frame = cap.read()
            if not ret:
                break

            out = process_frame(frame, hailo, ocr_models)
            out_vid.write(out)

    cap.release()
    out_vid.release()
    print("Saved:", output_path)


# ---------------------------------------------
# MAIN
# ---------------------------------------------
if __name__ == "__main__":

    MODE = "video"   # "image" or "video"

    if MODE == "image":
        run_image("input.jpg", "output.jpg")

    elif MODE == "video":
        run_video("air itam lane.mp4", "air itam lane output.mp4")