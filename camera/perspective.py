import cv2
import numpy as np

class PerspectiveMapper:
    def __init__(self, width, height):
        self.width = width
        self.height = height
        
        # Crop boundaries
        self.x1 = int(width * 0.1)
        self.x2 = width - int(width * 0.1)
        self.y1 = int(height * 0.6)
        self.y2 = height
        
        self.crop_w = self.x2 - self.x1
        self.crop_h = self.y2 - self.y1
        
        # Warp Matrices
        src_points = np.float32([
            [self.crop_w * 0.42, self.crop_h * 0.15],   # Top Left
            [self.crop_w * 0.62, self.crop_h * 0.15],   # Top Right
            [self.crop_w * 0.05, self.crop_h * 0.90],   # Bottom Left
            [self.crop_w * 0.95, self.crop_h * 0.90]    # Bottom Right
        ])
        
        dst_points = np.float32([
            [100, 0], [500, 0], [100, 600], [500, 600]
        ])
        
        self.matrix = cv2.getPerspectiveTransform(src_points, dst_points)
        self.matrix_inv = cv2.getPerspectiveTransform(dst_points, src_points)
    
    def get_top_down_view(self, frame):
        cropped_frame = frame[self.y1:self.y2, self.x1:self.x2]
        top_down = cv2.warpPerspective(cropped_frame, self.matrix, (600, 600))
        return cropped_frame, top_down
    
    def unwarp_and_overlay(self, original_frame, cropped_frame, thick_pixels):
        newwarp = cv2.warpPerspective(thick_pixels, self.matrix_inv, (self.crop_w, self.crop_h)) 
        result = cv2.addWeighted(cropped_frame, 1, newwarp, 1, 0)
        final_dashboard = original_frame.copy()
        final_dashboard[self.y1:self.y2, self.x1:self.x2] = result
        return final_dashboard