import machine
import time

led = machine.Pin("LED", machine.Pin.OUT)

# Turn on LED
led.value(1)
time.sleep(0.5)  # Keep it on for 0.5 seconds

# Turn off LED
led.value(0)