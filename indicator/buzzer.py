import time
import RPi.GPIO as GPIO

BUTTON_PIN = 23
BUZZER_PIN = 18

GPIO.setmode(GPIO.BCM)

# Setup
GPIO.setup(BUTTON_PIN, GPIO.IN, pull_up_down=GPIO.PUD_DOWN)
GPIO.setup(BUZZER_PIN, GPIO.OUT)

# Create PWM
pwm = GPIO.PWM(BUZZER_PIN, 2000)
pwm.start(0)

while True:
    if GPIO.input(BUTTON_PIN) == GPIO.HIGH:
        pwm.ChangeDutyCycle(100)  # buzzer ON
    else:
        pwm.ChangeDutyCycle(0)   # buzzer OFF
    time.sleep(0.01)  # small delay