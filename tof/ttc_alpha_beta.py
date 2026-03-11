import time
import math
from tof_sensor_lib import TOFSensor
import kalman_mpu  # Your new abstracted Kalman library!

def main():
    # --- 1. Initialize Sensors ---
    front_laser = TOFSensor()
    if not front_laser.connect(): 
        print("Failed to connect to TOF.")
        return
        
    # Wake up the MPU and seed the Kalman filter starting angles
    kalman_mpu.init_kalman_mpu()
        
    try: 
        while True:
            # --- 2. Get Statistically Smoothed IMU Data ---
            # This single line replaces all the raw math, dt tracking, and complementary filters!
            filtered_pitch, filtered_roll = kalman_mpu.get_kalman_angles()
            
            # --- 3. Get Time-of-Flight Data ---
            reading = front_laser.get_distance()
            if reading:
                curr_time = time.time()
                
                # MOTORCYCLE GEOMETRY FIX:
                # Correct distance for lean angle (Roll) using TOA math
                # distance_actual = distance_laser * cos(roll)
                corrected_dist = reading.dis * math.cos(math.radians(filtered_roll))
                
                # Run the Alpha-Beta filter with Pitch gating
                ttc = front_laser.calc_ttc(corrected_dist, curr_time, filtered_pitch)
                
                # Identify if the bike is level or diving
                status = "LEVEL" if -5.0 < filtered_pitch < 5.0 else "DIVING (Floor Strike Muted)"
                
                # Handle the NoneType for TTC gracefully so the print formatter doesn't crash
                ttc_display = f"{ttc:.2f}s" if ttc is not None else "SAFE"
                
                # Print the unified dashboard
                print(f"Dist: {corrected_dist:.2f}m | Roll: {filtered_roll:5.1f}° | Pitch: {filtered_pitch:5.1f}° | TTC: {ttc_display} | {status}")
                
            # Run at 50Hz
            time.sleep(0.02)
    
    except KeyboardInterrupt:
        front_laser.close()
        print("\nADAS System Shutdown.")

if __name__ == "__main__":
    main()