import time
import os
import cv2
import numpy as np
from picamera2 import Picamera2
from picamera2.devices import Hailo
from libcamera import Transform
from hailo_platform import (
    HEF, HailoStreamInterface,
    ConfigureParams, InferVStreams,
    InputVStreamParams, OutputVStreamParams
)
from paddle_ocr_utils import (
    resize_with_padding,
    ocr_eval_postprocess,
    det_postprocess
)

# ---------------------------------------------
# CONFIGURATION
# ---------------------------------------------
DET_HEF_PATH    = "best.hef"
OCR_DET_HEF     = "hailo8l/ocr_det.hef"   # DBNet -- finds text region in crop
OCR_REC_HEF     = "hailo8l/ocr.hef"        # CRNN  -- reads the text

CONF_THRESHOLD  = 0.4

LABELS = [
    'bus', 'car', 'person', 'rider', 'motorcycle',
    'truck', 'bump sign', 'speed limit sign', 'berhenti sign', 'bump'
]

# DBNet input size (check your ocr_det.hef -- usually 960x544 or 640x640)
OCR_DET_W = 960
OCR_DET_H = 544

# Node names -- auto-discovered at startup, these are just defaults
REC_INPUT_NODE  = "simplified/input_layer1"
REC_OUTPUT_NODE = "simplified/ew_mult_softmax3"
DET_OCR_INPUT   = "ocr_det/input_layer1"
DET_OCR_OUTPUT  = "ocr_det/deconv2"

MIN_CROP_W     = 100
MIN_CROP_H     = 100
CROP_DEBUG_DIR = "/home/pi/aras_project_codes/camera/sign_crops"

# Camera native resolution
CAM_W = 1920
CAM_H = 1080

# YOLO model input size
MODEL_INPUT_SIZE = (640, 640)


# ---------------------------------------------
# LETTERBOX RESIZE
# ---------------------------------------------
def letterbox(img, new_shape=(640, 640), color=(114, 114, 114)):
    """
    Resize image to new_shape with letterboxing (maintains aspect ratio).
    Pads with grey borders to fill remaining space.

    Returns:
        resized  : letterboxed image of shape (new_h, new_w, 3)
        scale_r  : single scale ratio applied to both axes
        (pad_left, pad_top) : pixel padding added on left and top sides
    """
    h, w = img.shape[:2]
    new_h, new_w = new_shape

    # Compute uniform scale so image fits inside new_shape
    scale_r = min(new_h / h, new_w / w)

    # New dimensions after scaling (before padding)
    unpad_w = int(round(w * scale_r))
    unpad_h = int(round(h * scale_r))

    # Resize maintaining aspect ratio
    resized = cv2.resize(img, (unpad_w, unpad_h), interpolation=cv2.INTER_LINEAR)

    # Total padding needed
    dw = new_w - unpad_w
    dh = new_h - unpad_h

    # Split padding evenly on both sides (centre the image)
    dw /= 2
    dh /= 2

    top    = int(round(dh - 0.1))
    bottom = int(round(dh + 0.1))
    left   = int(round(dw - 0.1))
    right  = int(round(dw + 0.1))

    resized = cv2.copyMakeBorder(
        resized, top, bottom, left, right,
        cv2.BORDER_CONSTANT, value=color
    )

    return resized, scale_r, (left, top)


