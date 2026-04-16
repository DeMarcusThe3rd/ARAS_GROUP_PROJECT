import serial
import struct
import time
from collections import deque

class TOFParameter:
    def __init__(self):
        self.id = 0
        self.system_time = 0
        self.dis = 0.0        # Distance in meters
        self.dis_status = 0   # 0=Valid, 1=Weak, etc.
        self.signal_strength = 0
        self.range_precision = 0

class TOFSensor:
    def __init__(self, port="/dev/ttyAMA0", baud=921600):
        self.port = port
        self.baud = baud
        self.ser = None
        
        self.est_dist = None # old dist
        self.est_speed = 0.0 # old speed
        self.last_time = 0.0 # old time 
        
    def connect(self):
        """Opens the serial connection."""
        try:
            self.ser = serial.Serial(self.port, self.baud, timeout=0.01)
            print(f"Connected to TOF Sensor on {self.port}")
            return True
        
        except Exception as e:
            print(f"Error connecting to TOF Sensor: {e}")
            return False

    def close(self):
        if self.ser and self.ser.is_open:
            self.ser.close()

    def _read_raw_frame(self):
        """Internal method to hunt for a valid 16-byte frame."""
        if not self.ser or not self.ser.is_open:
            return None

        # Try to find the header
        # We limit the loop to avoid getting stuck forever in a master loop
        attempts = 0
        while attempts < 50: 
            attempts += 1
            byte1 = self.ser.read(1)
            
            if byte1 == b'\x57':
                byte2 = self.ser.read(1)
                if byte2 == b'\x00':
                    rest_data = self.ser.read(14)
                    
                    if len(rest_data) == 14:
                        data = b'\x57\x00' + rest_data
                        
                        # Verify Checksum
                        checksum = sum(data[:15]) & 0xFF
                        if checksum == data[15]:
                            return data
        return None

    def _decode_data(self, data):
        """Decodes the raw bytes into a TOFParameter object."""
        tof = TOFParameter()
        
        # Byte 3: ID
        tof.id = data[3] 
        
        # Bytes 4-7: System Time
        tof.system_time = struct.unpack("<I", data[4:8])[0] 

        # Bytes 8-10: Distance (3 bytes) -> padded to 4 bytes for unpack
        raw_dist_bytes = data[8:11] + b'\x00'
        raw_dist = struct.unpack("<I", raw_dist_bytes)[0]
        tof.dis = raw_dist / 1000.0  # Convert mm to meters

        tof.dis_status = data[11]
        
        # Bytes 12-13: Signal Strength
        tof.signal_strength = data[12] | (data[13] << 8)
        
        tof.range_precision = data[14]
        
        return tof

    def get_distance(self):
        """Public method to get the latest reading. Returns a TOFParameter object or None."""
        if not self.ser: return None
        
        # Optional: Clear buffer to get the absolute latest data (Good for collision avoidance)
        self.ser.reset_input_buffer()
        
        raw_data = self._read_raw_frame()
        if raw_data:
            return self._decode_data(raw_data)
        return None

    def calc_ttc(self, curr_dist, curr_time, curr_pitch):
        alpha = 0.6  # Trust the sensor distance 60%
        beta = 0.03  # lower to make TTC less sensitive
        PITCH_SAFE_MIN = -3.0 
        PITCH_SAFE_MAX = 3.0 
        MAX_BELIEVABLE_SPEED = 25.0   # in m/s
        
        if self.est_dist is None:       # only for the start
            self.est_dist = curr_dist
            self.last_time = curr_time
            return None
        
        dt = curr_time - self.last_time
        if dt <= 0: return None 
        
        raw_speed  = (curr_dist - self.est_dist) / dt
        
        if abs(raw_speed) > MAX_BELIEVABLE_SPEED:
            self.est_dist = curr_dist
            self.est_speed = 0.0
            self.last_time = curr_time # Keep time moving, but don't update distance
            return None
        
        # filtering 
        predict_dist = self.est_dist + (self.est_speed * dt)
        predict_speed = self.est_speed # since its derived from distance no need to calculate 
        error = curr_dist - predict_dist
        
        self.est_dist = predict_dist + (alpha * error)        # current actual distance is this based on alpha 
        self.est_speed = predict_speed + ((beta / dt) * error) # current actual speed is this 
        
        self.last_time = curr_time        
        
        if self.est_speed < -0.2:
            if PITCH_SAFE_MIN < curr_pitch < PITCH_SAFE_MAX:
                closing_speed = abs(self.est_speed)
                ttc = self.est_dist / closing_speed
                return ttc
        
        else:    # if negative then means we arent appraoching anything 
            return None

#==========================================#
#prints distance and stuff 
if __name__ == "__main__":
    sensor = TOFSensor(port="/dev/ttyAMA2", baud=921600)
    if sensor.connect():
        try:
            while True:
                data = sensor.get_distance()
                if data:
                    print(f"Dist: {data.dis:.3f}m | Status: {data.dis_status} | Sig: {data.signal_strength}")
                else:
                    print("No Data or Checksum Error")
                time.sleep(0.1)
        except KeyboardInterrupt:
            sensor.close()
            print("Exiting...") 
            
            #test psuh