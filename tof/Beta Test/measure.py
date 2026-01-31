import time
from tof_sensor_lib import TOFSensor

def measure_hz():
    front_laser = TOFSensor()
    if not front_laser.connect(): return

    print("Measuring Sensor Speed (Hz)... Move the sensor around!")
    
    count = 0
    start_time = time.time()
    
    try:
        while True:
            # This line WAITS for the sensor to send 16 bytes
            reading = front_laser.get_distance()
            
            if reading:
                count += 1
            
            # Check if 1 second has passed
            elapsed = time.time() - start_time
            if elapsed >= 1.0:
                print(f"--> Actual Speed: {count} Hz")
                count = 0
                start_time = time.time()

    except KeyboardInterrupt:
        front_laser.close()

if __name__ == "__main__":
    measure_hz()