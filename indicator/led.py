#!/home/pi/adas_project_codes/sqenv/bin/python3
import board
import neopixel
import time

# Configuration
LED_PIN = board.D18
NUM_LEDS = 64
WIDTH = 8
HEIGHT = 8
BRIGHTNESS = 0.02

# Initialize LED
pixels = neopixel.NeoPixel(LED_PIN, NUM_LEDS, brightness=BRIGHTNESS, auto_write=False)

# Signal Data
# Blind Spot
BSS = [
  0b00000000,
  0b00000000,
  0b00000000,
  0b00000000,
  0b00000000,
  0b11111111,
  0b11111111,
  0b00000000
]

# Forward Collision
FC = [
  0b00000000,
  0b11111111,
  0b11111111,
  0b00000000,
  0b00000000,
  0b00000000,
  0b00000000,
  0b00000000
]

# Lane Deviation Left
LDL = [
  0b01010000,
  0b01000000,
  0b01010000,
  0b01000000,
  0b01010000,
  0b01000000,
  0b01010000,
  0b01000000
]

# Lane Deviation Right
LDR = [
  0b00000101,
  0b00000001,
  0b00000101,
  0b00000001,
  0b00000101,
  0b00000001,
  0b00000101,
  0b00000001
]

# Traffic Sign (1) Bump
TF1 = [
  0b00111100,
  0b01000010,
  0b10000001,
  0b10011001,
  0b10111101,
  0b10000001,
  0b01000010,
  0b00111100
]

# Traffic Sign (2) Speed
TF2 = [
  0b00000000,
  0b00000000,
  0b00000000,
  0b00000000,
  0b00000000,
  0b00000000,
  0b00000000,
  0b00000000
]

# Pedestrian
PED = [
  0b00011000,
  0b00000000,
  0b00011100,
  0b00111010,
  0b01011010,
  0b00101000,
  0b00100100,
  0b00100100
]

def get_xy(x, y):
    return (y*WIDTH)+x

def draw_symbol(symbol, color):
    pixels.fill((0,0,0)) # Clear
    for y in range(8):
        row_byte = symbol[y]
        for x in range(8):
            if row_byte & (1<<(7-x)):
                index = get_xy(x, y)
                pixels[index] = color
    pixels.show()
    
def display_signal(signal_type):
    if signal_type == "BSS":
        draw_symbol(BSS, (255, 0, 0))   # red
    elif signal_type == "FC":
        draw_symbol(FC, (255, 255, 0)) # yellow
    elif signal_type == "LDL":
        draw_symbol(LDL, (0, 0, 255))  # blue
    elif signal_type == "LDR":
        draw_symbol(LDR, (0, 0, 255))  # blue
    elif signal_type == "TF1":
        draw_symbol(TF1, (255, 0, 0))  # red
    elif signal_type == "TF2":
        draw_symbol(TF2, (255, 0, 0))  # red
    elif signal_type == "PED":
        draw_symbol(PED, (0, 255, 0))  # blue
        
try:
    while True:
        display_signal("BSS")
        print("BSS")
        time.sleep(4)
        display_signal("FC")
        print("FC")
        time.sleep(4)
        display_signal("LDL")
        print("LDL")
        time.sleep(4)
        display_signal("LDR")
        print("LDR")
        time.sleep(4)
        display_signal("TF1")
        print("TF1")
        time.sleep(4)
        display_signal("TF2")
        print("TF2")
        time.sleep(4)
        display_signal("PED")
        print("PED")
        time.sleep(4)
        
except KeyboardInterrupt:
    pixels.fill((0, 0, 0))
    pixels.show()
    print("\nProgram Stopped")