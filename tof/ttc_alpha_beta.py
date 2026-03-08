import time
import csv
from datetime import datetime
from tof_sensor_lib import TOFSensor

def main():
    front_laser = TOFSensor()
    if not front_laser.connect(): 
        print("Failed to connect.")
        return

    # Setup the CSV file
    timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    filename = f"tof_filter_test_{timestamp}.csv"
    
    print(f"--- LOGGING STARTED: {filename} ---")
    
    with open(filename, mode='w', newline='') as file:
        writer = csv.writer(file)
        # Write the column headers
        writer.writerow(["Time_s", "Raw_Dist_m", "Filt_Dist_m", "Speed_m_s", "TTC_s"])
        
        start_time = time.time()
        
        try: 
            while True:
                reading = front_laser.get_distance()
                if reading:
                    curr_dist = reading.dis
                    curr_time = time.time()
                    
                    # Run the filter
                    ttc = front_laser.calc_ttc(curr_dist, curr_time)
                    
                    # Grab the filtered values from the sensor's memory
                    filt_dist = front_laser.est_dist
                    filt_speed = front_laser.est_speed
                    
                    elapsed = round(curr_time - start_time, 2)
                    
                    # Log to CSV
                    writer.writerow([elapsed, curr_dist, filt_dist, filt_speed, ttc])
                    
                    # Print to terminal so you know it's working
                    print(f"RAW: {curr_dist:.2f}m | FILT: {filt_dist:.2f}m | SPD: {filt_speed:.2f}m/s | TTC: {ttc:.2f}s")

                    # Add a tiny delay to keep the CSV file size manageable
                    time.sleep(0.05)
        
        except KeyboardInterrupt:
            print("\nStopping and saving CSV...")
            front_laser.close()

if __name__ == "__main__":
    main()