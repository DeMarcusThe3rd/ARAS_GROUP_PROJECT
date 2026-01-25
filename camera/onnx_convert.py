from ultralytics import YOLO

# 1. Load your trained model
# Replace 'best.pt' with the path to your specific traffic sign model
model = YOLO('best.pt') 

# 2. Export the model to ONNX format
# We use 'imgsz=640' to match the input size used in your RPi 5 camera script
# 'dynamic=False' is recommended for Hailo compilation to keep shapes static
path = model.export(format='onnx', imgsz=640, dynamic=False)

print(f"Success! Your ONNX model is saved at: {path}")