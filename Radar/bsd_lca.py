import time
import csv 
from datetime import datetime
from radar_sensor_lib import DFRobot_C4001_UART, SPEED_MODE

RADAR_1 = "/dev/ttyAMA2"
radar = DFRobot_C4001_UART(Baud=9600, port=RADAR_1)

# min < dist < max (detetcion range for BSD)
BSD_MIN_DIST = 0.8
BSD_MAX_DIST = 5.0
BASE_TOL = 10
VEL_TOL_GAIN = 1
BSD_TRIGGER_ON = 3
BSD_TRIGGER_OFF = 1
BSD_MIN_ENERGY = 5000       # reject weak reflections

LCA_MAX_DIST = 15.0
LCA_MIN_ENERGY = 500       # 
LCA_COOLDOWN_FRAMES = 5    # Frames the LED stays on after TTC > 2.5s

def setup_radar():
    print("Initializing Radar...")
    radar.begin()
    radar.set_sensor_mode(SPEED_MODE)
    
    radar.set_detection_range(50, 2000, 1200)   # min max trig in cm 

    radar.set_trig_sensitivity(8)   # keep has to be higher than trig 
    radar.set_keep_sensitivity(9)

    radar.set_delay(2, 5)
    radar.set_fretting_detection(0)
    print("Radar Ready.")

def LCA(distance, velocity, energy):
    lca_valid_energy = energy > LCA_MIN_ENERGY
    approaching_obj = velocity < -0.2
    
    if approaching_obj:
        ttc = distance / abs(velocity)
        
    else:
        ttc = float('inf')
    
    lca_trigger = (
    distance < LCA_MAX_DIST and
    lca_valid_energy and
    approaching_obj and
    ttc < 5
)
    return lca_trigger, ttc

def main():
    setup_radar()
    
    valid_counter = 0
    prev_dist = None
    same_object = False
    bsd_active = False
    lca_cooldown_counter = 0
    
    try:
        while True:
            target_count = radar.get_target_number()

            dist = 0
            speed = 0
            energy = 0
            
            lca_trigger = False
            ttc = float('inf')
            
            if target_count > 0:
                raw_speed = radar.get_target_speed()
                speed = raw_speed
                dist = radar.get_target_range()         #meters
                energy = radar.get_target_energy()

                # Some thresholds to filter noise and irrelevant objects 
                in_bsd_zone = (BSD_MIN_DIST < dist < BSD_MAX_DIST)      # only trigger if in BSD zone
                strong_signal = (energy > BSD_MIN_ENERGY)               # only trigger if higher than energy threshold 
                condition = (in_bsd_zone and strong_signal)      
                
                # check if the radar is detecting the same object, based on distance tolerance (see if it jumps) 
                same_object = True     
                if prev_dist is not None:
                    dynamic_tol = BASE_TOL + VEL_TOL_GAIN * abs(speed)
                    same_object = abs(dist - prev_dist) < dynamic_tol
                    
                if condition and same_object:   
                    valid_counter += 1      # if fulfill all conditions, its considered a target 
                    
                else:
                    valid_counter = max(0, valid_counter - 3)  # decay instead of reset
                
                if valid_counter >= BSD_TRIGGER_ON:
                    bsd_active = True

                elif valid_counter <= BSD_TRIGGER_OFF:
                    bsd_active = False
                    
                prev_dist = dist
                
                raw_lca_trigger, ttc = LCA(dist, speed, energy)
                print(f"{dist:.2f}m | {speed:.2f}m/s | E:{energy} | C:{valid_counter}")    # will come here regardless 

            else: # no targets detected
                valid_counter = 0 
                prev_dist = None

            if bsd_active:
                #print(f">>> [BSD WARNING] | Dist={dist:.2f}m | Speed={speed:.2f} m/s | Energy={energy} <<<")
                print("")
                
            if lca_trigger:
                print(f">>> [LCA WARNING] | Dist={dist:.2f}m | TTC={ttc:.2f}s | Speed={speed:.2f}")
                
            time.sleep(0.05)

    except KeyboardInterrupt:
        print(f"\nStopping")
        radar.ser.close()
    
if __name__ == "__main__":
    main()