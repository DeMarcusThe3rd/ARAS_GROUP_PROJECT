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
            filtered_pitch, filtered_roll = kalman_mpu.get_kalman_angles()
            reading = front_laser.get_distance()
            
            if reading:
                raw_dist = reading.dis
                curr_time = time.time()
                
                pitch_is_safe = -7.0 < filtered_pitch < 7.0
                roll_is_safe  = -15.0 < filtered_roll < 15.0
                
                # goign down is posotive pitch, vice versa
                ttc = front_laser.calc_ttc(raw_dist, curr_time, filtered_pitch)
                if pitch_is_safe and roll_is_safe:
                    if ttc is not None:
                        ttc_display = f"{ttc:.2f}s"
                    else:
                        ttc_display = "SAFE"
                        
                    print(f"Dist: {raw_dist:.2f}m | Roll: {filtered_roll:5.1f}° | Pitch: {filtered_pitch:5.1f}° | TTC: {ttc_display}")
                else:
                    ttc = None
                    print(f"No Output for LEDs")
            # Run at 50Hz
            time.sleep(0.02)
    
    except KeyboardInterrupt:
        front_laser.close()
        print("\nADAS System Shutdown.")

if __name__ == "__main__":
    main()