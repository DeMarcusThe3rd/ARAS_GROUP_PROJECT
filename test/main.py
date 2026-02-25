import time
from sensors.tof_sensor_lib import TOFSensor
from output.indicator import Indicator

def main():
    priority = ["FC", "BSL", "BSR", "LDL", "LDR", "TF1", "TF2", "PED" ]
    system_state = {
        "FC" : False,
        "BSL": False,
        "BSR": False,
        "LDL": False,
        "LDR": False,
        "TF1": False,
        "TF2": False,
        "PED": False
    }
    signal_state = None

    front_laser = TOFSensor()
    output = Indicator()
    
    if not front_laser.connect(): return

    try: 
        while True:
            reading = front_laser.get_distance() # this simply gets distance
            if reading:
                #if reading.dis_status == 0 or reading.dis_status == 2: #dunno why not working
                curr_dist = reading.dis
                curr_time = time.time()
                ttc = front_laser.calc_ttc(curr_dist,curr_time)
                print(f"Dist: {curr_dist:.2f}m | Strength: {reading.signal_strength:} | TTC: {ttc:.2f} s")

                if ttc < 1.5:
                    system_state["FC"] = True
                    print(f"BRAKE!")  
            
            # Priority System
            for sig in priority:
                if system_state.get(sig, False):
                    signal_to_display = sig
                    break
            if system_state["FC"]:
                output.display_signal("FC")
                system_state["FC"] = False
            else: 
                output.pixels.fill((0, 0, 0))
                output.pixels.show()
            
    except KeyboardInterrupt:
        print("Stopped")
        front_laser.close()

if __name__ == "__main__":
    main()
    
    