import time
import csv # Added for logging
from datetime import datetime
from radar_sensor_lib import DFRobot_C4001_UART, SPEED_MODE

RADAR_1 = "/dev/ttyAMA2"
radar = DFRobot_C4001_UART(Baud=9600, port=RADAR_1)

# -----------------------------
# BSD PARAMETERS (TUNE THESE)
# -----------------------------
MIN_DIST = 0.8      # meters
MAX_DIST = 5.0      # meters

MIN_ENERGY = 1000   # reject weak reflections

# Speed logic:
# ~0 m/s = car beside you
# negative = approaching from rear
MIN_SPEED = -2.0
MAX_SPEED = 1.0
DIST_TOL = 100      # tolerance
SPEED_TOL = 1.5     # m/s tolerance

PERSISTENCE_REQUIRED = 3   # frames required

# -----------------------------
def setup_radar():
    print("Initializing Radar...")
    radar.begin()
    radar.set_sensor_mode(SPEED_MODE)

    # Wider detection zone
    radar.set_detection_range(10, 1500, 1000)   # min max trig in cm 

    radar.set_trig_sensitivity(8)
    radar.set_keep_sensitivity(9)

    radar.set_delay(2, 5)
    radar.set_fretting_detection(0)

    print("Radar Ready.")

# -----------------------------
def main():
    setup_radar()
    valid_counter = 0
    prev_dist = None
    prev_speed = None
    same_object = False
    
    # --- SETUP CSV LOGGING ---
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    log_filename = f"bsd_warnings_only_{timestamp}.csv"
    
    print(f"Logging WARNINGS ONLY to: {log_filename}")
    
    # Open the file in append mode so it streams data as it runs
    with open(log_filename, mode='w', newline='') as csvfile:
        csv_writer = csv.writer(csvfile)
        # Write the header row
        csv_writer.writerow(["Elapsed_Time_s", "Distance_m", "Speed_mps", "Energy"])
        
        start_time = time.time()
        
        try:
            while True:
                target_count = radar.get_target_number()

                dist = 0
                speed = 0
                energy = 0
                bsd_flag = 0

                if target_count > 0:
                    raw_speed = radar.get_target_speed()
                    dist = radar.get_target_range()   # meters
                    energy = radar.get_target_energy()
                    
                    # -----------------------------
                    # BSD CONDITION
                    # -----------------------------
                    in_distance_zone = (MIN_DIST < dist < MAX_DIST)
                    strong_signal = (energy > MIN_ENERGY)

                    condition = (in_distance_zone and strong_signal)
                    
                    # (Commented out the raw print so your terminal stays clean)
                    # print(f"RAW -> Dist:{dist} | Speed:{raw_speed:.2f} | Energy:{energy} | cond:{condition} | count:{valid_counter}")                
                    
                    if prev_dist is None:
                        same_object = True
                    else:
                        same_object = True # Kept your override
                        
                    # -----------------------------
                    # PERSISTENCE FILTER
                    # -----------------------------
                    if condition and same_object:
                        valid_counter += 1
                    else:
                        valid_counter = 0
                        
                    prev_dist = dist
                    prev_speed = raw_speed
                    
                    if valid_counter >= PERSISTENCE_REQUIRED:
                        speed = raw_speed
                        bsd_flag = 1
                        
                else:   # if no target then set everything 0 
                    valid_counter = 0
                    prev_dist = None
                    prev_speed = None
                          
                # -----------------------------
                # RECORD TO CSV AND ALERT
                # -----------------------------
                if bsd_flag:
                    elapsed = round(time.time() - start_time, 2)
                    
                    # Write to CSV ONLY when a warning is triggered
                    csv_writer.writerow([elapsed, dist, speed, energy])
                    
                    # Print to terminal
                    print(f">>> [BSD WARNING] | Dist={dist}m | Speed={speed:.2f} m/s | Energy={energy} <<<")

                time.sleep(0.05)

        except KeyboardInterrupt:
            print(f"\nStopping... Data saved to {log_filename}")
            radar.ser.close()

# -----------------------------
if __name__ == "__main__":
    main()