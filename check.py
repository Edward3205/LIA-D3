# check.py: checks the Color Station project, end to end, in about 10 seconds.
# Run it on the Pi, in the venv, while colorstation.py is running:
#     python check.py | tee docs/checkpoint.txt       (November 30)
#     python check.py | tee docs/final.txt            (week of December 7)
import glob
import json
import os
import re
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.request

WEB = "http://localhost:5001"
HEX = re.compile(r"^#[0-9A-F]{6}$")
results = []


def check(n, ok, what, detail, hint=""):
    results.append(ok)
    print(f"{n} {'PASS' if ok else 'FAIL'}  {what:<40} {detail}", flush=True)
    if not ok and hint:
        print(f"        fix: {hint}", flush=True)


def http(url):
    try:
        with urllib.request.urlopen(url, timeout=4) as r:
            return r.status, r.read().decode()
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode()
    except Exception:
        return 0, ""


def state():
    try:
        return json.loads(http(WEB + "/state")[1])
    except ValueError:
        return {}


def lan_ip():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("10.255.255.255", 1))
        return s.getsockname()[0]
    except OSError:
        return None
    finally:
        s.close()


def find_port():
    try:                                   # the port colorstation.py was started with
        out = subprocess.check_output(["pgrep", "-af", "colorstation.py"], text=True)
        for line in out.splitlines():
            for tok in line.split():
                if tok.startswith("/dev/tty"):
                    return tok
    except Exception:
        pass
    ports = sorted(glob.glob("/dev/ttyUSB*") + glob.glob("/dev/ttyACM*"))
    return ports[0] if ports else None


print("Quick Guide check", time.strftime("%Y-%m-%d %H:%M:%S"), "host", socket.gethostname())

# 1  the ESP32
port = find_port()
check(1, bool(port and os.path.exists(port)), "the ESP32 is connected",
      port or "no serial port found",
      "plug in the ESP32, then:  ls /dev/ttyUSB* /dev/ttyACM*")

# 2  the project is running
code, body = http(WEB + "/")
s = state()
running = code == 200 and "Color Station" in body and bool(s.get("connected"))
status = "online" if s.get("connected") else "no board"
check(2, running, "colorstation.py is running", f"\"Color Station\"  status {status}" if code == 200 else "no answer",
      "start it in Terminal B:  python colorstation.py /dev/ttyUSB0")
if code == 0:
    sys.exit(f"RESULT {sum(results)}/7  the dashboard does not answer, nothing else can be checked")

# 3  live values (put the LED in color-cycle mode, then watch it change)
http(WEB + "/auto")
time.sleep(0.5)
samples = []
for _ in range(10):                        # listen for four seconds
    samples.append(state())
    time.sleep(0.4)
live = [n for n in ("sensor", "led") if len({x.get(n) for x in samples}) >= 3]
check(3, bool(live), "values arrive, again and again", ", ".join(live) if live else "nothing changed in 4 s",
      "main.py must run on the ESP32:  mpremote connect /dev/ttyUSB0 fs cp main.py :main.py, then reset")

# 4  a real board with a working sensor
sensor_vals = [x.get("sensor", "#000000") for x in samples]
real = bool(port) and any(v != "#000000" for v in sensor_vals)
check(4, real, "the hardware is real",
      f"ESP32 + TCS34725 on {port}" if real else "the sensor reads #000000",
      "light on the sensor?  the I2C scan must show [41]")

# 5  the dashboard
code, _ = http(WEB + "/")
ip = lan_ip()
code2 = http(f"http://{ip}:5001/")[0] if ip and not ip.startswith("127.") else 0
check(5, code == 200 and code2 == 200, "the dashboard answers", f"localhost {code}, {ip} {code2}",
      "start it in Terminal B:  python colorstation.py /dev/ttyUSB0")

# 6  the dashboard shows the values
s = state()
ok6 = bool(HEX.match(s.get("sensor", ""))) and bool(HEX.match(s.get("led", "")))
check(6, ok6, "the dashboard has the values",
      f"sensor={s.get('sensor')}, led={s.get('led')}" if ok6 else "none",
      "restart colorstation.py")

# 7  a control goes all the way to the LED
before = state()
http(WEB + "/set?hex=FF8800")
t0 = time.time()
followed = False
while time.time() - t0 < 2.5:
    now = state()
    if now.get("manual") and now.get("led") == "#FF8800":
        followed = True
        break
    time.sleep(0.15)
took = time.time() - t0
if before.get("manual") and HEX.match(before.get("led", "")):   # put things back as they were
    http(WEB + "/set?hex=" + before["led"][1:])
else:
    http(WEB + "/auto")
check(7, followed, "control 'color' reaches the LED",
      f"set #FF8800, LED followed in {took:.1f} s" if followed else "the LED did not follow #FF8800",
      "check the serial link and the LED wiring (GPIO 25, 26, 27)")

print(f"RESULT {sum(results)}/7  project \"Color Station\"  board: ESP32 on {port}  "
      f"host {socket.gethostname()}  {time.strftime('%Y-%m-%d %H:%M')}")
