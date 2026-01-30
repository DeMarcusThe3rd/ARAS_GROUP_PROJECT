import time
from tof_sensor_lib import TOFSensor

def main():
    front_laser = TOFSensor()
    if not front_laser.connect(): return

    try: 
        while True:
            reading = front_laser.get_distance() # this simply gets distance
            if reading:
                #if reading.dis_status == 0 or reading.dis_status == 2: #dunno why not working
                curr_dist = reading.dis
                curr_time = time.time()
                ttc = front_laser.calc_ttc(curr_dist,curr_time)
                #print(f"Dist: {curr_dist:.2f}m | Strength: {reading.signal_strength:} | TTC: {ttc:.2f} s")

                if ttc < 1.5:
                    print(f"BRAKE!")  # or output something here
    
    except KeyboardInterrupt:
        print("Stopped")
        front_laser.close()

if __name__ == "__main__":
    main()
    
    