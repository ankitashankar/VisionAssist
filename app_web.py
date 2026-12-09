"""
VisionAssist - Web UI v2  (put this file next to main.py)

Uses your existing modules:
    member1.detect_objects(frame)       -> (detections, output_frame)
    announcement.announce_objects(dets) -> speaks via voice.speak()
    voice.speak(text)                   -> used for urgent danger warnings

Install:   pip install flask
Run:       python app_web.py     ->  http://127.0.0.1:5000

New in v2: zone overlay + animations, distance estimate, danger alerts
(red card, beep, spoken warning), activity log, "most detected" chart.
Distance needs ONE optional line in member1.py (see README note in chat).
"""

import queue
import threading
import time
import webbrowser
from collections import Counter, deque

import cv2
from flask import Flask, Response, jsonify, request

import announcement
from announcement import announce_objects
from member1 import detect_objects
from voice import speak

HOST, PORT = "127.0.0.1", 5000

# ---- tweak these -------------------------------------------------------------
DANGER = {"car", "truck", "bus", "motorcycle", "bicycle", "train", "knife", "scissors"}
DANGER_COOLDOWN = 6.0          # seconds between spoken warnings for the same object
REAL_HEIGHT_M = {              # rough real-world heights (metres) for distance estimate
    "person": 1.7, "chair": 0.9, "bottle": 0.25, "cell phone": 0.15, "laptop": 0.25,
    "cup": 0.1, "tv": 0.5, "car": 1.5, "bus": 3.0, "truck": 3.0, "bicycle": 1.1,
    "motorcycle": 1.2, "dog": 0.5, "cat": 0.25, "book": 0.22, "keyboard": 0.04,
    "mouse": 0.04, "backpack": 0.5, "knife": 0.2, "scissors": 0.18, "couch": 0.85,
}
# ------------------------------------------------------------------------------


def estimate_distance(d):
    """Return (metres or None, label). Approximate - based on box height."""
    box, fh = d.get("box"), d.get("frame_h")
    if not box or not fh:
        return None, None
    bh = max(box[3] - box[1], 1)
    real = REAL_HEIGHT_M.get(d["name"])
    if real:
        m = real * (0.87 * fh) / bh          # ~0.87*H = focal length of a typical webcam
        if m <= 15:
            label = "very close" if m < 1 else "close" if m < 3 else "nearby" if m < 6 else "far"
            return round(m, 1), label
    frac = bh / fh                            # unknown size: use how big it looks
    label = "very close" if frac > .6 else "close" if frac > .35 else "nearby" if frac > .15 else "far"
    return None, label


