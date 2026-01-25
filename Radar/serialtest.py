"""
serial0 = GPPIO 14 and GPIO 15
ttyAMA2 = GPIO 4 and GPIO 5
ttyAMA3 = GPIO 8 and GPIO 9
"""

import serial
import time

ser = serial.Serial('/dev/ttyAMA3', 9600, timeout=1) 

print("Testing Loopback (Pi talking to itself)...")
ser.write(b"Hello World\n")
time.sleep(0.1)
received = ser.readline().decode()

if "Hello World" in received:
    print("SUCCESS: The Pi serial port is working!")
else:
    print("FAILURE: The Pi cannot hear itself. Check config.")