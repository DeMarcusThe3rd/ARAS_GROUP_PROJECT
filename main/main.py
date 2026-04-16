# source /home/pi/aras_project_codes/sqenv/bin/activate
import time
import board
import threading

from sensors.tof import tof_thread_worker
from sensors.radar import radar_thread_worker
from sensors.radar_sensor_lib import DFRobot_C4001_UART, SPEED_MODE 
from sensors.tof_sensor_lib import TOFSensor
from sensors.button import TurnSignals

from output.led import LED
from output.buzzer import Buzzer
from output.decision import Decision
from camera.inference import Camera
from web import server as web_server

# can tweak port connections here 
PORTS = {
    "RADAR_1": "/dev/ttyAMA2",  #Left
    "RADAR_2": "/dev/ttyAMA3",  # Right
    "FRONT_LASER": "/dev/ttyAMA4"
}

def setup_sensors():
    print("Setting up sensors...")
    
    front_laser = TOFSensor(port=PORTS["FRONT_LASER"], baud=921600)
    radar_1 = DFRobot_C4001_UART(Baud=9600, port=PORTS["RADAR_1"])
    radar_2 = DFRobot_C4001_UART(Baud=9600, port=PORTS["RADAR_2"])
    
    # You can add specific startup routines here (e.g., radar_1.begin())
    print("Initializing Radar 1...")
    radar_1.begin()
    radar_2.begin()
    radar_1.set_sensor_mode(SPEED_MODE) 
    radar_2.set_sensor_mode(SPEED_MODE) 
    
    # Set sensitivity (0-9). 
    # Start at 7. Lower if you get false alarms from bushes.
    radar_1.set_detection_range(50,1500,1000)
    radar_1.set_trig_sensitivity(7) 
    radar_1.set_keep_sensitivity(8)
    radar_1.set_delay(5,10)
    radar_1.set_fretting_detection(0) # OFF 
    print("Radar 1 Ready.")
    
    radar_2.set_detection_range(50,1500,1000)
    radar_2.set_trig_sensitivity(7) 
    radar_2.set_keep_sensitivity(8)
    radar_2.set_delay(5,10)
    radar_2.set_fretting_detection(0) # OFF 
    print("Radar 2 Ready.")
    
    front_laser.connect()
    
    return front_laser , radar_1 , radar_2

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
    var = {
        "TTC": None,
        "Speed Limit": None,
        "Speed": None
    }
    enabled_features = {
        "FC" : True,
        "BS" : True,
        "LD" : False,
        "TF" : False
    }

    # Initialization
    left_LED = LED(board.D12)
    right_LED = LED(board.D13)
    buzzer = Buzzer(18)
    turn_signals = TurnSignals(17, 27, system_state)
    decision = Decision(left_LED, right_LED, buzzer, 0, system_state) # left led, right led, led on hold time

    # Threads
    state_lock = threading.Lock()
    front_laser, radar_1, radar_2 = setup_sensors()
    web_server.init(system_state, var, enabled_features, state_lock)
    camera = Camera(web_server)

    flask_thread = threading.Thread(target=web_server.start_server, daemon=True)
    flask_thread.start()

    tof_thread = threading.Thread(
        target=tof_thread_worker, 
        args=(front_laser, system_state, var, enabled_features, state_lock), 
        daemon=True)
    tof_thread.start()
    
    radar_left_thread = threading.Thread(
        target=radar_thread_worker, 
        args=(radar_1, "BSL", system_state, enabled_features, state_lock), 
        daemon=True
    )
    radar_left_thread.start()

    radar_right_thread = threading.Thread(
        target=radar_thread_worker, 
        args=(radar_2, "BSR", system_state, enabled_features, state_lock), 
        daemon=True
    )
    radar_right_thread.start()
    
    camera_thread = threading.Thread(
        target=camera.run, 
        args=(system_state, var, enabled_features, state_lock), 
        daemon=True
    )
    camera_thread.start() 

    try:
        while True:
            with state_lock:
                current_state = system_state.copy()
            decision.state(current_state, var)
            buzzer.update()
            
            #print("--------------------wait time")
            time.sleep(0.05) # Reduce CPU laod
            #print("--------------------done wait")
            
    except KeyboardInterrupt:
        print("Stopped")
        turn_signals.cleanup()
        buzzer.stop()
        left_LED.clear()
        right_LED.clear()

if __name__ == "__main__":
    main()
