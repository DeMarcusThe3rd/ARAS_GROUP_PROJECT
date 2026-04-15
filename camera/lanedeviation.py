import cv2
import numpy as np

from lanefilter import LaneFilter
from perspective import PerspectiveMapper
from finddev import TrackerHUD

cap = cv2.VideoCapture('project_video.mp4')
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
    
    cropped_frame, top_down = perspective.get_top_down_view(frame)  
    edges = lane_filter.get_edges(top_down)
    leftx, lefty, rightx, righty, lx_base, rx_base = tracker.slide_windows(edges)
    color_warp_thick, hud_text, hud_color = tracker.draw_and_calculate_deviation(
        top_down.shape, leftx, lefty, rightx, righty, lx_base, rx_base
    )
    final_dashboard = perspective.unwarp_and_overlay(frame, cropped_frame, color_warp_thick)
    cv2.putText(final_dashboard, hud_text, (50, 80), cv2.FONT_HERSHEY_DUPLEX, 1.2, hud_color, 2)
    
    # Display Output
    display_frame = cv2.resize(final_dashboard, (960, 540))
    cv2.imshow('Display', display_frame)
    
    if cv2.waitKey(1) & 0xFF == ord('q'): break
    
cap.release()
cv2.destroyAllWindows()