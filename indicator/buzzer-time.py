import time
import RPi.GPIO as GPIO

BUZZER_PIN = 18   # change if your buzzer uses another GPIO

GPIO.setmode(GPIO.BCM)
GPIO.setup(BUZZER_PIN, GPIO.OUT)

# pattern: ON 0.3s, OFF 0.3s
pattern = [0.1, 0.1, 0.1, 0.2]

state = 0
buzzer_on = False
last_change = time.monotonic()

print("Starting monotonic buzzer test... Press CTRL+C to stop.")

try:
    while True:
        now = time.monotonic()

        if now - last_change >= pattern[state]:
            buzzer_on = not buzzer_on
            GPIO.output(BUZZER_PIN, buzzer_on)

            state = (state + 1) % len(pattern)
            last_change = now

        # other logic could run here without delay
        print("Program still running freely...")

except KeyboardInterrupt:
    print("Stopping test.")

finally:
    GPIO.output(BUZZER_PIN, False)
    GPIO.cleanup()