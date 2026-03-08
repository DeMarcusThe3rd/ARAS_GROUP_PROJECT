import pandas as pd
import matplotlib.pyplot as plt

# 1. Load the CSV file (Remember to change this to your actual file name!)
filename = "retesting.csv"
data = pd.read_csv(filename)

# 2. Set up a figure with 2 subplots (2 rows, 1 column)
# sharex=True locks their timelines together so they perfectly align
fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(10, 8), sharex=True)

# --- TOP GRAPH: DISTANCE ---
ax1.plot(data['Time_s'], data['Raw_Dist_m'], label='Raw Distance', color='red', alpha=0.4)
ax1.plot(data['Time_s'], data['Filt_Dist_m'], label='Filtered Distance', color='blue', linewidth=2)
ax1.set_title('Time of Flight Sensor: Distance & Speed')
ax1.set_ylabel('Distance (Meters)')
ax1.legend()
ax1.grid(True)

# --- BOTTOM GRAPH: SPEED ---
ax2.plot(data['Time_s'], data['Speed_m_s'], label='Filtered Speed', color='green', linewidth=2)
# Draw a black dashed line at 0.0 m/s as a reference point for when you stop moving
ax2.axhline(0, color='black', linestyle='--', linewidth=1) 
ax2.set_xlabel('Time (Seconds)')
ax2.set_ylabel('Speed (m/s)')
ax2.legend()
ax2.grid(True)

# 3. Clean up the layout and save the image
plt.tight_layout()
plt.savefig("tof_filter_graph_with_speed.png", dpi=300)
print("Graph successfully saved as 'tof_filter_graph_with_speed.png'!")