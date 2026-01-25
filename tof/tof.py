import serial
import struct
import time

# BYTE RECEIVING (16 bytes)
# [0]  0x57        Header
# [1]  0x00
# [2]  Reserved
# [3]  ID
# [4]  Time LSB
# [5]  Time
# [6]  Time
# [7]  Time MSB
# [8]  Distance
# [9]  Distance
# [10] Distance
# [11] Status
# [12] Signal LSB
# [13] Signal MSB
# [14] Range precision
# [15] Checksum (sum of bytes 0–14)

PORT = "/dev/serial0"
BAUD = 921600

ser = serial.Serial(PORT, BAUD, timeout=0.01)

class TOFParameter:
    def __init__(self):
        self.id = 0
        self.system_time = 0
        self.dis = 0.0
        self.dis_status = 0
        self.signal_strength = 0
        self.range_precision = 0

def read_data():
    while True:
        byte1 = ser.read(1) # Read one byte to find the header start (0x57)

        if byte1 == b'\x57':
            byte2 = ser.read(1) # Check the second byte (0x00)

            if byte2 == b'\x00':
                rest_data = ser.read(14) # Read the remaining 14 bytes

                if len(rest_data) == 14:
                    data = b'\x57\x00' + rest_data

                    checksum = sum(data[:15]) & 0xFF
                    if checksum == data[15]:
                        return data          
        

def decode_data(data):
    tof = TOFParameter()

    tof.id = data[3] # Byte 3: ID

    tof.system_time = struct.unpack("<I", data[4:8])[0] # Bytes 4-7: System Time

    raw_dist_bytes = data[8:11] + b'\x00'
    raw_dist = struct.unpack("<I", raw_dist_bytes)[0]
    
    # Dividing by 256.0 effectively shifts the 32-bit int back to 24-bit alignment
    tof.dis = raw_dist / 1000.0

    tof.dis_status = data[11]
    tof.signal_strength = data[12] | (data[13] << 8)
    tof.range_precision = data[14]

    return tof

while True:
    ser.reset_input_buffer()
    dta = read_data()
    if dta:
        print("RAW:", [hex(b) for b in dta])
        tof = decode_data(dta)
        print(f"id: {tof.id}")
        print(f"system_time: {tof.system_time}")
        print(f"dis: {tof.dis:.3f} m")
        print(f"dis_status: {tof.dis_status}")
        print(f"signal_strength: {tof.signal_strength}")
        print(f"range_precision: {tof.range_precision}")
        print("")

    time.sleep(1)