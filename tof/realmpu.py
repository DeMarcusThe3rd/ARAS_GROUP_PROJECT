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

# --- THE MISSING FUNCTION ---
def read_sensor_data():
    """Returns the raw accel and gyro dictionaries."""
    return sensor.get_accel_data(), sensor.get_gyro_data()

def init_mpu():
    # Use 0x04 for 20Hz or 0x05 for 10Hz based on your vibration testing
    bus.write_byte_data(MPU_ADDR, PWR_MGMT_1, 0x00)
    bus.write_byte_data(MPU_ADDR, CONFIG, 0x05) 
    print("[INFO] MPU6050 awake. Hardware filter active.")

def calibrate_gyro(samples=300):
    print("[INFO] Keep sensor perfectly still! Calibrating gyro...")
    sum_x, sum_y, sum_z = 0.0, 0.0, 0.0
    for _ in range(samples):
        # Using the new function internally too
        _, gyro = read_sensor_data()
        sum_x += gyro['x']
        sum_y += gyro['y']
        sum_z += gyro['z']
        time.sleep(0.002)
    return (sum_x/samples), (sum_y/samples), (sum_z/samples)

# You can keep the main() block for standalone testing
def main():
    init_mpu()
    # ... rest of your testing code ...import mpu6050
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

# --- THE MISSING FUNCTION ---
def read_sensor_data():
    """Returns the raw accel and gyro dictionaries."""
    return sensor.get_accel_data(), sensor.get_gyro_data()

def init_mpu():
    # Use 0x04 for 20Hz or 0x05 for 10Hz based on your vibration testing
    bus.write_byte_data(MPU_ADDR, PWR_MGMT_1, 0x00)
    bus.write_byte_data(MPU_ADDR, CONFIG, 0x05) 
    print("[INFO] MPU6050 awake. Hardware filter active.")

def calibrate_gyro(samples=300):
    print("[INFO] Keep sensor perfectly still! Calibrating gyro...")
    sum_x, sum_y, sum_z = 0.0, 0.0, 0.0
    for _ in range(samples):
        # Using the new function internally too
        _, gyro = read_sensor_data()
        sum_x += gyro['x']
        sum_y += gyro['y']
        sum_z += gyro['z']
        time.sleep(0.002)
    return (sum_x/samples), (sum_y/samples), (sum_z/samples)

# You can keep the main() block for standalone testing
def main():
    init_mpu()
    # ... rest of your testing code ...