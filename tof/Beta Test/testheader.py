import time
from tof_sensor_lib import TOFSensor

front_laser = TOFSensor(port="/dev/serial0", baud=921600)

def main():
    if not front_laser.connect():
        print("Not Connected...")
        front_laser.close()
        return
    print("Laser is Connected.")
    
    try: 
        while True:
            reading = front_laser.get_distance() # this simply gets distance 
            if reading: # if reading is valid 
                distance = reading.dis
                status = reading.dis_status
                if status == 0 and distance < 1.5:
                     print(f"!!! CRITICAL WARNING: Object at {distance}m !!!")
                else:
                     print(f"Status: Safe ({distance}m)")
            
            # Simulated Loop Speed (e.g., 20Hz)
            time.sleep(0.05)

    except KeyboardInterrupt:
        print("Stopping Master System")
        front_laser.close()

if __name__ == "__main__":
    main()
            