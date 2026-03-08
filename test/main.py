# source /home/pi/aras_project_codes/sqenv/bin/activate
import time
import board
import threading
from output.indicator import Indicator
from output.decision import Decision
from sensors.tof import tof_thread_worker
from sensors.radar import radar_thread_worker

from sensors.radar_sensor_lib import DFRobot_C4001_UART, SPEED_MODE 
from sensors.tof_sensor_lib import TOFSensor

# can tweak port connections here 
PORTS = {
    "RADAR_1": "/dev/ttyAMA0",
    "RADAR_2": "/dev/ttyAMA3",
    "FRONT_LASER": "/dev/ttyAMA2"
}

def setup_sensors():
    print("Setting up sensors...")
    
    front_laser = TOFSensor(port=PORTS["FRONT_LASER"], baud=921600)
    radar_1 = DFRobot_C4001_UART(Baud=9600, port=PORTS["RADAR_1"])
    #radar_2 = DFRobot_C4001_UART(Baud=9600, port=PORTS["RADAR_2"])
    
    # You can add specific startup routines here (e.g., radar_1.begin())
    print("Initializing Radar 1...")
    radar_1.begin()
    radar_1.set_sensor_mode(SPEED_MODE) 
    
    # Set sensitivity (0-9). 
    # Start at 7. Lower if you get false alarms from bushes.
    radar_1.set_detection_range(50,1500,1000)
    radar_1.set_trig_sensitivity(7) 
    radar_1.set_keep_sensitivity(8)
    radar_1.set_delay(5,10)
    radar_1.set_fretting_detection(0) # OFF 
    print("Radar 1 Ready.")
    
    
    front_laser.connect()
    
    return front_laser , radar_1 #, radar_2

def main():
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

    left_indicator = Indicator(board.D12)
    right_indicator = Indicator(board.D13)
    decision = Decision(left_indicator, right_indicator, 0) # left led, right led, led on hold time

    # Threads
    state_lock = threading.Lock()
    front_laser, radar_1 = setup_sensors()
    
    tof_thread = threading.Thread(
        target=tof_thread_worker, 
        args=(front_laser, system_state, state_lock), 
        daemon=True)
    
    tof_thread.start()
    
    radar_left_thread = threading.Thread(
        target=radar_thread_worker, 
        args=(radar_1, "BSL", system_state, state_lock), 
        daemon=True
    )
    radar_left_thread.start()

    #radar_right_thread = threading.Thread(
        #target=radar_thread_worker, 
        #args=(radar_2, "BSR", system_state, state_lock), 
        #daemon=True
    #)
    #radar_right_thread.start()
    
    #tof_mpu = threading.Thread(target=mpu, args=(system_state, state_lock), daemon=True)
    #tof_mpu.start() 

    try:
        while True:
            with state_lock:
                current_state = system_state.copy()
            decision.state(current_state)
            
            #print("--------------------wait time")
            time.sleep(0.05) # Reduce CPU laod
            #print("--------------------done wait")
            
    except KeyboardInterrupt:
        print("Stopped")

if __name__ == "__main__":
    main()
