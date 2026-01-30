import cv2
import numpy as np
import time
from picamera2 import Picamera2
from libcamera import Transform
from hailo_platform import (HEF, VDevice, HailoStreamInterface, InferVStreams, 
                            ConfigureParams, InputVStreamParams, OutputVStreamParams)

HEF_PATH = 'yolov8n.hef'
MODEL_W, MODEL_H = 640, 640

def run_inference():
    hef = HEF(HEF_PATH)
    picam2 = Picamera2()
    
    # Configure with RGB888 format
    config = picam2.create_preview_configuration(
        main={"size": (MODEL_W, MODEL_H), "format": "RGB888"}
    )
    config["transform"] = Transform(hflip=True, vflip=True)
    picam2.configure(config)
    picam2.start()
    
    print("Waiting for Auto White Balance to settle...")
    time.sleep(2) # <--- Fix for the blue tint warm-up

    with VDevice() as target:
        configure_params = ConfigureParams.create_from_hef(hef, interface=HailoStreamInterface.PCIe)
        network_group = target.configure(hef, configure_params)[0]
        input_params = InputVStreamParams.make_from_network_group(network_group, quantized=True)
        output_params = OutputVStreamParams.make_from_network_group(network_group, quantized=True)
        input_name = hef.get_input_vstream_infos()[0].name

        with network_group.activate(network_group.create_params()):
            with InferVStreams(network_group, input_params, output_params) as infer_pipeline:
                try:
                    while True:
                        frame = picam2.capture_array()
                        
                        # Inference logic
                        input_data = {input_name: np.expand_dims(frame, axis=0).astype(np.uint8)}
                        infer_pipeline.infer(input_data)
                        
                        # --- COLOR FIX ---
                        # Convert RGB (Camera) to BGR (OpenCV Display)
                        display_frame = cv2.cvtColor(frame, cv2.COLOR_RGB2BGR)
                        
                        cv2.imshow("Corrected Colors", display_frame)
                        if cv2.waitKey(1) & 0xFF == ord('q'):
                            break
                finally:
                    picam2.stop()
                    cv2.destroyAllWindows()

if __name__ == "__main__":
    run_inference()
    print("Test")