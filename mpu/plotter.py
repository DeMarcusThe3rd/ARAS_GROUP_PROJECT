import pandas as pd
import matplotlib.pyplot as plt

# 1. Update this to your new MPU CSV filename!
filename = "mpu_noise_test_2026-03-08_16-09-47.csv"
data = pd.read_csv(filename)

# 2. Set up a figure with 2 stacked subplots
fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(10, 8), sharex=True)

# --- TOP GRAPH: ACCELEROMETER (The Jittery Truth-Teller) ---
ax1.plot(data['Time_s'], data['Acc_X'], label='Accel X', color='red', alpha=0.7)
ax1.plot(data['Time_s'], data['Acc_Y'], label='Accel Y', color='green', alpha=0.7)
ax1.plot(data['Time_s'], data['Acc_Z'], label='Accel Z (Gravity)', color='blue', alpha=0.7)
ax1.set_title('Raw Accelerometer (Notice the massive vibration spikes)')
ax1.set_ylabel('Acceleration (m/s²)')
ax1.legend()
ax1.grid(True)

# --- BOTTOM GRAPH: GYROSCOPE (The Smooth Liar) ---
ax2.plot(data['Time_s'], data['Gyro_X'], label='Gyro X', color='red')
ax2.plot(data['Time_s'], data['Gyro_Y'], label='Gyro Y', color='green')
ax2.plot(data['Time_s'], data['Gyro_Z'], label='Gyro Z', color='blue')
ax2.set_title('Raw Gyroscope (Notice how it ignores the vibration)')
ax2.set_xlabel('Time (Seconds)')
ax2.set_ylabel('Rotation (deg/s)')
ax2.legend()
ax2.grid(True)

plt.tight_layout()
plt.savefig("mpu_noise_graph.png", dpi=300)
print("Graph successfully saved as 'mpu_noise_graph.png'!")