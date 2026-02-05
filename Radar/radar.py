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
    radar.set_trig_sensitivity(2)
    radar.set_keep_sensitivity(4)
    radar.set_delay(5,10)
    radar.set_fretting_detection(0) # OFF 
    print("Radar Ready.")

def main():
    setup_radar()
    
    # 1. Create a unique filename based on time
    # e.g., "radar_log_2023-10-27_14-30-00.csv"
    timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    filename = f"wall_test_{timestamp}.csv"
    
    print(f"--- LOGGING STARTED: {filename} ---")
    #print("Press 'Ctrl+C' to stop logging.")
    #print("TIP: You can't type distance while walking alone.") 
    #print("     Just record the specific Start Time and walk steadily.")
    
    with open(filename, mode='w', newline='') as file:
        writer = csv.writer(file)
        # Columns for your data
        writer.writerow(["Timestamp", "Target_Count", "Distance_m", "Speed_m_s", "Energy", "Notes"])
        
        start_time = time.time()
        
        try:
            while True:
                # get_target_number() triggers the serial read and parsing
                target_count = radar.get_target_number()
                
                # if nothing detected then should be 0
                dist = 0.0
                speed = 0.0
                energy = 0
                
                if target_count > 0:
                    speed  = radar.get_target_speed()
                    dist   = radar.get_target_range()
                    energy = radar.get_target_energy()          
                
                elapsed = round(time.time() - start_time, 2)         
                writer.writerow([elapsed, target_count, dist, speed, energy, ""])
                    
                # 5. Live Feedback (So you know it's working)
                print(f"T: {elapsed}s | Dist: {dist}m | Speed: {speed}m/s")   
                
                # The sensor updates at roughly 10-20Hz in UART mode
                time.sleep(0.05)

        except KeyboardInterrupt:
            print("Stopping...")
            radar.ser.close()

if __name__ == "__main__":
    main()