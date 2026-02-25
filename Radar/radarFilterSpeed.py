import time
import csv
import os
from datetime import datetime
from radar_sensor_lib import DFRobot_C4001_UART, SPEED_MODE

RADAR_1  = "/dev/ttyAMA0"   
radar = DFRobot_C4001_UART(Baud=9600, port=RADAR_1)

def setup_radar():
    print("Initializing Radar...")
    radar.begin()
    radar.set_sensor_mode(SPEED_MODE) 
    
    # Set sensitivity (0-9). 
    # Start at 7. Lower if you get false alarms from bushes.
    radar.set_detection_range(50,1500,1000)
    radar.set_trig_sensitivity(7) 
    radar.set_keep_sensitivity(8)
    radar.set_delay(5,10)
    radar.set_fretting_detection(0) # OFF 
    print("Radar Ready.")

def main():
    setup_radar()
    
    timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    filename = f"nonegativespeed_{timestamp}.csv"
    
    print(f"--- LOGGING STARTED: {filename} ---")
    with open(filename, mode='w', newline='') as file:
        writer = csv.writer(file)
        writer.writerow(["Timestamp", "Target_Count", "Distance_m", "Speed_m_s", "Energy", "Notes"])
        
        start_time = time.time()
        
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
                    
                    # FILTER LOGIC FOR YOUR SENSOR:
                    # 1. Must be approaching (negative number)
                    # 2. Must be faster than the 0.3 noise floor (so, less than -0.3)
                    if raw_speed < -0.3:
                        
                        # We use abs() to turn the negative speed into a positive number
                        # This makes your CSV logs and future math much easier to read!
                        speed  = abs(raw_speed)
                        dist   = radar.get_target_range()
                        energy = radar.get_target_energy()          
                
                elapsed = round(time.time() - start_time, 2)         
                writer.writerow([elapsed, target_count, dist, speed, energy, ""])
                    
                # We only print if speed > 0, keeping your terminal clean
                if speed > 0:
                    print(f"T: {elapsed}s | Dist: {dist}m | Speed: {speed}m/s")   
                
                time.sleep(0.05)

        except KeyboardInterrupt:
            print("Stopping...")
            radar.ser.close()

if __name__ == "__main__":
    main()