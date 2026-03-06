from mpu6050 import mpu6050
import time

def mpu(system_state, state_lock):
    sensor = mpu6050(0x68)
    angle_z = 0
    prev_time = time.time()

    while True:
        gyro = sensor.get_gyro_data()  # deg/s
        current_time = time.time()
        dt = current_time - prev_time
        prev_time = current_time

        angle_z += gyro['z'] * dt  # integrate to get angle

        #print(f"Angular velocity Z: {gyro['z']:.2f} deg/s")
        print(f"Rotation angle Z: {angle_z:.2f} deg")
        #print("-" * 40)

        with state_lock:
            if angle_z > 0:
                speed_limit = int(angle_z)
                system_state["TF2"] = True
            else:
                system_state["TF2"] = False
        
