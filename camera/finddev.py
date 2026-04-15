import cv2
import numpy as np

class TrackerHUD:
    def __init__(self, nwindows=6, margin=50, minpix=50):
        self.nwindows = nwindows
        self.margin = margin
        self.minpix = minpix
        
        # State memory for EMA
        self.smoothed_center_x = None
        self.camera_center = 300
        self.xm_per_pix = 3.5 / 400

    def slide_windows(self, edges):
        # Histogram to find the starting X-Coordinates 
        bottom_half = edges[edges.shape[0]//2:, :]
        histogram = np.sum(bottom_half, axis=0)         
        midpoint = int(histogram.shape[0] // 2)
        leftx_base = int(np.argmax(histogram[:midpoint]))
        rightx_base = int(np.argmax(histogram[midpoint:]) + midpoint)
        
        # Slide windows across every fresh frame to 
        window_height = int(edges.shape[0] // self.nwindows)
        nonzero = edges.nonzero()
        nonzeroy, nonzerox = np.array(nonzero[0]), np.array(nonzero[1])
        
        leftx_current, rightx_current = leftx_base, rightx_base
        left_lane_inds, right_lane_inds = [], []

        for window in range(self.nwindows):
            win_y_low = edges.shape[0] - (window + 1) * window_height
            win_y_high = edges.shape[0] - window * window_height
            
            win_xleft_low, win_xleft_high = leftx_current - self.margin, leftx_current + self.margin
            win_xright_low, win_xright_high = rightx_current - self.margin, rightx_current + self.margin
            
            good_left_inds = ((nonzeroy >= win_y_low) & (nonzeroy < win_y_high) & 
                              (nonzerox >= win_xleft_low) & (nonzerox < win_xleft_high)).nonzero()[0]
            good_right_inds = ((nonzeroy >= win_y_low) & (nonzeroy < win_y_high) & 
                               (nonzerox >= win_xright_low) & (nonzerox < win_xright_high)).nonzero()[0]
            
            left_lane_inds.append(good_left_inds)
            right_lane_inds.append(good_right_inds)
            
            if len(good_left_inds) > self.minpix: leftx_current = np.int32(np.mean(nonzerox[good_left_inds]))
            if len(good_right_inds) > self.minpix: rightx_current = np.int32(np.mean(nonzerox[good_right_inds]))

        left_lane_inds = np.concatenate(left_lane_inds)
        right_lane_inds = np.concatenate(right_lane_inds)
        
        leftx, lefty = nonzerox[left_lane_inds], nonzeroy[left_lane_inds]
        rightx, righty = nonzerox[right_lane_inds], nonzeroy[right_lane_inds]
        
        return leftx, lefty, rightx, righty, leftx_base, rightx_base

    def draw_and_calculate_deviation(self, top_down_shape, leftx, lefty, rightx, righty, leftx_base, rightx_base):
        # Draw the neon pixels
        color_warp = np.zeros((top_down_shape[0], top_down_shape[1], 3), dtype=np.uint8)
        if len(leftx) > 0: color_warp[lefty, leftx] = [0, 0, 255]
        if len(rightx) > 0: color_warp[righty, rightx] = [255, 0, 0]

        kernel = np.ones((7, 7), np.uint8)
        color_warp_thick = cv2.dilate(color_warp, kernel, iterations=4)

        # Smooth center logic
        raw_center_x = int((leftx_base + rightx_base) / 2)
        if self.smoothed_center_x is None:
            self.smoothed_center_x = raw_center_x
        else:
            self.smoothed_center_x = int((0.8 * self.smoothed_center_x) + (0.2 * raw_center_x))
            
        cv2.circle(color_warp_thick, (self.smoothed_center_x, 560), 15, (0, 255, 0), -1)

        # Deviation Math
        deviation_meters = (self.camera_center - self.smoothed_center_x) * self.xm_per_pix
        
        if deviation_meters > 0.55: direction, color = "Drifting RIGHT!", (0, 0, 255)
        elif deviation_meters < -0.55: direction, color = "Drifting LEFT!", (0, 0, 255)
        else: direction, color = "Centered", (0, 255, 0)
            
        hud_text = f"{direction} ({abs(deviation_meters):.2f}m)"
        
        return color_warp_thick, hud_text, color

    def fast_track_headless(self, edges):
        # 1. Define our two massive "Look-Ahead" boxes (Searching the bottom half of the screen)
        # Left Box: X from 0 to 300. Right Box: X from 300 to 600.
        left_box = edges[300:600, 0:300]
        right_box = edges[300:600, 300:600]
        
        # 2. Find the X-coordinates of all white pixels in those boxes
        left_pixels = left_box.nonzero()[1]  
        right_pixels = right_box.nonzero()[1] + 300 # Add 300 because this box starts at the middle of the screen
        
        # 3. Calculate the average position of the lines
        # Default to the ideal lane positions (roughly 150 and 450) if a line disappears for a frame
        left_x_mean = int(np.mean(left_pixels)) if len(left_pixels) > 50 else 150
        right_x_mean = int(np.mean(right_pixels)) if len(right_pixels) > 50 else 450
            
        # 4. Calculate the raw center point
        raw_center_x = int((left_x_mean + right_x_mean) / 2)
        
        # 5. Apply the Exponential Moving Average (EMA) so the LEDs don't flicker wildly
        if self.smoothed_center_x is None:
            self.smoothed_center_x = raw_center_x
        else:
            # 80% memory, 20% new data
            self.smoothed_center_x = int((0.8 * self.smoothed_center_x) + (0.2 * raw_center_x))
            
        # 6. Calculate Drift
        deviation_meters = (self.camera_center - self.smoothed_center_x) * self.xm_per_pix
        
        # 7. Return the physical hardware state
        if deviation_meters > 0.55:
            return "DRIFT_RIGHT"
        elif deviation_meters < -0.55:
            return "DRIFT_LEFT"
        else:
            return "CENTERED"
    
    def fast_track_visual(self, edges):
        # 1. Do the exact same math as the headless version
        left_box = edges[300:600, 0:300]
        right_box = edges[300:600, 300:600]
        
        left_pixels = left_box.nonzero()[1]  
        right_pixels = right_box.nonzero()[1] + 300 
        
        left_x_mean = int(np.mean(left_pixels)) if len(left_pixels) > 50 else 150
        right_x_mean = int(np.mean(right_pixels)) if len(right_pixels) > 50 else 450
            
        raw_center_x = int((left_x_mean + right_x_mean) / 2)
        
        if self.smoothed_center_x is None:
            self.smoothed_center_x = raw_center_x
        else:
            self.smoothed_center_x = int((0.8 * self.smoothed_center_x) + (0.2 * raw_center_x))
            
        deviation_meters = (self.camera_center - self.smoothed_center_x) * self.xm_per_pix
        
        if deviation_meters > 0.35:
            state = "DRIFT_RIGHT"
            color = (0, 0, 255) # Red text
        elif deviation_meters < -0.35:
            state = "DRIFT_LEFT"
            color = (0, 0, 255) # Red text
        else:
            state = "CENTERED"
            color = (0, 255, 0) # Green text

        # ==========================================
        # 2. DRAW THE DIAGNOSTIC VISUALIZER
        # ==========================================
        # Convert the 1-channel edges to BGR color so we can draw on it
        debug_img = cv2.cvtColor(edges, cv2.COLOR_GRAY2BGR)
        
        # Draw the two "Look-Ahead" Search Boxes (Green outlines)
        cv2.rectangle(debug_img, (0, 300), (300, 600), (0, 255, 0), 2)
        cv2.rectangle(debug_img, (300, 300), (600, 600), (0, 255, 0), 2)
        
        # Draw the calculated average X for the left and right lines (Red & Blue dots)
        cv2.circle(debug_img, (left_x_mean, 450), 8, (0, 0, 255), -1)
        cv2.circle(debug_img, (right_x_mean, 450), 8, (255, 0, 0), -1)
        
        # Draw the "Perfect Center" of the camera (Yellow vertical dashed line)
        cv2.line(debug_img, (self.camera_center, 0), (self.camera_center, 600), (0, 255, 255), 2)
        
        # Draw the motorcycle's actual calculated center (Bright White dot)
        cv2.circle(debug_img, (self.smoothed_center_x, 450), 12, (255, 255, 255), -1)
        
        # Add the hardware state text
        cv2.putText(debug_img, f"STATE: {state}", (20, 50), cv2.FONT_HERSHEY_DUPLEX, 1, color, 2)
        cv2.putText(debug_img, f"Dev: {abs(deviation_meters):.2f}m", (20, 100), cv2.FONT_HERSHEY_DUPLEX, 0.8, (255,255,255), 1)

        # Return BOTH the state (for your LEDs) and the image (for your PC screen)
        return state, debug_img