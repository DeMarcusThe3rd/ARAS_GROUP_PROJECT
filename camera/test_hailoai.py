import cv2
import numpy as np
from picamera2 import Picamera2
from hailo_platform import HEF, VDevice, HailoStreamInterface, InferVStreams, ConfigureParams, InputVStreamParams, OutputVStreamParams

# 1. Configuration
HEF_PATH = 'best.hef'  # Path to your custom model
LABELS = {0: "Speed Limit Sign"}      # Update with your model's actual labels

def run_inference():
    # Load the HEF file
    hef = HEF(HEF_PATH)

    # 2. Setup the Camera (Optimized for Pi 5)
    picam2 = Picamera2()
    config = picam2.create_preview_configuration(main={"size": (640, 640), "format": "RGB888"})
    picam2.configure(config)
    picam2.start()

    # 3. Initialize the Hailo-8L Hardware
    # The VDevice handles the PCIe communication with the AI HAT
    with VDevice() as target:
        # Configure network on the chip
        configure_params = ConfigureParams.create_from_hef(hef, interface=HailoStreamInterface.PCIe)
        network_group = target.configure(hef, configure_params)[0]
        
        # Setup input and output stream parameters
        input_params = InputVStreamParams.make_from_network_group(network_group, quantized=True)
        output_params = OutputVStreamParams.make_from_network_group(network_group, quantized=True)

        print("Model loaded successfully. Starting detection...")

        with InferVStreams(network_group, input_params, output_params) as infer_pipeline:
            try:
                while True:
                    # Capture frame from Picamera2
                    frame = picam2.capture_array()
                    
                    # Prepare data for the model
                    input_data = {hef.get_input_vstream_infos()[0].name: np.expand_dims(frame, axis=0)}
                    
                    # Run Inference on the Hailo chip
                    with network_group.activate(network_group.create_params()):
                        infer_results = infer_pipeline.infer(input_data)
                    
                    # Post-processing: Extract bounding boxes and labels
                    # Note: You will need a specific post-processor here if your HEF 
                    # doesn't include an internal NMS layer.
                    
                    # Display the feed
                    cv2.imshow("RPi 5 + Hailo-8L Traffic Sign Detection", frame)
                    if cv2.waitKey(1) & 0xFF == ord('q'):
                        break
            finally:
                picam2.stop()
                cv2.destroyAllWindows()

if __name__ == "__main__":
    run_inference()