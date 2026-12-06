# main.py: ESP32 color sensor + RGB LED, controlled by the Pi over USB serial.
# Protocol in:  "C,RRGGBB" = lock LED to a color, "A" = color cycle
# Protocol out: "D,<sensor hex>,<led hex>,<manual 0/1>" every 200 ms
import sys, select, time
time.sleep(3)
from machine import Pin, I2C, PWM

COMMON_ANODE = False

# --- RGB LED ---------------------------------------------------------------
pr = PWM(Pin(25), freq=1000)
pg = PWM(Pin(26), freq=1000)
pb = PWM(Pin(27), freq=1000)
cur = (0, 0, 0)

def write_led(r, g, b):
    global cur
    cur = (r, g, b)
    if COMMON_ANODE:
        r, g, b = 255 - r, 255 - g, 255 - b
    pr.duty_u16(r * 257)
    pg.duty_u16(g * 257)
    pb.duty_u16(b * 257)

def hue_to_rgb(h):
    x = h / 60.0
    i = int(x)
    f = x - i
    q = 1 - f
    r, g, b = [(1, f, 0), (q, 1, 0), (0, 1, f),
               (0, q, 1), (f, 0, 1), (1, 0, q)][i % 6]
    return int(r * 255), int(g * 255), int(b * 255)

# --- TCS34725 color sensor (I2C 0x29) ---------------------------------------
i2c = I2C(0, scl=Pin(22), sda=Pin(21), freq=100000)
ADDR = 0x29
sensor_ok = False

def tcs_init():
    i2c.writeto_mem(ADDR, 0x80 | 0x00, b"\x01")   # power on
    time.sleep_ms(3)
    i2c.writeto_mem(ADDR, 0x80 | 0x00, b"\x03")   # power on + ADC enable
    i2c.writeto_mem(ADDR, 0x80 | 0x01, b"\xEB")   # integration ~50 ms
    i2c.writeto_mem(ADDR, 0x80 | 0x0F, b"\x01")   # gain 4x

def tcs_rgb():
    d = i2c.readfrom_mem(ADDR, 0xA0 | 0x14, 8)    # clear, red, green, blue
    c = d[0] | (d[1] << 8)
    r = d[2] | (d[3] << 8)
    g = d[4] | (d[5] << 8)
    b = d[6] | (d[7] << 8)
    if c == 0:
        return 0, 0, 0
    return (min(255, r * 255 // c),
            min(255, g * 255 // c),
            min(255, b * 255 // c))

try:
    tcs_init()
    sensor_ok = True
except OSError:
    print("TCS34725 not found: check wiring")

# --- Serial from the Pi ------------------------------------------------------
poll = select.poll()
poll.register(sys.stdin, select.POLLIN)
buf = ""
manual = False
mcolor = (0, 0, 0)

def handle(line):
    global manual, mcolor
    line = line.strip()
    if line == "A":
        manual = False
    elif line.startswith("C,") and len(line) == 8:
        try:
            v = int(line[2:], 16)
            mcolor = ((v >> 16) & 255, (v >> 8) & 255, v & 255)
            manual = True
        except ValueError:
            pass

# --- Main loop ---------------------------------------------------------------
hue = 0.0
sens = (0, 0, 0)
t_led = t_sens = time.ticks_ms()

while True:
    while poll.poll(0):
        ch = sys.stdin.read(1)
        if ch == "\n":
            handle(buf)
            buf = ""
        elif ch != "\r" and len(buf) < 20:
            buf += ch

    now = time.ticks_ms()

    if time.ticks_diff(now, t_led) >= 20:
        t_led = now
        if manual:
            write_led(*mcolor)
        else:
            hue = (hue + 0.5) % 360
            write_led(*hue_to_rgb(hue))

    if time.ticks_diff(now, t_sens) >= 200:
        t_sens = now
        if sensor_ok:
            try:
                sens = tcs_rgb()
            except OSError:
                pass
        print("D,%02X%02X%02X,%02X%02X%02X,%d" % (sens + cur + (1 if manual else 0,)))
