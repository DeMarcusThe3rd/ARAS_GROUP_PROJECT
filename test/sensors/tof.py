import threading
import time
from sensors.tof_sensor_lib import TOFSensor

def tof_thread_worker(sensor_obj, system_state, state_lock):
    # Connect using the object passed from main.py
    if not sensor_obj.connect(): 
        print("TOF failed to connect.")
        return

    try: 
        while True:
            reading = sensor_obj.get_distance() # this simply gets distance
            if reading:
                # if reading.dis_status == 0 or reading.dis_status == 2: #dunno why not working
                curr_dist = reading.dis
                curr_time = time.time()
                ttc = sensor_obj.calc_ttc(curr_dist,curr_time)
                # print(f"Dist: {curr_dist:.2f}m | Strength: {reading.signal_strength:} | TTC: {ttc:.2f} s")

                with state_lock:
                    if ttc < 3:
                        system_state["FC"] = True
                        #print(f"BRAKE!")
                    else:
                        system_state["FC"] = False
                        
            time.sleep(0.01)         
               
    except Exception as e:
        print(f"TOF Thread Error: {e}")
        
    finally:
        sensor_obj.close()
