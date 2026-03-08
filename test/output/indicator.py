#!/home/pi/adas_project_codes/sqenv/bin/python3
import board
import neopixel
import time
from sensors.mpu import mpu

class Indicator:

    def __init__(self, led_pin, num_leds=64, width=8, height=8, brightness=0.02):        

        # Configuration
        self.LED_PIN = led_pin
        self.NUM_LEDS = num_leds
        self.WIDTH = width
        self.HEIGHT = height
        self.BRIGHTNESS = brightness
        self.speed_limit = mpu

        # Initialize LED
        self.pixels = neopixel.NeoPixel(self.LED_PIN, self.NUM_LEDS, brightness=self.BRIGHTNESS, auto_write=False)

        # Signal Data
        # Blind Spot 
        self.BSS = [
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
        self.FC = [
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
        self.LDL = [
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
        self.LDR = [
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
        self.TF1 = [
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
        self.DIGITS = {
            '0': [0b1111,0b1001,0b1001,0b1001,0b1001,0b1001,0b1001,0b1111],
            '1': [0b0010,0b0110,0b0010,0b0010,0b0010,0b0010,0b0010,0b0111],
            '2': [0b1111,0b0001,0b0001,0b1111,0b1000,0b1000,0b1000,0b1111],
            '3': [0b1111,0b0001,0b0001,0b1111,0b0001,0b0001,0b0001,0b1111],
            '4': [0b1001,0b1001,0b1001,0b1111,0b0001,0b0001,0b0001,0b0001],
            '5': [0b1111,0b1000,0b1000,0b1111,0b0001,0b0001,0b0001,0b1111],
            '6': [0b1111,0b1000,0b1000,0b1111,0b1001,0b1001,0b1001,0b1111],
            '7': [0b1111,0b0001,0b0001,0b0010,0b0010,0b0100,0b0100,0b0100],
            '8': [0b1111,0b1001,0b1001,0b1111,0b1001,0b1001,0b1001,0b1111],
            '9': [0b1111,0b1001,0b1001,0b1111,0b0001,0b0001,0b0001,0b1111],
        }

        # Pedestrian
        self.PED = [
        0b00011000,
        0b00000000,
        0b00011100,
        0b00111010,
        0b01011010,
        0b00101000,
        0b00100100,
        0b00100100
        ]

    def clear(self):
        self.pixels.fill((0, 0, 0))
        self.pixels.show()
    
    def get_xy(self, x, y):
        return (y*self.WIDTH)+x

    def draw_symbol(self, symbol, color):
        self.pixels.fill((0,0,0)) # Clear
        for y in range(8):
            row_byte = symbol[y]
            for x in range(8):
                if row_byte & (1<<(7-x)):
                    index = self.get_xy(x, y)
                    self.pixels[index] = color
        self.pixels.show()

    def draw_speed(self, speed_limit, color):
        str_limit = f"{speed_limit:02d}"
        for i, digit_char in enumerate(str_limit):
            bitmap = self.DIGITS[digit_char]
            for y in range(8):
                row = bitmap[y]
                for x in range(4):
                    if row & (1 << (3-x)):
                        col = x + i*4
                        index = self.get_xy(col, y)
                        self.pixels[index] = color
        self.pixels.show()
        
    def display_signal(self, signal_type):
        if signal_type == "FC":
            self.draw_symbol(self.FC, (255, 0, 0)) # red
        elif signal_type == "BSL":
            self.draw_symbol(self.BSS, (255, 255, 0))   # yellow
        elif signal_type == "BSR":
            self.draw_symbol(self.BSS, (255, 255, 0))   # yellow
        elif signal_type == "LDL":
            self.draw_symbol(self.LDL, (0, 0, 255))  # blue
        elif signal_type == "LDR":
            self.draw_symbol(self.LDR, (0, 0, 255))  # blue
        elif signal_type == "TF1":
            self.draw_symbol(self.TF1, (255, 0, 0))  # red
        elif signal_type == "TF2":
            self.draw_speed(self.speed_limit, (255, 0, 0))  # red
        elif signal_type == "PED":
            self.draw_symbol(self.PED, (0, 255, 0))  # blue