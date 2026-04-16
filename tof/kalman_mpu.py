import smbus
import time
import math
from Kalman import KalmanAngle

# --- Configuration ---
RestrictPitch = True
radToDeg = 57.2957786

# --- GYRO CALIBRATION OFFSETS ---
# Run the calibrate_gyro() function once while the sensor is flat and still, 
# then paste the resulting numbers here!
GYRO_X_OFFSET = -17.03
GYRO_Y_OFFSET = 2.90
GYRO_Z_OFFSET = 0.0  
TARE_PITCH = 0.0
TARE_ROLL = 0.0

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

def set_tare(samples=100):
    """Samples the current resting angle and sets it as the new zero-point."""
    global TARE_PITCH, TARE_ROLL
    print("[INFO] Calculating relative zero... Do not move the sensor.")
    
    pitch_sum = 0.0
    roll_sum = 0.0
    
    for _ in range(samples):
        # We call the Kalman filter to get the absolute angles
        p, r = get_kalman_angles()
        pitch_sum += p
        roll_sum += r
        time.sleep(0.01) # Wait 10ms between samples
        
    TARE_PITCH = pitch_sum / samples
    TARE_ROLL = roll_sum / samples
    
    print(f"[INFO] Tare Complete! New Zero Position -> Pitch: {TARE_PITCH:.2f}°, Roll: {TARE_ROLL:.2f}°")
    return TARE_PITCH, TARE_ROLL
    
    
def read_raw_data(addr, max_retries=3):
    """Fetches 16-bit signed data from the MPU6050 with hardware retry logic."""
    for attempt in range(max_retries):
        try:
            high = bus.read_byte_data(DeviceAddress, addr)
            low = bus.read_byte_data(DeviceAddress, addr+1)
            value = ((high << 8) | low)
            if(value > 32768):
                value = value - 65536
            return value
        except OSError:
            # If the I2C bus drops out, wait 5 milliseconds and try again
            time.sleep(0.005)
            
    # If it fails 3 times in a row (e.g. a wire completely fell out), 
    # return 0 so the script survives without hard crashing.
    return 0

def calibrate_gyro(samples=300):
    """Reads the gyro while stationary to calculate the baseline zero-rate error."""
    print("[INFO] Keep sensor perfectly still! Calibrating gyro...")
    sum_x, sum_y, sum_z = 0.0, 0.0, 0.0
    
    # Temporarily wake the sensor just for calibration
    bus.write_byte_data(DeviceAddress, PWR_MGMT_1, 1)
    time.sleep(0.1)
    
    for _ in range(samples):
        sum_x += read_raw_data(GYRO_XOUT_H)
        sum_y += read_raw_data(GYRO_YOUT_H)
        sum_z += read_raw_data(GYRO_ZOUT_H)
        time.sleep(0.002)
        
    bias_x = sum_x / samples
    bias_y = sum_y / samples
    bias_z = sum_z / samples
    
    print(f"[INFO] Calibration Complete!")
    print(f"[INFO] Copy these to the top of your script -> GYRO_X_OFFSET = {bias_x:.2f}, GYRO_Y_OFFSET = {bias_y:.2f}")
    return bias_x, bias_y, bias_z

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
    
    # 3. Raw Gyroscope (APPLYING CALIBRATION OFFSETS HERE)
    gyroX = read_raw_data(GYRO_XOUT_H) - GYRO_X_OFFSET
    gyroY = read_raw_data(GYRO_YOUT_H) - GYRO_Y_OFFSET
    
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

if __name__ == "__main__":
    try:
        # 1. Initialize the hardware and math engine
        init_kalman_mpu()
        
        # 2. Set the current physical mounting angle as "Zero"
        set_tare() 
        
        print("Starting relative MPU6050 stream... Press Ctrl+C to stop.")
        
        while True:
            # Get the absolute hardware angles
            abs_pitch, abs_roll = get_kalman_angles()
            
            # Subtract the tare offsets to get relative angles
            rel_pitch = abs_pitch - TARE_PITCH
            rel_roll = abs_roll - TARE_ROLL
            
            # Print the RELATIVE angles
            print(f"Rel Pitch: {rel_pitch:7.2f}° | Rel Roll: {rel_roll:7.2f}°")
            
            time.sleep(0.05)
            
    except KeyboardInterrupt:
        print("\nMPU6050 test stopped.")