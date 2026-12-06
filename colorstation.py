# colorstation.py: ESP32 color sensor + RGB LED, browser dashboard.
# Usage: python colorstation.py [serial_port]
import glob, re, sys, threading, time
import serial
from flask import Flask, jsonify, request, Response

if len(sys.argv) > 1:
    PORT = sys.argv[1]
else:
    ports = glob.glob("/dev/ttyUSB*") + glob.glob("/dev/ttyACM*")
    PORT = ports[0] if ports else "/dev/ttyUSB0"
BAUD = 115200
WEB_PORT = 5001          # 5000 is used by app.py

state = {"sensor": "#000000", "led": "#000000", "manual": False, "connected": False}
lock = threading.Lock()
ser = None

def send(cmd):
    with lock:
        if ser and ser.is_open:
            try:
                ser.write((cmd + "\n").encode())
            except serial.SerialException:
                pass

def reader():
    global ser
    while True:
        try:
            s = serial.Serial(PORT, BAUD, timeout=1)
            time.sleep(2)                      # ESP32 resets when the port opens
            with lock:
                ser = s
                state["connected"] = True
            while True:
                raw = s.readline().decode(errors="ignore").strip()
                parts = raw.split(",")
                if len(parts) == 4 and parts[0] == "D":
                    with lock:
                        state["sensor"] = "#" + parts[1]
                        state["led"] = "#" + parts[2]
                        state["manual"] = parts[3] == "1"
        except (serial.SerialException, OSError) as e:
            print("serial error:", e)
            with lock:
                state["connected"] = False
                ser = None
            time.sleep(1)

app = Flask(__name__)

PAGE = r"""<!doctype html><html><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Color Station</title>
<style>
body{font-family:system-ui,sans-serif;max-width:480px;margin:20px auto;padding:0 14px}
.sw{height:90px;border-radius:12px;border:1px solid #888;display:flex;align-items:center;justify-content:center;font:700 22px monospace}
h3{margin:18px 0 6px}
.row{display:flex;gap:8px;align-items:center;margin-top:8px}
input[type=color]{width:64px;height:44px;padding:0;border:none}
input[type=text]{flex:1;font:20px monospace;padding:8px}
button{padding:10px 14px;font-size:16px}
#mode{font-weight:600}
</style></head><body>
<h2>Color Station <small id="conn"></small></h2>
<h3>Sensor reads</h3><div class="sw" id="sens">--</div>
<h3>LED shows <span id="mode"></span></h3><div class="sw" id="led">--</div>
<h3>Set the LED</h3>
<div class="row">
<input type="color" id="pick" value="#ff0000">
<input type="text" id="hex" value="#FF0000" maxlength="7">
<button id="set">Set</button>
</div>
<div class="row"><button id="auto">Clear: back to color cycle</button></div>
<script>
const $=id=>document.getElementById(id);
function txt(c){const n=parseInt(c.slice(1),16);const l=((n>>16)*299+((n>>8)&255)*587+(n&255)*114)/1000;return l>140?'#000':'#fff'}
function paint(el,c){el.style.background=c;el.style.color=txt(c);el.textContent=c.toUpperCase()}
async function send(hex){await fetch('/set?hex='+encodeURIComponent(hex.replace('#','')))}
$('pick').oninput=e=>{$('hex').value=e.target.value.toUpperCase();send(e.target.value)};
$('set').onclick=()=>{const v=$('hex').value.trim();if(/^#?[0-9a-fA-F]{6}$/.test(v)){const h=v.startsWith('#')?v:'#'+v;$('pick').value=h;send(h)}else alert('Use 6 hex digits, e.g. #FF8800')};
$('hex').onkeydown=e=>{if(e.key==='Enter')$('set').click()};
$('auto').onclick=()=>fetch('/auto');
async function poll(){try{const s=await(await fetch('/state')).json();
paint($('sens'),s.sensor);paint($('led'),s.led);
$('mode').textContent=s.manual?'(selected)':'(cycling)';
$('conn').textContent=s.connected?'● online':'○ no board'}catch(e){$('conn').textContent='○ offline'}
setTimeout(poll,250)}
poll();
</script></body></html>"""

@app.route("/")
def index():
    return Response(PAGE, mimetype="text/html")

@app.route("/state")
def get_state():
    with lock:
        return jsonify(state)

@app.route("/set")
def set_color():
    h = request.args.get("hex", "").lstrip("#")
    if not re.fullmatch(r"[0-9a-fA-F]{6}", h):
        return "bad hex", 400
    send("C," + h.upper())
    return "ok"

@app.route("/auto")
def auto():
    send("A")
    return "ok"

if __name__ == "__main__":
    print(f"Serial: {PORT}   Page: http://localhost:{WEB_PORT}/")
    threading.Thread(target=reader, daemon=True).start()
    app.run(host="0.0.0.0", port=WEB_PORT, threaded=True)
