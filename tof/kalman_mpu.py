import smbus
import time
import math
from Kalman import KalmanAngle

# --- Configuration ---
RestrictPitch = True
radToDeg = 57.2957786

# --- I2C & MPU6050 Registers ---
bus = smbus.SMBus(1) 
DeviceAddress = 0x68   
PWR_MGMT_1   = 0x6B
SMPLRT_DIV   = 0x19
CONFIG       = 0x1A
GYRO_CONFIG  = 0x1B
INT_ENABLE   = 0x38
ACCEL_XOUT_H = 0x3B
ACCEL_YOUT_H = 0x3D
ACCEL_ZOUT_H = 0x3F
GYRO_XOUT_H  = 0x43
GYRO_YOUT_H  = 0x45
GYRO_ZOUT_H  = 0x47

# --- State Variables ---
kalmanX = KalmanAngle()
kalmanY = KalmanAngle()
kalAngleX = 0.0
kalAngleY = 0.0
last_time = 0.0

def read_raw_data(addr):
    """Fetches and formats 16-bit signed data from the MPU6050."""
    high = bus.read_byte_data(DeviceAddress, addr)
    low = bus.read_byte_data(DeviceAddress, addr+1)
    value = ((high << 8) | low)
    if(value > 32768):
        value = value - 65536
    return value

def init_kalman_mpu():
    """Wakes the sensor, configures the Low Pass Filter, and seeds the Kalman starting angles."""
    global kalAngleX, kalAngleY, last_time
    
    # 1. Wake up MPU and set Digital Low Pass Filter
    bus.write_byte_data(DeviceAddress, SMPLRT_DIV, 7)
    bus.write_byte_data(DeviceAddress, PWR_MGMT_1, 1)
    bus.write_byte_data(DeviceAddress, CONFIG, int('0000110', 2)) 
    bus.write_byte_data(DeviceAddress, GYRO_CONFIG, 24)
    bus.write_byte_data(DeviceAddress, INT_ENABLE, 1)
    time.sleep(0.1)
    
    # 2. Get initial readings to "seed" the filter so it doesn't start at 0
    accX = read_raw_data(ACCEL_XOUT_H)
    accY = read_raw_data(ACCEL_YOUT_H)
    accZ = read_raw_data(ACCEL_ZOUT_H)
    
    if (RestrictPitch):
        roll = math.atan2(accY, accZ) * radToDeg
        pitch = math.atan(-accX / math.sqrt((accY**2) + (accZ**2))) * radToDeg
    else:
        roll = math.atan(accY / math.sqrt((accX**2) + (accZ**2))) * radToDeg
        pitch = math.atan2(-accX, accZ) * radToDeg

    kalmanX.setAngle(roll)
    kalmanY.setAngle(pitch)
    
    kalAngleX = roll
    kalAngleY = pitch
    last_time = time.time()
    
    print("[INFO] MPU6050 Hardware & Kalman Filter Initialized.")

def get_kalman_angles():
    """Reads raw data, processes the Kalman math, and returns (Pitch, Roll)."""
    global kalAngleX, kalAngleY, last_time
    
    # 1. Delta Time
    current_time = time.time()
    dt = current_time - last_time
    last_time = current_time
    
    # 2. Raw Accelerometer
    accX = read_raw_data(ACCEL_XOUT_H)
    accY = read_raw_data(ACCEL_YOUT_H)
    accZ = read_raw_data(ACCEL_ZOUT_H)
    
    # 3. Raw Gyroscope
    gyroX = read_raw_data(GYRO_XOUT_H)
    gyroY = read_raw_data(GYRO_YOUT_H)
    
    if (RestrictPitch):
        roll = math.atan2(accY, accZ) * radToDeg
        pitch = math.atan(-accX / math.sqrt((accY**2) + (accZ**2))) * radToDeg
    else:
        roll = math.atan(accY / math.sqrt((accX**2) + (accZ**2))) * radToDeg
        pitch = math.atan2(-accX, accZ) * radToDeg
        
    gyroXRate = gyroX / 131.0
    gyroYRate = gyroY / 131.0
    
    # 4. The Kalman Math Engine
    if (RestrictPitch):
        if((roll < -90 and kalAngleX > 90) or (roll > 90 and kalAngleX < -90)):
            kalmanX.setAngle(roll)
            kalAngleX = roll
        else:
            kalAngleX = kalmanX.getAngle(roll, gyroXRate, dt)
            
        if(abs(kalAngleX) > 90):
            gyroYRate = -gyroYRate
            
        kalAngleY = kalmanY.getAngle(pitch, gyroYRate, dt)
    else:
        if((pitch < -90 and kalAngleY > 90) or (pitch > 90 and kalAngleY < -90)):
            kalmanY.setAngle(pitch)
            kalAngleY = pitch
        else:
            kalAngleY = kalmanY.getAngle(pitch, gyroYRate, dt)
            
        if(abs(kalAngleY) > 90):
            gyroXRate = -gyroXRate
            
        kalAngleX = kalmanX.getAngle(roll, gyroXRate, dt)

    # REMEMBER: kalAngleX is Roll, kalAngleY is Pitch
    return kalAngleY, kalAngleX