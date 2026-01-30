import cv2
import libcamera
from picamera2 import Picamera2
from ultralytics import YOLO

# 1. Load your custom model
# Ensure the 'best.pt' file is in the same folder as this script
model = YOLO("best.pt")

# 2. Setup the Camera
picam2 = Picamera2()
config = picam2.create_preview_configuration(
    main={"size": (640, 640), "format": "RGB888"}, # YOLO prefers 640x640
    transform=libcamera.Transform(hflip=True, vflip=True)
)
picam2.configure(config)
picam2.start()

print("AI Model Loaded. Starting Detection...")

try:
    while True:
        # 3. Capture a frame as a NumPy array (OpenCV format)
        frame = picam2.capture_array()
        
        # 4. Run the model on the frame
        # conf=0.5 sets the confidence threshold to 50%
        results = model(frame, conf=0.5, verbose=False)
        
        # 5. Visualize the results
        # .plot() draws the boxes and labels on the image
        annotated_frame = results[0].plot()
        
        # 6. Show the result in a window
        cv2.imshow("Arducam YOLO Detection", annotated_frame)
        
        # Press 'q' to quit the window
        if cv2.waitKey(1) & 0xFF == ord('q'):
            break

except KeyboardInterrupt:
    pass
finally:
    picam2.stop()
    cv2.destroyAllWindows()
    print("test")