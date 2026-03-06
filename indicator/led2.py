# source /home/pi/aras_project_codes/sqenv/bin/activate
import board
import neopixel
import time

# Configuration
LED_PIN = board.D12
NUM_LEDS = 64
WIDTH = 8
HEIGHT = 8
BRIGHTNESS = 0.02
speed_limit = 90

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

# Traffic Sign (2) Speed Number
DIGITS = {
    '0': [0b0111,0b0101,0b0101,0b0101,0b0101,0b0101,0b0101,0b0111],
    '1': [0b0010,0b0110,0b0010,0b0010,0b0010,0b0010,0b0010,0b0111],
    '2': [0b0111,0b0001,0b0001,0b0111,0b0100,0b0100,0b0100,0b0111],
    '3': [0b0111,0b0001,0b0001,0b0111,0b0001,0b0001,0b0001,0b0111],
    '4': [0b0101,0b0101,0b0101,0b0111,0b0001,0b0001,0b0001,0b0001],
    '5': [0b0111,0b0100,0b0100,0b0111,0b0001,0b0001,0b0001,0b0111],
    '6': [0b0111,0b0100,0b0100,0b0111,0b0101,0b0101,0b0101,0b0111],
    '7': [0b0111,0b0001,0b0001,0b0001,0b0001,0b0001,0b0001,0b0001],
    '8': [0b0111,0b0101,0b0101,0b0111,0b0101,0b0101,0b0101,0b0111],
    '9': [0b0111,0b0101,0b0101,0b0111,0b0001,0b0001,0b0001,0b0111],
}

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

def draw_speed(speed_limit, color):
    pixels.fill((0,0,0)) # Clear
    str_limit = f"{speed_limit:02d}"
    for i, digit_char in enumerate(str_limit):
        bitmap = DIGITS[digit_char]
        for y in range(8):
            row = bitmap[y]
            for x in range(4):
                if row & (1 << (3-x)):
                    col = x + i*4
                    index = get_xy(col, y)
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
        draw_speed(speed_limit, (0, 0, 255))  # blue
    elif signal_type == "PED":
        draw_symbol(PED, (0, 255, 0))  # blue
        
try:
    while True:
        # display_signal("BSS")
        # time.sleep(4)
        # display_signal("FC")
        # time.sleep(4)
        # display_signal("LDL")
        # time.sleep(4)
        # display_signal("LDR")
        # time.sleep(4)
        # display_signal("TF1")
        # time.sleep(4)
        display_signal("TF2")
        time.sleep(4)
        display_signal("PED")
        time.sleep(4)
        
except KeyboardInterrupt:
    pixels.fill((0, 0, 0))
    pixels.show()
    print("\nProgram Stopped")