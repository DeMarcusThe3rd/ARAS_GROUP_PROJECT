import time
import csv
import os
from datetime import datetime
from radar_sensor_lib import DFRobot_C4001_UART, SPEED_MODE

RADAR_1  = "/dev/ttyAMA2"   
radar = DFRobot_C4001_UART(Baud=9600, port=RADAR_1)

def setup_radar():
    print("Initializing Radar...")
    radar.begin()
    radar.set_sensor_mode(SPEED_MODE) 
    
    # Set sensitivity (0-9). 
    # Start at 7. Lower if you get false alarms from bushes.
    radar.set_detection_range(100,2500,2500)
    radar.set_trig_sensitivity(9) 
    radar.set_keep_sensitivity(8)
    radar.set_delay(5,10)
    radar.set_fretting_detection(0) # OFF 
    print("Radar Ready.")

def main():
    setup_radar()        
    try:
        while True:
            # get_target_number() triggers the serial read and parsing
            target_count = radar.get_target_number()
            
            # Default values
            dist = 0.0
            speed = 0.0
            energy = 0
            
            if target_count > 0:
                raw_speed = radar.get_target_speed()
                dist   = radar.get_target_range()
                energy = radar.get_target_energy()
                
                if dist < 5.0:
                    min_energy = 500  # Adjust this based on your CSV logs
                elif dist < 15.0:
                    min_energy = 250
                else:
                    min_energy = 100  # Far away targets have weak reflections
                    
                if energy >= min_energy:
                    
                    # --- 2. BLIND SPOT THREAT LOGIC ---
                    # Threat A: An object is actively approaching you from behind
                    if raw_speed < -0.3:
                        print(f"APPROACHING THREAT! Dist: {dist}m")
                        # TURN LED ON
                        
                    # Threat B: An object is matching your speed INSIDE your blind spot!
                    # (Speed is between -0.3 and 0.3, and distance is between 1m and 8m)
                    elif -0.3 <= raw_speed <= 0.3 and 1.0 < dist < 8.0:
                        print(f"BLIND SPOT OCCUPIED! Dist: {dist}m")
                        # TURN LED ON
                        
                    else:
                        # It is a stationary object receding in the distance
                        pass # LED OFF

            time.sleep(0.05)

    except KeyboardInterrupt:
        print("Stopping...")
        radar.ser.close()

if __name__ == "__main__":
    main()