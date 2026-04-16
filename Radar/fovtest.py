import time
from radar_sensor_lib import DFRobot_C4001_UART, SPEED_MODE

RADAR_PORT = "/dev/ttyAMA2"   
radar = DFRobot_C4001_UART(Baud=9600, port=RADAR_PORT)

def setup_radar():
    print("Initializing Radar for FOV Testing...")
    radar.begin()
    radar.set_sensor_mode(SPEED_MODE) 
    
    # We cap the test range at 5 meters (500cm) so it doesn't pick up cars outside
    radar.set_detection_range(10, 500, 500)
    
    # MAX sensitivity for testing the absolute hardware limits
    radar.set_trig_sensitivity(9) 
    radar.set_keep_sensitivity(9)
    radar.set_delay(2, 2) # Very short delay so it updates instantly
    radar.set_fretting_detection(1) # Turn ON fretting to catch micro-movements
    print("Radar Ready. Walk to the edges and step toward the sensor!")

def main():
    setup_radar()        
    try:
        while True:
            target_count = radar.get_target_number()
            
            if target_count > 0:
                speed = radar.get_target_speed()
                dist  = radar.get_target_range()
                energy = radar.get_target_energy()
                
                # Create a visual bar so you can read the screen from far away
                bar = "█" * int(energy / 100) 
                print(f"\nDETECTED! Dist: {dist}m | Speed: {speed}m/s")
                print(f"Energy: {bar} ({energy})")
                
            else:
                # Keeps the terminal updating so you know it hasn't crashed
                print(".", end="", flush=True) 

            time.sleep(0.1)

    except KeyboardInterrupt:
        print("\nStopping FOV Test...")
        radar.ser.close()

if __name__ == "__main__":
    main()