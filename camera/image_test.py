import cv2
import numpy as np
import os
from picamera2.devices import Hailo

# --- CONFIGURATION ---
HEF_PATH = "best.hef"
CONF_THRESHOLD = 0.45
LABELS = ['speed limit sign', 'car', 'bump sign', 'rider', 'person', 'motorcycle', 'bump', 'truck', 'berhenti sign', 'motorcycle']
# ---------------------

def process_frame(frame, hailo):
    """Processes a single matrix: Inference -> Drawing."""
    # 1. Prepare for AI: Hailo needs RGB and 640x640
    frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    frame_ai = cv2.resize(frame_rgb, (640, 640))
    
    # 2. Run Inference
    future = hailo.run_async(frame_ai)
    results = future.result()
    
    # 3. Draw on the ORIGINAL (High-Res) BGR Frame
    h, w = frame.shape[:2]
    for class_id, detections in enumerate(results):
        for det in detections:
            y1, x1, y2, x2, score = det
            if score > CONF_THRESHOLD and class_id < len(LABELS):
                label = LABELS[class_id]
                # Scale normalized coordinates (0-1) to original image size
                ix1, iy1 = int(x1 * w), int(y1 * h)
                ix2, iy2 = int(x2 * w), int(y2 * h)
                
                cv2.rectangle(frame, (ix1, iy1), (ix2, iy2), (0, 255, 0), 2)
                cv2.putText(frame, f"{label} {score:.2f}", (ix1, iy1-10), 
                            cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 2)
    return frame

def run_processor(input_path):
    # Determine if input is image or video
    ext = os.path.splitext(input_path)[1].lower()
    is_image = ext in ['.jpg', '.jpeg', '.png', '.bmp']
    
    with Hailo(HEF_PATH) as hailo:
        if is_image:
            img = cv2.imread(input_path)
            processed_img = process_frame(img, hailo)
            cv2.imwrite("output_image.jpg", processed_img)
            print("✅ Image processed and saved as output_image.jpg")
            
        else: # Handle Video
            cap = cv2.VideoCapture(input_path)
            fps = int(cap.get(cv2.CAP_PROP_FPS))
            w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
            h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
            
            fourcc = cv2.VideoWriter_fourcc(*'mp4v')
            out = cv2.VideoWriter('output_video.mp4', fourcc, fps, (w, h))
            
            while cap.isOpened():
                ret, frame = cap.read()
                if not ret: break
                
                processed_frame = process_frame(frame, hailo)
                out.write(processed_frame)
                
            cap.release()
            out.release()
            print("✅ Video processed and saved as output_video.mp4")

if __name__ == "__main__":
    file_to_process = "WhatsApp Video 2026-03-15 at 17.44.21.mp4" # Change this to your file name!
    run_processor(file_to_process)
