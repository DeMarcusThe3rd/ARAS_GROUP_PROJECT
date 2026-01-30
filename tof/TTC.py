import time
from tof_sensor import TOFSensor
from collections import deque

# some constants
CALC_INTERVAL = 0.05 # calculate the TTC every 0.05 seconds
window = deque(maxlen=5)

def calc_ttc(curr_dist, curr_time):
    window.append((curr_time,curr_dist))
    
    if len(window)<5:
        return 0.0
    
    old_time, old_dist = window[0]
    dt = curr_time - old_time
    if dt == 0: return 0.0  
    
    rel_speed = (old_dist - curr_dist)/dt
    if rel_speed > 0.1: #if positive, means if appoaching an object
        ttc = curr_dist/rel_speed
        #print(f"Dist: {curr_dist:.2f}m | Speed: {rel_speed:.1f} m/s | TTC: {ttc:.2f} s")
        return ttc
    
    else:    # if negative then means we arent appraoching anything 
        return 999.0

def main():
    front_laser = TOFSensor()
    if not front_laser.connect(): return

    try: 
        while True:
            reading = front_laser.get_distance() # this simply gets distance
            if reading:
                #if reading.dis_status == 0 or reading.dis_status == 2:
                curr_dist = reading.dis
                curr_time = time.time()
                ttc = calc_ttc(curr_dist,curr_time)
                #print(f"Dist: {curr_dist:.2f}m | Strength: {reading.signal_strength:} | TTC: {ttc:.2f} s")

                if ttc < 1.5:
                    print(f"BRAKE!")  # or output something here
    
    except KeyboardInterrupt:
        print("Stopped")
        front_laser.close()

if __name__ == "__main__":
    main()
    
    