def letterbox_coords_to_original(nx1, ny1, nx2, ny2,
                                  scale_r, pad_left, pad_top,
                                  orig_w, orig_h):
    """
    Convert normalised coordinates (0-1) from the letterboxed model input
    back to pixel coordinates in the original (unpadded, unscaled) image.

    Args:
        nx1, ny1, nx2, ny2 : normalised box coords relative to MODEL_INPUT_SIZE
        scale_r            : scale ratio returned by letterbox()
        pad_left, pad_top  : padding offsets returned by letterbox()
        orig_w, orig_h     : original image dimensions (e.g. 1920, 1080)

    Returns:
        ix1, iy1, ix2, iy2 : pixel coords clamped to [0, orig_w/orig_h]
    """
    model_w, model_h = MODEL_INPUT_SIZE

    # Scale normalised coords to letterboxed pixel space
    px1 = nx1 * model_w
    py1 = ny1 * model_h
    px2 = nx2 * model_w
    py2 = ny2 * model_h

    # Remove padding offset
    px1 -= pad_left
    py1 -= pad_top
    px2 -= pad_left
    py2 -= pad_top

    # Scale back to original image dimensions
    ix1 = int(px1 / scale_r)
    iy1 = int(py1 / scale_r)
    ix2 = int(px2 / scale_r)
    iy2 = int(py2 / scale_r)

    # Clamp to frame bounds
    ix1 = max(0, min(ix1, orig_w))
    iy1 = max(0, min(iy1, orig_h))
    ix2 = max(0, min(ix2, orig_w))
    iy2 = max(0, min(iy2, orig_h))

    return ix1, iy1, ix2, iy2


# ---------------------------------------------
# LOAD OCR MODELS ON SHARED DEVICE
# ---------------------------------------------
def load_ocr_models(hailo_device):
    """
    Load both OCR HEFs onto the same VDevice that picamera2's Hailo wrapper owns.
    Returns (det_group, rec_group) with node names auto-discovered.
    """
    target = hailo_device.TARGET

    # --- DBNet (text detector) ---
    det_hef    = HEF(OCR_DET_HEF)
    det_params = ConfigureParams.create_from_hef(
        hef=det_hef, interface=HailoStreamInterface.PCIe)
    det_group  = target.configure(det_hef, det_params)[0]

    det_in  = det_group.get_input_vstream_infos()[0].name
    det_out = det_group.get_output_vstream_infos()[0].name
    print(f"[OCR-DET] input={det_in}  output={det_out}")

    # --- CRNN (text recogniser) ---
    rec_hef    = HEF(OCR_REC_HEF)
    rec_params = ConfigureParams.create_from_hef(
        hef=rec_hef, interface=HailoStreamInterface.PCIe)
    rec_group  = target.configure(rec_hef, rec_params)[0]

    rec_in  = rec_group.get_input_vstream_infos()[0].name
    rec_out = rec_group.get_output_vstream_infos()[0].name
    print(f"[OCR-REC] input={rec_in}  output={rec_out}")

    return det_group, det_in, det_out, rec_group, rec_in, rec_out


# ---------------------------------------------
# TWO-STAGE OCR
# ---------------------------------------------
def run_ocr_det(crop_rgb, det_group, det_in, det_out):
    """
    Stage 1 -- DBNet: find text regions inside the sign crop.
    Returns list of rectified sub-crops and their boxes.
    """
    # Resize to DBNet input size
    resized = resize_with_padding(
        crop_rgb,
        target_height=OCR_DET_H,
        target_width=OCR_DET_W
    )
    batch   = np.expand_dims(resized, axis=0)

    in_p  = InputVStreamParams.make_from_network_group(det_group)
    out_p = OutputVStreamParams.make_from_network_group(det_group)

    with InferVStreams(det_group, in_p, out_p) as pipe:
        result = pipe.infer({det_in: batch})

    raw_heatmap = result[det_out][0]   # strip batch dim → (H, W, C) or (H, W)

    # det_postprocess handles heatmap → cropped text regions
    text_crops, boxes = det_postprocess(
        raw_heatmap, crop_rgb, OCR_DET_H, OCR_DET_W)
    print("heatmap shape:", raw_heatmap.shape)

    return text_crops, boxes


