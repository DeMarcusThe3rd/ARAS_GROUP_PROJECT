import time
from radar_sensor_lib import DFRobot_C4001_UART, SPEED_MODE

# Initialize sensor at 9600 baud
# /dev/serial0 is mapped internally in the lib to /dev/ttyAMA0
radar = DFRobot_C4001_UART(9600)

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
    
    try:
        while True:
            # get_target_number() triggers the serial read and parsing
            target_count = radar.get_target_number()
            
            if target_count > 0:
                speed  = radar.get_target_speed()
                dist   = radar.get_target_range()
                energy = radar.get_target_energy()
                
                # REAR COLLISION LOGIC
                # Only care about targets approaching (speed > 0.5)
                #if speed > 0.5:
                print(f"Target : {target_count} | Dist: {dist}m | Speed: {speed}m/s | Energy: {energy}")
                    
                    # Optional: Calculate TTC for the rear
                    # ttc = dist / speed
                    # if ttc < 2.0: print("WATCH OUT!")
            
            # The sensor updates at roughly 10-20Hz in UART mode
            time.sleep(0.05)

    except KeyboardInterrupt:
        print("Stopping...")

if __name__ == "__main__":
    main()