import time
import os
from picamera2 import Picamera2
from picamera2.outputs import PyavOutput
from picamera2.encoders import H264Encoder
from libcamera import Transform  # Need this import!

picam2 = Picamera2()
config = picam2.create_video_configuration(main={"size": (1280, 720)})
config["transform"] = Transform(hflip=True, vflip=True)
picam2.configure(config)
picam2.start()

# Bitrate 5Mbps is a good balance for Pi 5 software encoding
encoder = H264Encoder(bitrate=5000000)
segment_duration = 300  # 5 minutes per file

try:
    file_count = 1
    while True:
        filename = f"aras_log_{file_count}.mp4"
        output = PyavOutput(filename)
        
        print(f"🔴 Recording to {filename}...")
        picam2.start_recording(encoder, output)
        
        # Record for the duration of the segment
        time.sleep(segment_duration)
        
        picam2.stop_recording()
        file_count += 1
        
        # Optional: Add logic here to delete the oldest file if disk is full
        
except KeyboardInterrupt:
    print("Stopping recording...")
finally:
    if picam2.recording:
        picam2.stop_recording()
    picam2.stop()