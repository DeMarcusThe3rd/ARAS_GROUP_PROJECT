import cv2
import time
import os
from collections import deque
from datetime import datetime
from picamera2 import Picamera2
from libcamera import Transform
from lib import TOFSensor

# --- CONFIG ---
FRONT_LASER_PORT = "/dev/serial0"
PRE_EVENT_SECONDS = 3   # Seconds to save BEFORE the brake
POST_EVENT_SECONDS = 5  # Seconds to save AFTER the brake
FPS = 10                # Frame rate (match this to your actual loop speed)

# Derived constants
BUFFER_SIZE = PRE_EVENT_SECONDS * FPS

def setup_camera():
    print("Starting Camera...")
    picam2 = Picamera2()
    # Using 640x360 is good for performance
    config = picam2.create_preview_configuration(
        main={"size": (640, 360), "format": "RGB888"}
    )
    config["transform"] = Transform(hflip=True, vflip=False)
    picam2.configure(config)
    picam2.start()
    return picam2

def main():
    # 1. Init Sensors
    front_laser = TOFSensor(port=FRONT_LASER_PORT, baud=921600)
    if not front_laser.connect():
        print("Laser failed.")
        return

    # 2. Init Camera
    try:
        picam2 = setup_camera()
    except Exception as e:
        print(f"Camera error: {e}")
        return

    # 3. Init Buffer (The "Memory")
    # deque is a list that automatically deletes old items when full
    frame_buffer = deque(maxlen=BUFFER_SIZE)
    
    # Recording State
    is_recording = False
    recording_start_time = 0
    video_writer = None
    
    print(f"System Ready. Buffer set for {PRE_EVENT_SECONDS}s pre-event.")

    try:
        while True:
            loop_start = time.time()
            
            # --- A. READ SENSOR ---
            curr_dist = 0.0
            ttc = 99.0
            reading = front_laser.get_distance()
            
            if reading:
                curr_dist = reading.dis
                ttc = front_laser.calc_ttc(curr_dist, time.time())

            # --- B. CAPTURE FRAME ---
            frame_rgb = picam2.capture_array()
            frame_bgr = cv2.cvtColor(frame_rgb, cv2.COLOR_RGB2BGR)
            
            # Overlay Data (Burn it into the video)
            cv2.putText(frame_bgr, f"TTC: {ttc:.2f}s", (10, 30), 
                        cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)

            # --- C. RECORDING LOGIC ---
            
            # TRIGGER CONDITION: Dangerous TTC and NOT already recording
            if ttc < 1.5 and not is_recording:
                print("!!! TRIGGER DETECTED - SAVING VIDEO !!!")
                is_recording = True
                recording_start_time = time.time()
                
                # Create unique filename
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                filename = f"CRASH_EVENT_{timestamp}.avi"
                
                # Initialize Video Writer (MJPG is fast and low CPU)
                fourcc = cv2.VideoWriter_fourcc(*'MJPG')
                video_writer = cv2.VideoWriter(filename, fourcc, FPS, (640, 360))
                
                # 1. Write the PAST (Buffer)
                for past_frame in frame_buffer:
                    video_writer.write(past_frame)
                print(f"-> Saved {len(frame_buffer)} past frames.")

            # IF RECORDING IS ACTIVE
            if is_recording:
                # 2. Write the PRESENT
                video_writer.write(frame_bgr)
                
                # Check if we are done (Post-event time elapsed)
                if (time.time() - recording_start_time) > POST_EVENT_SECONDS:
                    print("-> Event Saved. Returning to standby.")
                    is_recording = False
                    video_writer.release()
                    frame_buffer.clear() # Clear buffer so we don't save duplicates
            
            else:
                # IF NOT RECORDING: Just add to buffer (Memory)
                frame_buffer.append(frame_bgr)

            # --- D. DISPLAY & UI ---
            if is_recording:
                # Visual Indicator (Red Circle Rec)
                cv2.circle(frame_bgr, (600, 30), 10, (0, 0, 255), -1)
                cv2.putText(frame_bgr, "REC", (550, 35), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0,0,255), 1)

            cv2.imshow("Dashcam", frame_bgr)
            
            # FPS Control (Roughly maintain target FPS)
            process_time = time.time() - loop_start
            wait_time = max(1, int((1.0/FPS - process_time) * 1000))
            if cv2.waitKey(wait_time) & 0xFF == ord('q'):
                break

    except KeyboardInterrupt:
        pass
    finally:
        picam2.stop()
        if video_writer: video_writer.release()
        cv2.destroyAllWindows()
        front_laser.close()

if __name__ == "__main__":
    main()