def run_ocr_rec(text_crop, rec_group, rec_in, rec_out):
    padded = resize_with_padding(text_crop, target_height=48, target_width=320)
    padded = padded.astype(np.uint8)
    batch  = np.expand_dims(padded, axis=0)

    in_p  = InputVStreamParams.make_from_network_group(rec_group)
    out_p = OutputVStreamParams.make_from_network_group(rec_group)

    with InferVStreams(rec_group, in_p, out_p) as pipe:
        result = pipe.infer({rec_in: batch})

    raw = result[rec_out]
    if raw is None or np.array(raw).size == 0:
        return "", 0.0

    raw_arr = np.array(raw).astype(np.float32)

    # Dequantize from uint8
    out_info = rec_group.get_output_vstream_infos()[0]
    scale = out_info.quant_info.qp_scale
    zp    = out_info.quant_info.qp_zp
    raw_arr = (raw_arr - zp) * scale

    # Softmax over class dimension (axis=-1)
    e = np.exp(raw_arr - raw_arr.max(axis=-1, keepdims=True))
    raw_arr = e / e.sum(axis=-1, keepdims=True)

    # Strip batch/channel dims → (40, 97)
    raw_arr = raw_arr[0, 0]

    print(f"After dequant: min={raw_arr.min():.3f}, max={raw_arr.max():.3f}")

    try:
        text, conf = ocr_eval_postprocess(raw_arr)[0]
    except (ValueError, IndexError) as ex:
        print(f"postprocess failed: {ex}")
        return "", 0.0

    return text, float(conf)


def read_speed(crop_rgb, det_group, det_in, det_out,
               rec_group, rec_in, rec_out):
    """
    Full two-stage pipeline:
      1. DBNet detects the number region inside the sign crop
      2. CRNN reads digits from each detected region
    Returns (best_digits, confidence).
    """
    if crop_rgb is None or crop_rgb.size == 0:
        return "", 0.0
    h, w = crop_rgb.shape[:2]
    if w < MIN_CROP_W or h < MIN_CROP_H:
        return "", 0.0

    # Stage 1: detect text regions
    try:
        text_crops, boxes = run_ocr_det(crop_rgb, det_group, det_in, det_out)
    except Exception as e:
        print(f"[OCR-DET error] {e}")
        return "", 0.0

    if not text_crops:
        print(f"[OCR-DET] no text regions found in {w}x{h} crop")
        return "", 0.0

    print(f"[OCR-DET] found {len(text_crops)} text region(s)")

    # Stage 2: read each region, keep best digit result
    best_digits = ""
    best_conf   = 0.0

    for i, tc in enumerate(text_crops):
        th, tw = tc.shape[:2]

        # Filter bad regions
        if tw < 40 or th < 20:
            print(f"[SKIP] bad shape: {tw}x{th}")
            continue

        # Upscale small crops
        if th < 32:
            scale = 32 / th
            tc = cv2.resize(tc, (int(tw * scale), 32))

        # DEBUG
        #cv2.imshow(f"crop_{i}", tc)
        cv2.waitKey(1)

        tc_bgr = cv2.cvtColor(tc, cv2.COLOR_RGB2BGR)
        text, conf = run_ocr_rec(tc_bgr, rec_group, rec_in, rec_out)

        digits = ''.join(c for c in text if c.isdigit())
        print(f"[OCR-REC] region {i}: raw='{text}' digits='{digits}' conf={conf:.2f}")

        if len(digits) > len(best_digits) or (
            len(digits) == len(best_digits) and conf > best_conf
        ):
            best_digits = digits
            best_conf = conf

    return best_digits, best_conf


def annotate_speed(frame, x1, y1, x2, y2, speed_text, conf):
    label = f"LIMIT: {speed_text} km/h ({conf:.0%})"
    (tw, th), _ = cv2.getTextSize(label, cv2.FONT_HERSHEY_DUPLEX, 0.75, 2)
    cv2.rectangle(frame, (x1, y2 + 2), (x1 + tw + 8, y2 + th + 14), (0, 0, 200), -1)
    cv2.putText(frame, label, (x1 + 4, y2 + th + 8),
                cv2.FONT_HERSHEY_DUPLEX, 0.75, (255, 255, 255), 2, cv2.LINE_AA)


