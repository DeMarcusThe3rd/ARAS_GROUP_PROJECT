import cv2
import numpy as np

# 1. Load the input video
input_path = 'lane.webm'
cap = cv2.VideoCapture(input_path)

# Get video properties for the output file
frame_width  = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
frame_height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
fps = int(cap.get(cv2.CAP_PROP_FPS))

# 2. Set up the Video Writer
# 'mp4v' is a common codec that works well with .mp4 containers
fourcc = cv2.VideoWriter_fourcc(*'mp4v') 
out = cv2.VideoWriter('processed_output.mp4', fourcc, fps, (frame_width, frame_height))

while cap.isOpened():
    ret, frame = cap.read()
    if not ret:
        break  # End of video

    # --- YOUR PROCESSING CODE HERE ---
    # Example: Convert to grayscale as a placeholder for your lane algo
    processed_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    
    # VideoWriter needs BGR, so convert back if you changed color space
    output_matrix = cv2.cvtColor(processed_frame, cv2.COLOR_GRAY2BGR)
    # ---------------------------------

    # 3. Write the frame to the output file
    out.write(output_matrix)

    # Optional: Preview the processing
    cv2.imshow('Processing...', output_matrix)
    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

# Cleanup
cap.release()
out.release()
cv2.destroyAllWindows()
print("Processing complete. File saved as processed_output.mp4")