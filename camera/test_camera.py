import cv2
import numpy as np
from picamera2 import Picamera2
from libcamera import Transform

picam2 = Picamera2()
config = picam2.create_preview_configuration(main={"size":(1920, 1080), "format": "RGB888"})
config["transform"] = Transform(hflip=True, vflip=True)
picam2.configure(config)
picam2.start()
try:
    while True:
        frame = picam2.capture_array()
        # Convert RGB to BGR for OpenCV
        # frame_bgr = cv2.cvtColor(frame, cv2.COLOR_RGB2BGR)
        
        cv2.imshow("Test camera", frame)
        
        # This is REQUIRED to show the window
        if cv2.waitKey(1) & 0xFF == ord('q'):
            break
except KeyboardInterrupt:
    pass