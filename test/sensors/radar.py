import time
import traceback
from sensors.radar_sensor_lib import DFRobot_C4001_UART, SPEED_MODE

def radar_thread_worker(sensor_obj, state_key, system_state, state_lock):
    """
    state_key: Pass "BSL" for the left radar, and "BSR" for the right radar.
    """
    print(f"Starting Radar Thread for {state_key}...")
    
    # Based on your radar.py file, this library uses .begin()
    sensor_obj.begin()
    previous_state = False # Initialise once
    
    try:
        while True:
            target_count = sensor_obj.get_target_number()
            
            dist = 0.0
            speed = 0.0
            current_state = False # Reset every loop
            
            if target_count > 0:
                raw_speed = sensor_obj.get_target_speed()
                
                if raw_speed < -0.3:
                    speed  = abs(raw_speed)
                    dist   = sensor_obj.get_target_range()

            # BLIND SPOT WARNING TRIGGER
            if speed > 0 and dist < 5.0:
                current_state = True
            
            # Lock only to update system_state
            with state_lock:
                    system_state[state_key] = current_state
            
            # Handle printing ONLY if the state just changed
            if current_state and not previous_state:
                print(f"[WARNING]: Vehicle ENTERED {state_key} blind spot!")
            elif not current_state and previous_state:
                print(f"[INFO]: Vehicle CLEARED {state_key} blind spot.")
                
            previous_state = current_state # Update for the next loop 

            time.sleep(0.05) # Reduce CPU laod

    except Exception as e:
        print(f"Radar ({state_key}) Error: {e}")
        traceback.print_exc()  # <--- THIS IS THE MAGIC LINE