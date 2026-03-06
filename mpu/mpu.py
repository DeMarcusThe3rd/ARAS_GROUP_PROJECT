import mpu6050
import time
import sys

# Create a new Mpu6050 object (renamed the variable to 'sensor' so it doesn't conflict with the module name)
sensor = mpu6050.mpu6050(0x68)

def read_sensor_data():
    # Read the data dictionaries
    accel_data = sensor.get_accel_data()
    gyro_data = sensor.get_gyro_data()
    temp_data = sensor.get_temp()
    
    return accel_data, gyro_data, temp_data

print("Starting IMU Dashboard... Press Ctrl+C to stop.")
time.sleep(1)

try:
    while True:
        try:
            # 1. Grab the data
            accel, gyro, temp = read_sensor_data()

            # 2. Print the formatted dashboard
            print("=" * 45)
            print(f"🌡️  Temperature : {temp:5.1f} °C")
            print("-" * 45)
            # Accelerometer data is typically in 'g' (1g = 9.8m/s^2)
            print("🚀 Accelerometer (m/s²)   :")
            print(f"    X: {accel['x']:6.2f} | Y: {accel['y']:6.2f} | Z: {accel['z']:6.2f}")
            print("-" * 45)
            # Gyroscope data is typically in degrees per second (°/s)
            print("🌀 Gyroscope     (°/s) :")
            print(f"    X: {gyro['x']:6.2f} | Y: {gyro['y']:6.2f} | Z: {gyro['z']:6.2f}")
            print("=" * 45)
            print() # Add a blank line between reads for scrolling readability

            # Wait for 1 second
            time.sleep(1)

        # 3. The I2C Crash Shield
        except OSError as e:
            if e.errno == 121:
                print("⚠️ [WARNING] I2C connection lost! Retrying...")
                time.sleep(0.1)
                continue
            else:
                raise # If it's a different error, crash normally

except KeyboardInterrupt:
    print("\nDashboard closed.")
    sys.exit()