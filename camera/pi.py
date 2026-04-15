import cv2
import numpy as np

from lanefilter import LaneFilter
from perspective import PerspectiveMapper
from finddev import TrackerHUD

cap = cv2.VideoCapture('project_video.mp4')
#cap = cv2.VideoCapture(0)
if not cap.isOpened():
    print("Error: Could not open video source.")
    exit()
    
ret, first_frame = cap.read()
if not ret: exit()
width, height = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)), int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))

# init classes
lane_filter = LaneFilter()
perspective = PerspectiveMapper(width,height)
tracker = TrackerHUD(nwindows=6, margin=50, minpix=50)
cap.set(cv2.CAP_PROP_POS_FRAMES, 0)

while True:
    ret, frame = cap.read()
    if not ret: break
    
    # 1. Map physical space
    _, top_down_view = perspective.get_top_down_view(frame)
    
    # 2. Extract edge data
    edges = lane_filter.get_edges(top_down_view)
    
    # 3. Call the VISUAL version of the Fast-Track algorithm
    hardware_state, debug_image = tracker.fast_track_visual(edges)
    
    # Show the diagnostic screen!
    cv2.imshow('Fast-Track Visualizer', debug_image)
    
    if cv2.waitKey(1) & 0xFF == ord('q'): break
    
cap.release()
cv2.destroyAllWindows()