# ---------------------------------------------
# MAIN GENERATOR
# ---------------------------------------------
def run_aras_live():
    picam2 = Picamera2()
    config = picam2.create_preview_configuration(
        main={"size": (CAM_W, CAM_H), "format": "RGB888"}
    )
    config["transform"] = Transform(hflip=True, vflip=True)
    picam2.configure(config)
    picam2.start()

    print("ARAS System Live -- press 'q' to quit.")

    with Hailo(DET_HEF_PATH) as hailo:
        det_group, det_in, det_out, \
        rec_group, rec_in, rec_out = load_ocr_models(hailo)

        try:
            while True:
                full_frame = picam2.capture_array()

                # --------------------------------------------------
                # Letterbox resize: preserves aspect ratio of 1920x1080
                # → adds grey bars top/bottom inside 640x640 frame.
                # scale_r and pad offsets are needed to map boxes back.
                # --------------------------------------------------
                frame_ai, scale_r, (pad_left, pad_top) = letterbox(
                    full_frame, MODEL_INPUT_SIZE
                )

                t0      = time.time()
                results = hailo.run_async(frame_ai).result()
                fps     = 1.0 / (time.time() - t0)

                current_dets = []

                for class_id, detections in enumerate(results):
                    for det in detections:
                        y1, x1, y2, x2, score = det
                        if score < CONF_THRESHOLD:
                            continue
                        if class_id >= len(LABELS):
                            continue

                        label = LABELS[class_id]

                        # ------------------------------------------
                        # Map normalised coords from letterboxed space
                        # back to original 1920x1080 pixel coords
                        # ------------------------------------------
                        ix1, iy1, ix2, iy2 = letterbox_coords_to_original(
                            x1, y1, x2, y2,
                            scale_r, pad_left, pad_top,
                            CAM_W, CAM_H
                        )

                        current_dets.append({
                            "label": label,
                            "box":   [ix1, iy1, ix2, iy2],
                            "score": float(score)
                        })

                        color = (0, 215, 255) if label == 'speed limit sign' else (0, 255, 0)
                        cv2.rectangle(full_frame, (ix1, iy1), (ix2, iy2), color, 2)
                        cv2.putText(full_frame, f"{label} {score:.2f}",
                                    (ix1, iy1 - 10),
                                    cv2.FONT_HERSHEY_SIMPLEX, 0.7, color, 2)

                        if label == 'speed limit sign':
                            crop = full_frame[
                                max(0, iy1):min(CAM_H, iy2),
                                max(0, ix1):min(CAM_W, ix2)
                            ]
                            ch, cw = crop.shape[:2] if crop.size > 0 else (0, 0)

                            # Save full crop for debugging
                            # if crop.size > 0:
                            #     os.makedirs(CROP_DEBUG_DIR, exist_ok=True)
                            #     ts = int(time.time() * 1000)
                            #     cv2.imwrite(
                            #         os.path.join(CROP_DEBUG_DIR,
                            #                      f"full_{ts}_{cw}x{ch}.jpg"),
                            #         cv2.cvtColor(crop, cv2.COLOR_RGB2BGR))

                            speed, conf = read_speed(
                                crop,
                                det_group, det_in, det_out,
                                rec_group, rec_in, rec_out)

                            if speed:
                                annotate_speed(full_frame, ix1, iy1, ix2, iy2,
                                               speed, conf)
                                print(f"Speed limit: {speed} km/h  (conf={conf:.0%})")
                            else:
                                cv2.putText(full_frame, "SIGN - reading...",
                                            (ix1, iy2 + 20),
                                            cv2.FONT_HERSHEY_SIMPLEX,
                                            0.6, (0, 215, 255), 2)

                cv2.putText(full_frame, f"FPS: {fps:.1f}",
                            (10, 40), cv2.FONT_HERSHEY_DUPLEX,
                            1.0, (255, 255, 255), 2)

                yield full_frame, current_dets, frame_ai

        except Exception as e:
            print(f"System error: {e}")
            raise
        finally:
            picam2.stop()
            cv2.destroyAllWindows()


# ---------------------------------------------
# ENTRY POINT
# ---------------------------------------------
if __name__ == "__main__":
    for frame, detections, frame_ai in run_aras_live():

        for obj in detections:
            if obj['label'] == 'berhenti sign':
                print("STOP SIGN DETECTED -- triggering braking logic...")

        cv2.imshow("ARAS Live Dashboard", frame)
        # cv2.imshow("HAILO_AI Frame", frame_ai)

        if cv2.waitKey(1) & 0xFF == ord('q'):
            break