class VisionEngine:
    def __init__(self, camera_index=0):
        self.camera_index = camera_index
        self.running = False
        self.voice_on = True
        self.error = None

        self._lock = threading.Lock()
        self._jpeg, self._seq, self._dets = None, 0, []
        self._thread = None

        self._log = deque(maxlen=60)
        self._log_total = 0
        self._stats = Counter()
        self._visible = {}
        self._danger_spoken = {}

        self._voice_q = queue.Queue(maxsize=3)
        threading.Thread(target=self._voice_worker, daemon=True).start()

    # ---- speech (one worker so the video never blocks) -----------------------
    def _voice_worker(self):
        while True:
            kind, payload = self._voice_q.get()
            try:
                if kind == "danger":
                    speak(payload)
                else:
                    announce_objects(payload)
            except Exception as e:
                print("Voice error:", e)

    def _say(self, kind, payload):
        try:
            self._voice_q.put_nowait((kind, payload))
        except queue.Full:
            pass

    # ---- control -------------------------------------------------------------
    def start(self):
        if self._thread and self._thread.is_alive():
            if self.running:
                return
            self._thread.join(timeout=1.5)
            if self._thread.is_alive():
                return
        self.error = None
        self.running = True
        self._thread = threading.Thread(target=self._loop, daemon=True)
        self._thread.start()

    def stop(self):
        self.running = False

    def clear_history(self):
        with self._lock:
            self._log.clear()
            self._stats.clear()
            self._visible.clear()
            self._log_total = 0

    # ---- main loop -----------------------------------------------------------
    def _enrich(self, detections):
        out = []
        for d in detections:
            m, label = estimate_distance(d)
            e = {"name": d["name"], "position": d["position"],
                 "confidence": d["confidence"], "distance_m": m,
                 "distance_label": label, "danger": d["name"] in DANGER}
            out.append(e)
        return out

    def _track(self, dets, now):
        """Log 'appeared' events, update stats, speak danger warnings."""
        for d in dets:
            key = (d["name"], d["position"])
            last = self._visible.get(key)
            if last is None or now - last > 1.5:
                dist = ""
                if d["distance_m"] is not None:
                    dist = f"about {d['distance_m']} m"
                elif d["distance_label"]:
                    dist = d["distance_label"]
                text = f"{d['name']} appeared on the {d['position'].lower()}"
                with self._lock:
                    self._log.appendleft({"t": time.strftime("%H:%M:%S"), "text": text,
                                          "dist": dist, "danger": d["danger"]})
                    self._log_total += 1
                    self._stats[d["name"]] += 1
            self._visible[key] = now

            if d["danger"] and self.voice_on and \
                    now - self._danger_spoken.get(key, 0) > DANGER_COOLDOWN:
                self._danger_spoken[key] = now
                where = d["distance_label"] or "ahead"
                self._say("danger",
                          f"Warning! {d['name']}, {where}, on the {d['position'].lower()}")

    def _loop(self):
        cap = cv2.VideoCapture(self.camera_index)
        if not cap.isOpened():
            self.error = "Cannot open webcam"
            self.running = False
            return
        try:
            while self.running:
                ok, frame = cap.read()
                if not ok:
                    self.error = "Camera frame not received"
                    break

                detections, output_frame = detect_objects(frame)
                dets = self._enrich(detections)
                self._track(dets, time.time())

                if self.voice_on and detections and self._voice_q.qsize() < 2:
                    self._say("announce", detections)

                ok, buf = cv2.imencode(".jpg", output_frame,
                                       [cv2.IMWRITE_JPEG_QUALITY, 80])
                if ok:
                    with self._lock:
                        self._jpeg, self._dets = buf.tobytes(), dets
                        self._seq += 1
        finally:
            cap.release()
            self.running = False
            with self._lock:
                self._jpeg, self._dets = None, []

    def latest(self):
        with self._lock:
            return self._jpeg, self._seq, list(self._dets)

    def history(self):
        with self._lock:
            return (list(self._log)[:25], self._log_total,
                    [[n, c] for n, c in self._stats.most_common(6)])


engine = VisionEngine()
app = Flask(__name__)


@app.route("/video_feed")
def video_feed():
    def generate():
        last = -1
        while engine.running:
            jpeg, seq, _ = engine.latest()
            if jpeg is not None and seq != last:
                last = seq
                yield b"--frame\r\nContent-Type: image/jpeg\r\n\r\n" + jpeg + b"\r\n"
            else:
                time.sleep(0.01)
    return Response(generate(), mimetype="multipart/x-mixed-replace; boundary=frame")


@app.route("/api/state")
def api_state():
    _, _, dets = engine.latest()
    log, total, stats = engine.history()
    return jsonify(running=engine.running, error=engine.error, voice_on=engine.voice_on,
                   detections=dets, log=log, log_total=total, stats=stats)


@app.route("/api/<action>", methods=["POST"])
def api_action(action):
    if action == "start":
        engine.start()
    elif action == "stop":
        engine.stop()
    elif action == "voice":
        engine.voice_on = bool((request.get_json(silent=True) or {}).get("on", True))
    elif action == "reset":
        announcement.last_announced.clear()
    elif action == "clear":
        engine.clear_history()
    else:
        return jsonify(ok=False), 404
    return jsonify(ok=True)


