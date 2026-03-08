import threading
import time
from sensors.tof_sensor_lib import TOFSensor

def tof_thread_worker(sensor_obj, system_state, state_lock):
    # Connect using the object passed from main.py
    if not sensor_obj.connect(): 
        print("TOF failed to connect.")
        return
    
    previous_state = False # Initialise once

    try: 
        while True:
            reading = sensor_obj.get_distance() # this simply gets distance
            current_state = False # Reset every loop

            if reading:
                # if reading.dis_status == 0 or reading.dis_status == 2: #dunno why not working
                curr_dist = reading.dis
                curr_time = time.time()
                ttc = sensor_obj.calc_ttc(curr_dist,curr_time)
                print(f"Distance: {curr_dist}m")
                # FRONT COLLISION TRIGGER
                if ttc < 3:
                    current_state = True
                
            # Lock only to update system_state
            with state_lock:
                system_state["FC"] = current_state
                
            # Handle printing ONLY if the state just changed
            #if current_state and not previous_state:
                #print(f"[WARNING]: Brake!")
            #elif not current_state and previous_state:
                #print(f"[INFO]: Safe!")
                
            previous_state = current_state

            time.sleep(0.05) # Reduce CPU laod
               
    except Exception as e:
        print(f"TOF Thread Error: {e}")
        
    finally:
        sensor_obj.close()
