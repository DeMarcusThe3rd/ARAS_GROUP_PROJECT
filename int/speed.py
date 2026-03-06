from gpiozero import Button
import time

HALL_IN = 17 
WHEEL_CIRCUMFERENCE_M = 1.915

last_pulse_time = 0
current_speed_kmh = 0.0

hall_sensor = Button(HALL_IN, pull_up=True, bounce_time=0.05)

def calculate_speed():
    global last_pulse_time, current_speed_kmh 
    
    current_time = time.time()
    time_elapsed = current_time - last_pulse_time
    
    if time_elapsed > 0.05:
        speed_ms = WHEEL_CIRCUMFERENCE_M / time_elapsed
        current_speed_kmh = speed_ms * 3.6
        
        print(f"Current Speed: {current_speed_kmh:.1f} km/h")
        last_pulse_time = current_time

hall_sensor.when_pressed = calculate_speed

def main():
    print("Speedometer active. Waiting for wheel rotation...")
    global last_pulse_time, current_speed_kmh
    
    last_pulse_time = time.time()
    
    while True:
        print(f"Current Speed: {current_speed_kmh:.1f} km/h")

        try:
            if (time.time() - last_pulse_time) > 2.0:
                current_speed_kmh = 0.0
                
            time.sleep(0.1)
        
        except KeyboardInterrupt:
            print("Exit.")
            break
            
if __name__ == "__main__":
    main()