PAGE = r"""<!DOCTYPE html>
<html lang="en"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>VisionAssist</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Poppins:wght@400;500;600;700&display=swap" rel="stylesheet">
<style>
:root{--bg:#F9DCCB;--cream:#FFF3E3;--gold:#B88E2F;--gold-dark:#9A7625;--white:#fff;--text:#2B2B2B;--muted:#6B6B6B;--red:#D63031}
*{box-sizing:border-box;margin:0;padding:0}
html{scroll-behavior:smooth}
body{font-family:'Poppins','Segoe UI',system-ui,sans-serif;color:var(--text);background:var(--white)}
[hidden]{display:none!important}
header{position:sticky;top:0;z-index:10;background:var(--white);display:flex;align-items:center;justify-content:space-between;padding:0 48px;height:72px;box-shadow:0 1px 0 rgba(0,0,0,.06)}
.logo{font-weight:700;font-size:24px}.logo span{color:var(--gold)}
nav{display:flex;gap:48px}nav a{color:var(--text);text-decoration:none;font-weight:500;font-size:15px}
nav a:hover{color:var(--gold)}
.hero{background:var(--bg);min-height:calc(100vh - 72px);display:grid;grid-template-columns:1fr 1fr;align-items:center;gap:32px;padding:48px 8vw}
.hero h1{font-size:clamp(56px,8vw,104px);line-height:1;font-weight:700;color:var(--gold);letter-spacing:1px}
.hero h2{font-size:clamp(20px,2.4vw,32px);font-weight:500;color:var(--gold);margin:12px 0 22px;letter-spacing:3px}
.hero p{font-size:16px;line-height:1.8;max-width:460px}
.hero-card{background:var(--cream);padding:44px;max-width:480px;justify-self:end;border-radius:6px;box-shadow:0 20px 50px rgba(120,80,30,.15)}
.hero-card small{font-weight:600;font-size:13px;letter-spacing:1px}
.hero-card h3{font-size:clamp(28px,3vw,40px);line-height:1.2;color:var(--gold);margin:6px 0 14px}
.hero-card p{color:var(--muted);font-size:14px;margin-bottom:28px}
.btn{display:inline-block;border:2px solid var(--gold);background:var(--gold);color:var(--white);font:600 14px 'Poppins',sans-serif;padding:13px 30px;cursor:pointer;letter-spacing:.5px;transition:background .15s}
.btn:hover{background:var(--gold-dark);border-color:var(--gold-dark)}
.btn.ghost{background:transparent;color:var(--gold)}.btn.ghost:hover{background:var(--cream)}
section.detect{padding:72px 8vw 90px}
.title{text-align:center;margin-bottom:40px}.title h2{font-size:32px}.title p{color:var(--muted);margin-top:6px}
.grid{display:grid;grid-template-columns:1.6fr 1fr;gap:28px;align-items:start}
.grid2{display:grid;grid-template-columns:1.6fr 1fr;gap:28px;margin-top:28px}
.card{background:var(--cream);border-radius:10px;padding:24px}.card+.card{margin-top:22px}.grid2 .card+.card{margin-top:0}
.card h3{font-size:18px;margin-bottom:14px;display:flex;justify-content:space-between;align-items:center}
.card h3 button{font:500 12px 'Poppins';background:none;border:0;color:var(--gold);cursor:pointer;text-decoration:underline}
.stage{position:relative;background:#1d1d1d;border-radius:8px;overflow:hidden;aspect-ratio:4/3;display:flex;align-items:center;justify-content:center}
.stage img{width:100%;height:100%;object-fit:contain;display:block}
.ph{position:absolute;color:#ddd;font-size:16px;text-align:center;padding:20px}
.zones{position:absolute;inset:0;display:grid;grid-template-columns:repeat(3,1fr);pointer-events:none}
.zone{border-left:1px dashed rgba(255,255,255,.45);display:flex;align-items:flex-end;justify-content:center;transition:background .3s}
.zone:first-child{border-left:0}
.zone span{margin-bottom:10px;font:600 12px 'Poppins';background:rgba(255,255,255,.88);padding:3px 14px;border-radius:99px;color:var(--gold);letter-spacing:1px}
.zone.active{background:linear-gradient(to top,rgba(184,142,47,.55),rgba(184,142,47,0) 75%)}
.zone.danger{background:linear-gradient(to top,rgba(214,48,49,.65),rgba(214,48,49,0) 80%);animation:pulse .7s infinite alternate}
.zone.danger span{background:var(--red);color:#fff}
.scan{position:absolute;left:0;right:0;height:3px;pointer-events:none;background:linear-gradient(90deg,transparent,var(--gold),transparent);box-shadow:0 0 16px var(--gold);animation:scan 3.2s linear infinite}
@keyframes scan{from{top:0}to{top:100%}}
@keyframes pulse{from{opacity:.6}to{opacity:1}}
@keyframes slide{from{opacity:0;transform:translateX(24px)}to{opacity:1;transform:none}}
.alert{background:var(--red);color:#fff;font-weight:600;padding:12px 18px;border-radius:8px;margin-bottom:14px;animation:pulse .7s infinite alternate}
.row{display:flex;gap:14px;flex-wrap:wrap;margin-top:18px;align-items:center}
.pill{margin-left:auto;font-size:13px;font-weight:600;padding:6px 14px;border-radius:99px;background:var(--white);color:var(--muted)}
.pill.live{background:var(--gold);color:#fff}
#cards{display:flex;flex-direction:column;gap:12px;min-height:90px}
.obj{background:var(--white);border-radius:10px;padding:14px 18px;display:flex;align-items:center;justify-content:space-between;gap:12px;border-left:5px solid var(--gold)}
.obj.new{animation:slide .35s ease-out}
.obj.danger{border-left-color:var(--red);background:#FFECEC}
.obj b{font-size:17px;text-transform:capitalize;display:block}
.obj .c{font-size:13px;color:var(--muted)}
.badge{background:var(--gold);color:#fff;font-size:12px;font-weight:600;padding:6px 14px;border-radius:6px;letter-spacing:.5px}
.obj.danger .badge{background:var(--red)}
.empty{color:var(--muted);padding:6px 2px;font-size:14px}
.toggle{display:flex;align-items:center;gap:12px;font-size:15px;margin-bottom:14px;cursor:pointer}
.toggle input{width:20px;height:20px;accent-color:var(--gold)}
#log{max-height:280px;overflow:auto;display:flex;flex-direction:column;gap:8px}
.ev{background:var(--white);border-radius:8px;padding:10px 14px;font-size:14px;display:flex;gap:12px;align-items:baseline}
.ev time{color:var(--muted);font-size:12px;white-space:nowrap}.ev em{color:var(--muted);font-style:normal;margin-left:auto;font-size:12px;white-space:nowrap}
.ev.danger{background:#FFECEC;color:var(--red);font-weight:600}
.bar{margin-bottom:12px;font-size:14px}.bar div{height:10px;background:var(--gold);border-radius:6px;margin-top:4px;transition:width .4s}
.bar span{display:flex;justify-content:space-between;text-transform:capitalize}
footer{background:var(--bg);text-align:center;padding:28px;font-size:14px}
:focus-visible{outline:3px solid var(--text);outline-offset:2px}
@media(max-width:900px){header{padding:0 20px}nav{gap:22px}.hero{grid-template-columns:1fr;padding:40px 24px}.hero-card{justify-self:stretch}.grid,.grid2{grid-template-columns:1fr}section.detect{padding:48px 20px}}
</style></head>
<body>
<header><div class="logo"><span>◢◣</span> VisionAssist</div>
<nav aria-label="Main"><a href="#home">Home</a><a href="#detect">Detect</a></nav></header>
<main>
<section class="hero" id="home">
  <div><h1>VISION<br>ASSIST</h1><h2>Real-Time Object Recognition</h2>
  <p>Point the camera and VisionAssist tells you what is around you, how far it is and where: left, centre or right, by voice.</p></div>
  <div class="hero-card"><small>New Feature</small><h3>See the world<br>through sound</h3>
  <p>Live object detection with distance, danger alerts and voice announcements built for visually impaired users.</p>
  <button class="btn" id="heroStart">START DETECTION</button></div>
</section>

<section class="detect" id="detect">
  <div class="title"><h2>Live Detection</h2><p>Start the camera and watch objects light up the zone they are in.</p></div>
  <div class="grid">
    <div class="card">
      <h3>Live Camera</h3>
      <div class="alert" id="alert" role="alert" hidden></div>
      <div class="stage">
        <img id="video" alt="Live camera feed with detected objects" hidden>
        <div class="ph" id="ph">Camera is off</div>
        <div class="zones" id="zones" hidden>
          <div class="zone" data-z="LEFT"><span>LEFT</span></div>
          <div class="zone" data-z="CENTRE"><span>CENTRE</span></div>
          <div class="zone" data-z="RIGHT"><span>RIGHT</span></div>
        </div>
        <div class="scan" id="scan" hidden></div>
      </div>
      <div class="row">
        <button class="btn" id="startBtn">START</button>
        <button class="btn ghost" id="stopBtn">STOP</button>
        <span class="pill" id="pill">Off</span>
      </div>
    </div>
    <div>
      <div class="card"><h3>Detected Objects</h3>
        <div id="cards" aria-live="polite"><p class="empty">Nothing detected yet</p></div></div>
      <div class="card"><h3>Settings</h3>
        <label class="toggle"><input type="checkbox" id="voice" checked> Voice announcements</label>
        <label class="toggle"><input type="checkbox" id="sound" checked> Danger beep (left / right)</label>
        <button class="btn" id="resetBtn">ANNOUNCE OBJECTS AGAIN</button></div>
    </div>
  </div>
  <div class="grid2">
    <div class="card"><h3>Activity Log <button id="clearBtn">Clear</button></h3>
      <div id="log"><p class="empty">Events will appear here</p></div></div>
    <div class="card"><h3>Most Detected</h3><div id="stats"><p class="empty">No data yet</p></div></div>
  </div>
</section>
</main>
<footer>VisionAssist · Real-time object recognition and audio assistance</footer>

<script>
const $ = id => document.getElementById(id);
let streaming = false, prevCards = new Set(), prevJson = '', prevLog = '', prevDanger = new Set(), audioCtx = null;

async function post(p, b){ try{ return await (await fetch(p,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(b||{})})).json(); }catch(e){ return null; } }
const txt = (tag, cls, t) => { const e = document.createElement(tag); if(cls) e.className = cls; e.textContent = t; return e; };

function beep(pos){
  if(!$('sound').checked) return;
  try{
    audioCtx = audioCtx || new (window.AudioContext || window.webkitAudioContext)();
    const t = audioCtx.currentTime, o = audioCtx.createOscillator(), g = audioCtx.createGain();
    o.type = 'square'; o.frequency.value = 880;
    g.gain.setValueAtTime(.15, t); g.gain.exponentialRampToValueAtTime(.001, t + .35);
    o.connect(g);
    if(audioCtx.createStereoPanner){ const p = audioCtx.createStereoPanner(); p.pan.value = pos==='LEFT'?-.9:pos==='RIGHT'?.9:0; g.connect(p); p.connect(audioCtx.destination); }
    else g.connect(audioCtx.destination);
    o.start(t); o.stop(t + .35);
  }catch(e){}
}

function showStream(on, text){
  const img = $('video');
  if(on && !streaming){ img.src = '/video_feed?t=' + Date.now(); img.hidden = false; $('ph').hidden = true; streaming = true; }
  else if(!on){ if(streaming){ img.removeAttribute('src'); img.hidden = true; streaming = false; } $('ph').hidden = false; $('ph').textContent = text || 'Camera is off'; }
  $('zones').hidden = !on; $('scan').hidden = !on;
}

function distText(d){ return d.distance_m != null ? `about ${d.distance_m} m · ${d.distance_label}` : (d.distance_label || ''); }

function renderObjects(dets){
  const uniq = new Map();
  for(const d of dets){ const k = d.name+'|'+d.position.toUpperCase(); if(!uniq.has(k) || d.confidence > uniq.get(k).confidence) uniq.set(k, d); }
  const items = [...uniq.entries()].sort((a,b)=>b[1].confidence-a[1].confidence).slice(0,8);

  // zones + alert + beep
  const active = new Set(), dang = new Set(), dangerNow = new Set(), warn = [];
  for(const [k,d] of items){ const p = d.position.toUpperCase(); active.add(p); if(d.danger){ dang.add(p); dangerNow.add(k); warn.push(`${d.name} ${d.distance_label||''} on the ${p.toLowerCase()}`); } }
  document.querySelectorAll('.zone').forEach(z => { z.classList.toggle('active', active.has(z.dataset.z)); z.classList.toggle('danger', dang.has(z.dataset.z)); });
  $('alert').hidden = !warn.length; $('alert').textContent = warn.length ? '⚠ Warning: ' + warn.join(' · ') : '';
  for(const k of dangerNow) if(!prevDanger.has(k)) beep(k.split('|')[1]);
  prevDanger = dangerNow;

  const json = JSON.stringify(items.map(([k,d]) => [k, d.distance_m, d.distance_label, Math.round(d.confidence*100)]));
  if(json === prevJson) return; prevJson = json;

  const box = $('cards'); box.textContent = '';
  if(!items.length){ box.appendChild(txt('p','empty','Nothing detected yet')); prevCards = new Set(); return; }
  const now = new Set();
  for(const [k,d] of items){
    now.add(k);
    const row = txt('div', 'obj' + (d.danger ? ' danger' : '') + (prevCards.has(k) ? '' : ' new'), '');
    const left = document.createElement('div');
    left.append(txt('b','',(d.danger ? '⚠ ' : '') + d.name), txt('span','c', [distText(d), Math.round(d.confidence*100)+'%'].filter(Boolean).join(' · ')));
    row.append(left, txt('span','badge', d.position.toUpperCase())); box.appendChild(row);
  }
  prevCards = now;
}

function renderLog(log, total){
  const sig = total + '|' + (log[0] ? log[0].t : ''); if(sig === prevLog) return; prevLog = sig;
  const box = $('log'); box.textContent = '';
  if(!log.length){ box.appendChild(txt('p','empty','Events will appear here')); return; }
  for(const e of log){ const r = txt('div','ev' + (e.danger?' danger':''),''); r.append(txt('time','',e.t), txt('span','',e.text), txt('em','',e.dist)); box.appendChild(r); }
}

function renderStats(stats){
  const box = $('stats'); box.textContent = '';
  if(!stats.length){ box.appendChild(txt('p','empty','No data yet')); return; }
  const max = stats[0][1];
  for(const [n,c] of stats){ const w = document.createElement('div'); w.className = 'bar';
    const s = document.createElement('span'); s.append(txt('b','',n), txt('span','',c)); const b = document.createElement('div'); b.style.width = (c/max*100)+'%'; w.append(s,b); box.appendChild(w); }
}

async function poll(){
  try{
    const s = await (await fetch('/api/state')).json();
    showStream(s.running, s.error || 'Camera is off');
    $('pill').textContent = s.running ? 'Live' : 'Off'; $('pill').classList.toggle('live', s.running);
    $('voice').checked = s.voice_on;
    renderObjects(s.running ? (s.detections || []) : []); renderLog(s.log || [], s.log_total || 0); renderStats(s.stats || []);
  }catch(e){}
  setTimeout(poll, 400);
}

const start = () => post('/api/start');
$('startBtn').onclick = start; $('stopBtn').onclick = () => post('/api/stop');
$('resetBtn').onclick = () => post('/api/reset'); $('clearBtn').onclick = () => post('/api/clear');
$('voice').onchange = e => post('/api/voice', {on: e.target.checked});
$('heroStart').onclick = async () => { await start(); $('detect').scrollIntoView({behavior:'smooth'}); };
poll();
</script></body></html>
"""


@app.route("/")
def index():
    return Response(PAGE, mimetype="text/html")


if __name__ == "__main__":
    url = f"http://{HOST}:{PORT}"
    print(f"\nVisionAssist web UI running at: {url}\n(Press Ctrl+C to stop)\n")
    threading.Timer(1.2, lambda: webbrowser.open(url)).start()
    app.run(host=HOST, port=PORT, debug=False, threaded=True)
