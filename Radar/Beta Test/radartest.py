import serial
import time

# --- CONFIGURATION ---
PORT = '/dev/ttyAMA2'
BAUD_RATES = [115200, 9600] # We will try both

for baud in BAUD_RATES:
    print(f"\n--- TRYING BAUD RATE: {baud} ---")
    
    try:
        # Open port
        ser = serial.Serial(PORT, baud, timeout=1)
        
        # 1. Reset Buffer
        ser.reset_input_buffer()
        
        # 2. The "Soft Reset" (Stop then Start)
        print("   Sending 'sensorStop'...")
        ser.write(b"sensorStop\r\n")
        time.sleep(0.5)
        
        print("   Sending 'sensorStart'...")
        ser.write(b"sensorStart\r\n")
        time.sleep(0.5)
        
        # 3. Listen for 5 seconds
        start_time = time.time()
        print("   Listening for data...")
        
        found_data = False
        while time.time() - start_time < 5:
            if ser.in_waiting > 0:
                raw = ser.read(ser.in_waiting)
                
                # Check for ANY life signs
                try:
                    text = raw.decode('utf-8', errors='ignore').strip()
                    if len(text) > 0:
                        print(f"   [SUCCESS] Received: {text}")
                        found_data = True
                except:
                    print(f"   [HEX DATA] {raw}")
                    found_data = True
            
            time.sleep(0.05)
            
        if not found_data:
            print("   No response (Silence).")
        
        ser.close()
        
    except Exception as e:
        print(f"   Error: {e}")

print("\n--- DIAGNOSTIC COMPLETE ---")