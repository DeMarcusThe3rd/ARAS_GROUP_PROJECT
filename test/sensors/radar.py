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
    
    try:
        while True:
            target_count = sensor_obj.get_target_number()
            
            dist = 0.0
            speed = 0.0
            
            if target_count > 0:
                raw_speed = sensor_obj.get_target_speed()
                
                if raw_speed < -0.3:
                    speed  = abs(raw_speed)
                    dist   = sensor_obj.get_target_range()
            
            with state_lock:
                # Trigger blind spot warning if object is approaching AND within 5 meters
                if speed > 0 and dist < 5.0:
                    system_state[state_key] = True
                    # print(f"WARNING: Vehicle in {state_key} blind spot!")
                else:
                    system_state[state_key] = False
            
            time.sleep(0.05)

    except Exception as e:
        print(f"Radar ({state_key}) Error: {e}")
        traceback.print_exc()  # <--- THIS IS THE MAGIC LINE