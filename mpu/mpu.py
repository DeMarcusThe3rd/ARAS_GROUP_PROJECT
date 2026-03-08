import mpu6050
import math
import time
import smbus
import sys

# --- Hardware Setup ---
sensor = mpu6050.mpu6050(0x68)
MPU_ADDR = 0x68
PWR_MGMT_1 = 0x6B
CONFIG = 0x1A
bus = smbus.SMBus(1)

# --- Filter Tuning ---
ALPHA = 0.98  # 98% Gyro, 2% Accelerometer

def init_mpu():
    bus.write_byte_data(MPU_ADDR, PWR_MGMT_1, 0x00)
    bus.write_byte_data(MPU_ADDR, CONFIG, 0x05) 
    print("[INFO] MPU6050 awake. 10Hz hardware filter active.")

def calibrate_gyro(samples=300):
    print("[INFO] Keep sensor perfectly still! Calibrating gyro...")
    sum_x, sum_y, sum_z = 0.0, 0.0, 0.0
    
    for _ in range(samples):
        _, gyro = sensor.get_accel_data(), sensor.get_gyro_data()
        sum_x += gyro['x']
        sum_y += gyro['y']
        sum_z += gyro['z']
        time.sleep(0.002)
        
    return (sum_x/samples), (sum_y/samples), (sum_z/samples)

def main():
    init_mpu()
    gyro_off_x, gyro_off_y, gyro_off_z = calibrate_gyro()
    
    # State variables for the Complementary Filter
    filtered_pitch = 0.0
    filtered_roll = 0.0
    last_time = time.time()
    
    print("--- 🚀 IMU Filter Active 🚀 ---")
    
    try:
        while True:
            # 1. Calculate Delta Time (dt)
            current_time = time.time()
            dt = current_time - last_time
            last_time = current_time
            
            # 2. Grab fresh data
            accel = sensor.get_accel_data()
            gyro = sensor.get_gyro_data()
            
            # 3. Remove Gyro Drift Offset
            gyro_rate_x = gyro['x'] - gyro_off_x
            gyro_rate_y = gyro['y'] - gyro_off_y
            
            # 4. Calculate Absolute Accelerometer Angles (The 2% Leash)
            # Note: Assuming Z points down. Swap axes here if mounting sideways!
            acc_pitch = math.degrees(math.atan2(-accel['x'], math.sqrt((accel['y']**2) + (accel['z']**2))))
            acc_roll = math.degrees(math.atan2(accel['y'], accel['z']))
            
            # 5. THE COMPLEMENTARY FILTER
            filtered_pitch = ALPHA * (filtered_pitch + (gyro_rate_y * dt)) + (1.0 - ALPHA) * acc_pitch
            filtered_roll  = ALPHA * (filtered_roll  + (gyro_rate_x * dt)) + (1.0 - ALPHA) * acc_roll
            print(f"Pitch: {filtered_pitch:6.2f}° | Roll: {filtered_roll:6.2f}°")
            
            # Run at roughly 20Hz
            time.sleep(0.02) 
            
    except KeyboardInterrupt:
        print("\n[INFO] IMU Shutting down.")
        sys.exit()

if __name__ == "__main__":
    main()