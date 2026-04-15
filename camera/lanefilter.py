import cv2
import numpy as np

class LaneFilter:
    # Tweak colours here
    def __init__(self):
        self.lower_yellow = np.array([18, 80, 80]) 
        self.upper_yellow = np.array([45, 255, 255])
        self.lower_white = np.array([0, 0, 200])
        self.upper_white = np.array([179, 40, 255])

    def get_edges(self, top_down_view):     # Mask the top down view to defined colours only (yellow/white)
        hsv = cv2.cvtColor(top_down_view, cv2.COLOR_BGR2HSV)
        
        yellow_mask = cv2.inRange(hsv, self.lower_yellow, self.upper_yellow)
        white_mask = cv2.inRange(hsv, self.lower_white, self.upper_white)
        color_mask = cv2.bitwise_or(white_mask, yellow_mask)
        
        # Apply some preprocessing
        filtered = cv2.bitwise_and(top_down_view, top_down_view, mask=color_mask)
        gray = cv2.cvtColor(filtered, cv2.COLOR_BGR2GRAY)
        blurred = cv2.GaussianBlur(gray, (5, 5), 0)
        return cv2.Canny(blurred, 50, 150)