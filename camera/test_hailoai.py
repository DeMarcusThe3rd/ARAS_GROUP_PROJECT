import time
import cv2
import numpy as np
from picamera2 import Picamera2
from picamera2.devices import Hailo
from libcamera import Transform

# --- CONFIGURATION ---
HEF_PATH = "yolov8n.hef"
CONF_THRESHOLD = 0.5
LABELS = ["person", "car", "motorcycle", "speed_limit_sign", 
          "bump_sign", "bumps", "berhenti_sign"]
# ---------------------

def run_aras_live():
    picam2 = Picamera2()
    # Your specific config
    config = picam2.create_preview_configuration(
        main={"size": (640, 640), "format": "RGB888"} 
    )
    config["transform"] = Transform(hflip=True, vflip=True)
    picam2.configure(config)
    picam2.start()

    print("🚀 ARAS System Live! Press 'q' to quit.")

    with Hailo(HEF_PATH) as hailo:
        try:
            while True:
                # 1. Capture the frame
                frame = picam2.capture_array()
                
                # 2. MANDATORY RESIZE: Ensure the frame is exactly 640x640
                # This fixes the "Input buffer size" error
                frame_resized = cv2.resize(frame, (640, 640))
                
                # 3. COLOR FIX: Prepare the BGR display frame
                frame_resized = cv2.cvtColor(frame_resized, cv2.COLOR_RGB2BGR)

                # 4. INFERENCE: Send the resized RGB frame to Hailo
                start_time = time.time()
                future = hailo.run_async(frame_resized)
                results = future.result() 
                
                fps = 1.0 / (time.time() - start_time)

                # 5. DRAWING
                for class_id, detections in enumerate(results):
                    for det in detections:
                        y1, x1, y2, x2, score = det
                        if score > CONF_THRESHOLD:
                            label = LABELS[class_id]
                            # Draw on the 640x640 display frame
                            pt1 = (int(x1 * 640), int(y1 * 640))
                            pt2 = (int(x2 * 640), int(y2 * 640))
                            cv2.rectangle(frame_resized, pt1, pt2, (0, 255, 0), 2)
                            cv2.putText(frame_resized, f"{label} {score:.2f}", 
                                        (pt1[0], pt1[1]-10), 0, 0.5, (0, 255, 0), 2)

                cv2.putText(frame_resized, f"FPS: {fps:.1f}", (10, 30), 0, 1, (255, 255, 255), 2)
                cv2.imshow("ARAS Live Dashboard", frame_resized)
                
                if cv2.waitKey(1) & 0xFF == ord('q'):
                    break

        except Exception as e:
            print(f" System Error: {e}")
        finally:
            picam2.stop()
            cv2.destroyAllWindows()

if __name__ == "__main__":
    run_aras_live()