import cv2
import numpy as np
import time
from picamera2 import Picamera2
from libcamera import Transform

# ---------------- CAMERA SETUP ----------------
picam2 = Picamera2()
config = picam2.create_preview_configuration(
    main={"size": (640, 360), "format": "RGB888"}  # Lower res = faster
)
config["transform"] = Transform(hflip=True, vflip=True)
picam2.configure(config)
picam2.start()

prev_time = 0

# ---------------- BIRD EYE FUNCTION ----------------
def get_bird_eye_view(frame):
    h, w = frame.shape[:2]

    # Trapezoid region on road (EDIT THESE VALUES TO MATCH YOUR CAMERA)
    src = np.float32([
        [w*0.2, h*0.75],   # top-left
        [w*0.8, h*0.75],   # top-right
        [w*0.1, h],        # bottom-left
        [w*0.9, h]         # bottom-right
    ])

    # Destination = rectangle (top-down view)
    dst = np.float32([
        [w*0.2, 0],
        [w*0.8, 0],
        [w*0.2, h],
        [w*0.8, h]
    ])

    M = cv2.getPerspectiveTransform(src, dst)
    warped = cv2.warpPerspective(frame, M, (w, h))

    # Draw trapezoid on original frame for reference
    overlay = frame.copy()
    pts = np.int32(src)
    cv2.polylines(overlay, [pts], True, (0,255,0), 2)

    return warped, overlay


# ---------------- MAIN LOOP ----------------
try:
    while True:
        frame = picam2.capture_array()
        frame_bgr = cv2.cvtColor(frame, cv2.COLOR_RGB2BGR)

        bird_view, marked_frame = get_bird_eye_view(frame_bgr)

        # FPS Counter
        current_time = time.time()
        fps = 1 / (current_time - prev_time) if prev_time != 0 else 0
        prev_time = current_time

        cv2.putText(marked_frame, f"FPS: {int(fps)}", (20,40),
                    cv2.FONT_HERSHEY_SIMPLEX, 1, (0,255,0), 2)

        # Show windows
        cv2.imshow("Original View (Trapezoid ROI)", marked_frame)
        cv2.imshow("Bird Eye View", bird_view)

        if cv2.waitKey(1) & 0xFF == ord('q'):
            break

except KeyboardInterrupt:
    pass

finally:
    picam2.stop()
    cv2.destroyAllWindows()
