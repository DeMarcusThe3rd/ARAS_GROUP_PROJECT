import time
from radar_sensor_lib import DFRobot_C4001_UART, SPEED_MODE
from tof_sensor_lib import TOFSensor

bikeSpeed = 0

RADAR_1  = "/dev/ttyAMA0"   
RADAR_2  = "/dev/ttyAMA3"   
FRONT_LASER = "/dev/ttyAMA2" 


radar_1 = DFRobot_C4001_UART(Baud=9600, port=RADAR_1)
radar_2 = DFRobot_C4001_UART(Baud=9600, port=RADAR_2)
front_laser = TOFSensor(port=FRONT_LASER, baud=921600)

def setup_sensors():
    r1_ok = radar_1.begin()
    r2_ok = radar_2.begin()
    laser_ok = front_laser.connect()
    
    if laser_ok and r1_ok and r2_ok:
            print("--- ALL SENSORS ONLINE ---")
            radar_1.set_sensor_mode(SPEED_MODE)
            radar_2.set_sensor_mode(SPEED_MODE)
            return True
    else:
        print(f"Sensor Error! R1:{r1_ok} | R2:{r2_ok} | Laser:{laser_ok}")
        return False
    
def process_radar(radar_obj, label):
    """
    Processes a radar object and returns a simplified threat level.
    0 = Safe, 1 = Warning, 2 = Critical
    """
    target_count = radar_obj.get_target_number()
    if target_count > 0:
        speed = radar_obj.get_target_speed()
        dist  = radar_obj.get_target_range()
        
        if speed > 0.15:
            if dist < 5.0:
                print(f"[{label}] !!! CRITICAL !!! {dist:.1f}m")
                return 2
            elif dist < 12.0:
                print(f"[{label}] WARNING: {dist:.1f}m")
                return 1
    return 0

def main():
    if not setup_sensors():
        return

    try: 
        while True:
            if bikeSpeed > 20.0: # active only when moving 
                reading = front_laser.get_distance() 
                if reading: 
                    curr_dist = reading.dis
                    curr_time = time.time()
                    ttc = front_laser.calc_ttc(curr_dist,curr_time)
                    
                    if ttc < 1.5:
                        print(f"BRAKE!(TTC: {ttc:.1f}s) !!!")  # or output something here
                
                threat_left  = process_radar(radar_1, "LEFT-REAR")
                threat_right = process_radar(radar_2, "RIGHT-REAR")

                # Example: Combined alert logic
                if threat_left == 2 or threat_right == 2:
                    print(f"REAR CRITICAL: Car at {radar_1.get_target_speed:.1f}m! Closing Fast!")
                    
                elif threat_left == 1 or threat_right == 1:
                    print(f"REAR WARNING: Car at {radar_1.get_target_speed:.1f}m.")
  
                else:
                    print(f"Rear Detected: {radar_1.get_target_speed:.1f}m")
            #time.sleep(0.01)
            
    except KeyboardInterrupt:
        print("Stopped")
        front_laser.close()
        radar_1.ser.close() # Clean up radar ports too
        radar_2.ser.close()
    
if __name__ == "__main__":
    main()
