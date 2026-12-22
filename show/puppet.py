"""Puppet: you dance in front of the tree and it copies you, like a mirror, in 3D. Your legs, hips, upper body and head move the tree,
in every direction; your hands play its lights. Runs on the Pi, with two webcams on the wall above the tree (calibrated with stereo.py).

  python puppet.py --view      watches you and MOVES NOTHING, lights nothing. Open  http://<the Pi>:8000  on the PC: both cameras
                               with your body as the Pi sees it, and the tree copying you (sketches from the front and from the side)
  python puppet.py --leds      the same, and the tree's real LEDs follow your hands. The motors stay off
  python puppet.py --move      the same, and the tree moves too (it stands up first, and sits down at the end or on Ctrl+C)

Needs opencv and ai-edge-litert (on the Pi: ~/venv-research/bin/python), stereo.npz from stereo.py, and the MoveNet Lightning int8
model (--model; Apache 2.0, from Google's TensorFlow Hub / Kaggle, not in this repository).

How it sees: MoveNet finds 17 body points in each camera's picture. The points both cameras are sure of are placed in 3D with the
calibration, in mm on the floor: x to the right seen from the tree (your left as you face it), y away from the tree, z up.
You -> the tree (a mirror: what you do to your left, it does to your left; towards the tree, it comes towards you)
  legs     squat: the tree goes down (joint 1); rise or jump: it goes up
  hips     move them left, right, towards the tree or back: the bottom of the tree leans that way (joint 1)
  body     lean your upper body any way, a bow too: the middle leans that way (joint 2)
  head     turn: the star turns that way (joint 3)
  hands    each hand plays its whole half of the tree (your left hand the left half), at full light: its height fills the half with
           light up to there, with a white crest; how far out it is sets the colour (near the body red, far out white); waving
           makes the half sparkle. A clap: a white ring shoots up the tree. Both hands high: a white flash, then gold falls
           from the star. Nobody there: a quiet gold glow
Your standing place is learnt when you first stand still, and slowly again all the time, so walking about does not lean the tree.
"""
import argparse, json, math, os, signal, threading, time
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from pathlib import Path
import numpy as np
import cv2
import stereo

HERE = Path(__file__).resolve().parent
NAMES = ['nose', 'l_eye', 'r_eye', 'l_ear', 'r_ear', 'l_sho', 'r_sho', 'l_elb', 'r_elb', 'l_wri', 'r_wri', 'l_hip', 'r_hip', 'l_knee', 'r_knee', 'l_ank', 'r_ank']
KP = {n: i for i, n in enumerate(NAMES)}
BONES = [('l_sho', 'r_sho'), ('l_sho', 'l_elb'), ('l_elb', 'l_wri'), ('r_sho', 'r_elb'), ('r_elb', 'r_wri'), ('l_sho', 'l_hip'), ('r_sho', 'r_hip'),
         ('l_hip', 'r_hip'), ('l_hip', 'l_knee'), ('l_knee', 'l_ank'), ('r_hip', 'r_knee'), ('r_knee', 'r_ank'), ('nose', 'l_eye'), ('nose', 'r_eye'), ('l_eye', 'l_ear'), ('r_eye', 'r_ear')]
SEEN = .3                                    # a body point counts when MoveNet is this sure of it, in both cameras

# how big your moves must be for the tree's full move
BOW = 12.0                                              # deg your upper body bows towards the tree for a full bow
SQUAT, RISE, SWAY, SWAY_Y, LEAN = 250.0, 80.0, 150.0, 220.0, 20.0     # mm your hips go down / up; mm sideways, mm towards the tree (depth is less sure); deg your upper body leans
H_MAX, T_MAX = 35.0, 90.0                    # mm the tree goes up and down; deg the star turns
MOST = dict(h=(800, 170), s1=(120, 45), f1=(120, 45), s2=(120, 45), f2=(120, 45), t=(1500, 220))   # the hardest the tree may move, per s2 and per s. The dances use h 520, s 60, t 850: this is quicker (2026-12-22, asked for)

# ---------- the eyes ----------
def upright(k, turn, w, h):
    """points found in the upright picture -> the same points in the camera's own (raw) picture, w x h"""
    x, y = k[:, 0].copy(), k[:, 1].copy()
    if turn == 'ccw': return np.c_[w - 1 - y, x, k[:, 2]]                  # ROTATE_90_COUNTERCLOCKWISE: raw (x, y) -> (y, w-1-x)
    if turn == 'cw': return np.c_[y, h - 1 - x, k[:, 2]]                   # ROTATE_90_CLOCKWISE: raw (x, y) -> (h-1-y, x)
    return k

class Eye:
    """one camera and its own MoveNet, in its own thread: the newest 17 points, in the raw picture's pixels, and the upright picture"""
    def __init__(self, dev, turn, model):
        from ai_edge_litert.interpreter import Interpreter
        self.cam, self.turn = stereo.Cam(dev, turn), turn
        self.it = Interpreter(model_path=str(model), num_threads=2); self.it.allocate_tensors()
        self.i, self.o = self.it.get_input_details()[0], self.it.get_output_details()[0]; self.size = self.i['shape'][1]
        self.k, self.img, self.n, self.t, self.fps, self.box, self.prev = None, None, 0, 0.0, 0.0, None, None
        threading.Thread(target=self.run, daemon=True).start()
    def at(self, t):
        """the points at time t: the last two results joined by a straight line (the two cameras do not take their pictures together)"""
        k, tk = self.k, self.t
        if self.prev is None or self.prev[0] is None or tk - self.prev[1] < 1e-3: return k
        (kp, tp) = self.prev; a = float(np.clip((t - tp) / (tk - tp), 0, 1.0))
        return np.c_[kp[:, :2] + a * (k[:, :2] - kp[:, :2]), np.minimum(kp[:, 2], k[:, 2])]
    def run(self):
        last, t_last = -1, time.perf_counter()
        while True:
            img, n, t = self.cam.get()
            if img is None or n == last: time.sleep(.003); continue
            last = n; up = cv2.rotate(img, stereo.TURN[self.turn]) if self.turn in stereo.TURN else img
            h, w = up.shape[:2]
            if self.box is None: s = max(h, w); x0, y0 = (w - s) / 2, (h - s) / 2                 # nobody yet: the whole picture, square
            else: x0, y0, s = self.box                                                          # a square round where you were: you look big and sharp to MoveNet
            M = np.float32([[self.size / s, 0, -x0 * self.size / s], [0, self.size / s, -y0 * self.size / s]])
            crop = cv2.warpAffine(up, M, (self.size, self.size), flags=cv2.INTER_AREA, borderValue=(0, 0, 0))
            self.it.set_tensor(self.i['index'], cv2.cvtColor(crop, cv2.COLOR_BGR2RGB)[None].astype(self.i['dtype'])); self.it.invoke()
            k = self.it.get_tensor(self.o['index'])[0, 0]; k = np.c_[x0 + k[:, 1] * s, y0 + k[:, 0] * s, k[:, 2]]
            sure = k[:, 2] > SEEN
            if sure.sum() >= 5:                                                                 # next time: a square 1.5 x the body found, centred on it
                lo, hi = k[sure, :2].min(0), k[sure, :2].max(0); c = (lo + hi) / 2; s2 = min(max(h, w), max(220.0, 1.5 * float((hi - lo).max())))
                self.box = (c[0] - s2 / 2, c[1] - s2 / 2, s2)
            else: self.box = None
            now = time.perf_counter(); self.fps += (1 / max(now - t_last, 1e-3) - self.fps) * .1; t_last = now
            self.up_k, self.img = k, up
            self.prev = (self.k, self.t) if self.k is not None else None
            self.k, self.t, self.n = upright(k, self.turn, img.shape[1], img.shape[0]), t, self.n + 1

# ---------- you -> the tree ----------
class Mirror:
    """3D body points -> what the tree should do: h (mm), s1 f1 (joint 1's lean), s2 f2 (joint 2's lean), 1 = full, + = to YOUR RIGHT and
    TOWARDS YOU (you: standing in front, facing the tree), t (deg, + = the star to YOUR RIGHT); and the hands for the lights"""
    def __init__(self):
        self.base = None; self.lost = 0.0; self.P = None
        self.want = {c: 0.0 for c in MOST}; self.hands = [0.0, 0.0]; self.apart = 0.0; self.person = False
        self.hand_spots = [(None, 0.0, 0.0), (None, 0.0, 0.0)]; self.clap_n = 0; self.prev_hand = [None, None]
    def euro(self, P, ok, dt, fmin=1.2, beta=.006):
        """the one-euro filter (Casiez 2012), per point: still -> smoothed hard (fmin Hz), moving fast -> hardly at all"""
        if getattr(self, 'fx', None) is None: self.fx, self.fd = P.copy(), np.zeros_like(P); return P
        al = lambda f: 1 / (1 + 1 / (2 * math.pi * f * dt))
        d = (P - self.fx) / dt; self.fd = self.fd + al(1.0) * (d - self.fd); f = fmin + beta * np.linalg.norm(self.fd, axis=1, keepdims=True)
        a = 1 / (1 + 1 / (2 * math.pi * f * dt)); self.fx = np.where(ok[:, None], self.fx + a * (P - self.fx), self.fx); return self.fx.copy()
    def see(self, P, ok, dt):
        """P: 17 x 3 mm (floor: x = your left, y = away from the tree, z = up), ok: 17 bools (both cameras sure)"""
        P = self.euro(P, ok, dt); self.P = P if self.P is None else np.where(ok[:, None], P, self.P)      # smoothed; points not seen stay where they were
        has = lambda *n: all(ok[KP[x]] for x in n); p = lambda n: self.P[KP[n]]
        if not has('l_sho', 'r_sho', 'l_hip', 'r_hip'):
            self.lost += dt
            if self.lost > 1.0: self.person, self.base = False, None; self.want = {c: 0.0 for c in MOST}; self.hands = [0.0, 0.0]; self.hand_spots = [(None, 0.0, 0.0)] * 2
            return
        self.lost = 0.0; self.person = True
        sho, hip = (p('l_sho') + p('r_sho')) / 2, (p('l_hip') + p('r_hip')) / 2
        if self.base is None: self.base = hip.copy()
        b = self.base; a = min(1.0, dt / 6)                                     # your standing place follows you slowly (6 s), so walking does not count
        b[:2] += a * (hip[:2] - b[:2]); b[2] += (a if hip[2] > b[2] - 40 else a / 3) * (hip[2] - b[2])      # a squat is forgotten more slowly
        d = hip - b; w = self.want
        w['h'] = float(np.clip(d[2] / (RISE if d[2] > 0 else SQUAT), -1, 1)) * H_MAX
        w['s1'], w['f1'] = float(np.clip(-d[0] / SWAY, -1, 1)), float(np.clip(-d[1] / SWAY_Y, -1, 1))       # your left = +x = YOUR left (-); towards the tree = -y = towards you (+)
        v = sho - hip; side, fwd = math.degrees(math.atan2(v[0], v[2])), math.degrees(math.atan2(-v[1], v[2]))
        w['s2'], w['f2'] = float(np.clip(-side / LEAN, -1, 1)), float(np.clip(fwd / BOW, -1, 1))
        L = np.array([w['s2'], w['f2']]); n = float(np.linalg.norm(L)); g = float(np.clip((n - .2) / .3, 0, 1))   # 0 standing straight, 1 a clear bow: no sudden switch
        if g > 0:                                                               # a bow, any way you face: your hips go back by themselves, so that
            hp = np.array([w['s1'], w['f1']]); u = L / n; back = float(hp @ u)  # part of the hips is dropped, and joint 1 bows with you
            hp = hp - g * min(back, 0.0) * u + g * .9 * L; w['s1'], w['f1'] = float(np.clip(hp[0], -1, 1)), float(np.clip(hp[1], -1, 1))
        if has('nose', 'l_ear', 'r_ear') or has('nose', 'l_eye', 'r_eye'):
            e = ('l_ear', 'r_ear') if has('l_ear', 'r_ear') else ('l_eye', 'r_eye'); f = p('nose') - (p(e[0]) + p(e[1])) / 2
            yaw = math.degrees(math.atan2(f[0], -f[1]))                         # 0 looking at the tree, + turned to your left
            w['t'] = float(np.clip(-yaw, -T_MAX, T_MAX))
        n2 = lambda v: float(np.hypot(v[0], v[1]))
        for i, n in enumerate(('l_wri', 'r_wri')):
            if not has(n): self.hand_spots[i] = (None, 0.0, 0.0); self.prev_hand[i] = None; continue
            q = p(n); self.hands[i] = float(np.clip((q[2] - hip[2] + 350) / 1150, 0, 1))                  # 35 cm below the hips (0) to above the head (1)
            x = float(np.clip(-(q[0] - sho[0]) / 700, -1.2, 1.2))                                       # how far out, to your left (-) or right (+)
            sp = 0.0 if self.prev_hand[i] is None else float(np.linalg.norm(q - self.prev_hand[i])) / 500 / max(dt, 1e-3)   # half-metres a second
            self.prev_hand[i] = q.copy(); self.hand_spots[i] = (x, self.hands[i], .5 * sp + .5 * self.hand_spots[i][2])
        if has('l_wri', 'r_wri'):
            gap = float(np.linalg.norm(p('l_wri') - p('r_wri')))
            self.apart = 0.0 if gap > 400 else self.apart + dt
            if gap < 130 and 0 < self.apart < .5: self.apart = 9.0; self.clap_n += 1                     # hands came together fast: a clap

class Follow:
    """the tree's own pose: goes after what Mirror wants, never harder than MOST, so a jumpy reading never jolts the tree"""
    def __init__(self): self.x = {c: 0.0 for c in MOST}; self.v = {c: 0.0 for c in MOST}
    def step(self, want, dt, w=11.0):
        for c, (amax, vmax) in MOST.items():
            a = w * w * (want[c] - self.x[c]) - 2 * w * self.v[c]                                    # a spring that stops without overshooting, 0.15 s
            self.v[c] = float(np.clip(self.v[c] + np.clip(a, -amax, amax) * dt, -vmax, vmax)); self.x[c] += self.v[c] * dt
        return dict(self.x)

# ---------- the lights ----------
import leds
K, ANG, Y, H = leds._layout(); N = leds.NUM; STAR = list(leds.STAR); X = np.cos(ANG)
FRONT = np.clip(.35 - 1.3 * np.sin(ANG), 0, 1)           # 1 on the side that faces you (270 deg), 0 at the back
GOLD, WHITE, RED, AMBER = (np.array(c, float) for c in ((255, 112, 18), (85, 85, 85), (255, 10, 40), (255, 60, 0))); MAX_SUM = 196 * 255
PALETTE = np.array([(255, 0, 0), (255, 0, 60), (255, 40, 0), (255, 110, 0), (255, 170, 60), (170, 170, 170)], float)   # red, rose, orange, gold, warm white, white
def hue(u):
    """u 0-1 along the palette"""
    x = min(.999, max(0.0, u)) * (len(PALETTE) - 1); i = int(x); f = x - i; return PALETTE[i] * (1 - f) + PALETTE[i + 1] * f

# Two pairs of colours per choice: (name, left hand: rest, fill), right hand: rest, fill). All with the show's gold 255,112,18 somewhere.
COLOURS = [('Gold and red',      (90, 0, 6), (255, 112, 18), (90, 32, 0), (255, 8, 30)),
           ('Gold and purple',   (40, 0, 80), (255, 112, 18), (90, 36, 4), (170, 0, 255)),
           ('Gold and ice blue', (0, 10, 80), (255, 112, 18), (90, 36, 4), (90, 150, 255)),
           ('Warm white and red', (90, 0, 6), (255, 150, 70), (80, 50, 25), (255, 0, 20))]
COL = np.round(ANG / (2 * np.pi / np.where(K == 2, 6, 8))).astype(int) % 2      # every other strip of each layer: 0 = your left hand's, 1 = your right hand's

class Lights:
    """each hand owns every other strip (left hand: one set, right hand: the strips between).
    Raise a hand: its strips change from their resting colour to their fill colour from the bottom up to your hand's height,
    with a white line at the top. Lower it: the fill goes back down. Both hands right up: the star flashes white.
    Nobody there: the tree glows gold."""
    def __init__(self):
        self.rng = np.random.default_rng(0); self.level = np.zeros(2); self.glow = np.zeros((N, 3)); self.choice = 0
    def frame(self, m, dt):
        _, r0, f0, r1, f1 = COLOURS[self.choice]; rest, fill = np.array([r0, r1], float), np.array([f0, f1], float)
        if not m.person:
            self.level[:] = 0; c = np.tile(GOLD * .5, (N, 1)); c[self.rng.random(N) < .015] = WHITE * 2; c[STAR] = GOLD
        else:
            for i, (x, h, v) in enumerate(m.hand_spots):
                aim = 0.0 if x is None else h * 1.08 - .04                                # hand right down: empty; right up: full to the top
                self.level[i] += (aim - self.level[i]) * min(1.0, dt / (.08 if x is not None else .6))
            top = self.level[COL]                                                           # each lamp: its hand's fill line
            f = np.clip((top - Y) / .05 + .5, 0, 1)[:, None]                                # 1 below the line, 0 above, soft over 5 % of the tree
            c = rest[COL] * (1 - f) + fill[COL] * f
            crest = np.exp(-((Y - top) / .035) ** 2) * ((top > .02) & (top < 1.02))       # the white line where the fill ends
            c = c + WHITE * 2.4 * crest[:, None]
            lv = np.clip(self.level, 0, 1)
            star = (fill * lv[:, None]).sum(0) / max(lv.sum(), 1e-3) if lv.sum() > .05 else GOLD * .6
            c[STAR] = WHITE * 3 if lv.min() > .95 else star
        c = np.clip(c, 0, 255); s = c.sum(); c = c * (MAX_SUM / s) if s > MAX_SUM else c
        self.glow += (c - self.glow) * .6; return self.glow.copy()

# ---------- the page ----------
PAGE = r'''<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>Jingle Tree: puppet</title>
<style>body{margin:0;background:#111;color:#eee;font:16px system-ui,sans-serif}main{display:flex;gap:12px;padding:12px;flex-wrap:nowrap;align-items:flex-start}
#cam{height:min(480px,62vh);aspect-ratio:9/8;min-width:0;display:block}canvas{background:#1b1b1b;border-radius:6px;height:min(480px,62vh);width:auto;display:block}figure{margin:0}figcaption{font-size:14px;color:#aaa;text-align:center}
h1{font-size:20px;margin:12px 12px 0}#pick{margin:6px 12px}#pick button{font:16px system-ui;margin-right:8px;padding:6px 12px;border-radius:6px;border:2px solid #555;background:#222;color:#eee;cursor:pointer}#pick button.on{border-color:#ffb040}p{margin:6px 12px}#info{font-variant-numeric:tabular-nums;min-height:1.4em}</style></head><body>
<h1>Puppet in 3D: you move, the tree copies you (__MODE__)</h1><p id="info">waiting for the Pi...</p><div id="pick"></div>
<main><img id="cam" src="/cam.mjpg" alt="Both webcams above the tree, with your body drawn on them">
<figure><canvas id="front" width="300" height="480"></canvas><figcaption>the tree from the front</figcaption></figure>
<figure><canvas id="side" width="300" height="480"></canvas><figcaption>from your right (you on the left)</figcaption></figure></main>
<script>
let made=null;const im=document.getElementById('cam');im.onerror=()=>setTimeout(()=>{im.src='/cam.mjpg?'+Date.now()},1000);
function tree(id,s,front){const c=document.getElementById(id).getContext('2d'),p=s.pose,D=Math.PI/180;c.setTransform(1,0,0,1,0,0);c.globalAlpha=1;c.clearRect(0,0,300,480);c.save();c.translate(150,450);
 const L=[[0,120,105,24],[120,110,82,17],[230,100,55,11]],a1=(front?p.s1:-p.f1)*9*D,a2=(front?p.s2:-p.f2)*7*D;   // front: + = your right; side (you on the left): towards you = to the left
 c.fillStyle='#333';c.fillRect(-100,0,200,12);c.translate(0,-p.h*1.2);c.rotate(a1);
 for(let li=0;li<3;li++){const[y0,hh,w0,w1]=L[li];if(li==1){c.translate(0,-y0);c.rotate(a2);c.translate(0,y0)}
  c.fillStyle='#22301f';c.beginPath();c.moveTo(-w0,-y0);c.lineTo(w0,-y0);c.lineTo(w1,-y0-hh);c.lineTo(-w1,-y0-hh);c.closePath();c.fill();
  for(const e of s.lamp_pos)if(e[0]==li){const[_,a,y,i]=e,an=a+(li==2?p.t*D:0),x=front?Math.cos(an):-Math.sin(an),z=front?Math.sin(an):Math.cos(an),w=w0+(w1-w0)*y;if(z>.25)continue;
   c.fillStyle=`rgb(${s.leds.slice(3*i,3*i+3)})`;c.globalAlpha=z<-.3?1:.45;c.beginPath();c.arc(x*w,-y0-y*hh,z<-.3?3.5:2.5,0,7);c.fill();c.globalAlpha=1}}
 const t=p.t*D,look=front?Math.sin(t):-Math.cos(t),face=front?Math.cos(t):Math.sin(t);c.translate(0,-350);c.fillStyle=`rgb(${s.leds.slice(576,579)})`;c.beginPath();
 for(let k=0;k<10;k++){const r=k%2?9:21,a=-Math.PI/2+k*Math.PI/5;c.lineTo(Math.cos(a)*r*Math.max(.15,Math.abs(face)),Math.sin(a)*r)}c.closePath();c.fill();
 if(face>0){c.fillStyle='#000';c.beginPath();c.arc(look*11,-2,2.5,0,7);c.fill()}c.restore()}
function pick(s){const d=document.getElementById('pick');if(d.dataset.n==s.choice)return;d.dataset.n=s.choice;d.innerHTML='Colours: ';
 s.colours.forEach((n,i)=>{const b=document.createElement('button');b.textContent=n;if(i==s.choice)b.className='on';b.onclick=()=>fetch('/colours?'+i,{method:'POST'});d.appendChild(b)})}
async function tick(){try{const s=await(await fetch('/state')).json();if(made&&s.made!=made)location.reload();made=s.made;pick(s);
 for(const f of [true,false])try{tree(f?'front':'side',s,f)}catch(e){console.log(e)}const p=s.pose,q=x=>(100*x).toFixed(0).padStart(4);
 document.getElementById('info').textContent=(s.where?`you: nose ${s.where.head} mm high, hips ${s.where.hips} mm, ${s.where.out} mm out from the tree, shoulders ${s.where.shoulders} mm wide | `:'')+(s.person?`tree: up ${p.h.toFixed(0)} mm | hips side ${q(p.s1)} % towards ${q(p.f1)} % | body side ${q(p.s2)} % towards ${q(p.f2)} % | star ${p.t.toFixed(0)} deg | hands ${s.hands.map(x=>(100*x).toFixed(0)+' %').join(' ')}`:`nobody seen (body points both cameras see: ${s.seen.reduce((a,b)=>a+b,0)} of 17)`)+` | cameras ${s.fps.map(x=>x.toFixed(0)).join(' and ')} pictures/s`}
 catch(e){document.getElementById('info').textContent='the Pi does not answer'}setTimeout(tick,60)}tick();
</script></body></html>'''

class State:
    def __init__(self, mode): self.lock = threading.Lock(); self.json = b'{}'; self.jpg = None; self.n = 0; self.cond = threading.Condition(); self.mode = mode; self.lights = None

def serve(st, port):
    page = PAGE.replace('__MODE__', st.mode).encode()
    class H(BaseHTTPRequestHandler):
        def log_message(self, *a): pass
        def do_GET(self):
            if self.path == '/':
                self.send_response(200); self.send_header('Content-Type', 'text/html; charset=utf-8'); self.end_headers(); self.wfile.write(page)
            elif self.path == '/state':
                with st.lock: b = st.json
                self.send_response(200); self.send_header('Content-Type', 'application/json'); self.send_header('Cache-Control', 'no-store'); self.end_headers(); self.wfile.write(b)
            elif self.path.startswith('/cam.mjpg'):
                self.send_response(200); self.send_header('Content-Type', 'multipart/x-mixed-replace; boundary=f'); self.end_headers(); n = -1
                try:
                    while True:
                        with st.cond:
                            st.cond.wait_for(lambda: st.n != n, timeout=2); n, j = st.n, st.jpg
                        if j: self.wfile.write(b'--f\r\nContent-Type: image/jpeg\r\nContent-Length: ' + str(len(j)).encode() + b'\r\n\r\n' + j + b'\r\n')
                except (BrokenPipeError, ConnectionResetError): pass
            else: self.send_error(404)
        def do_POST(self):
            if self.path.startswith('/colours?') and st.lights is not None:
                try: st.lights.choice = int(self.path.split('?')[1]) % len(COLOURS)
                except ValueError: pass
                self.send_response(204); self.end_headers()
            else: self.send_error(404)
    ThreadingHTTPServer(('0.0.0.0', port), H).serve_forever()

def picture(eyes):
    """both upright pictures side by side, half size, with the body points each camera found"""
    tiles = []
    for k, e in enumerate(eyes):
        if e.img is None: tiles.append(np.zeros((640, 360, 3), np.uint8)); continue
        t = cv2.resize(e.img, (e.img.shape[1] // 2, e.img.shape[0] // 2)); q = e.up_k[:, :2] / 2; sure = e.up_k[:, 2] > SEEN
        for a, b in BONES:
            if sure[KP[a]] and sure[KP[b]]: cv2.line(t, tuple(int(v) for v in q[KP[a]]), tuple(int(v) for v in q[KP[b]]), (255, 200, 80), 3)
        for i in np.nonzero(sure)[0]: cv2.circle(t, tuple(int(v) for v in q[i]), 4, (80, 200, 255), -1)
        cv2.putText(t, f'camera {k}', (10, 30), cv2.FONT_HERSHEY_SIMPLEX, .8, (0, 255, 255), 2); tiles.append(t)
    return np.hstack(tiles)

def say(*a):
    try: print(*a, flush=True)
    except (BrokenPipeError, OSError): pass

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument('--view', action='store_true', help='only watch and show the page: nothing on the tree moves or lights')
    g.add_argument('--leds', action='store_true', help='the real LEDs follow you; the motors stay off')
    g.add_argument('--move', action='store_true', help='the real tree moves and lights')
    ap.add_argument('--port', default='/dev/ttyACM0'); ap.add_argument('--force', type=float, default=100)
    ap.add_argument('--model', default=str(Path.home() / 'research' / 'movenet_lightning_int8.tflite')); ap.add_argument('--web', type=int, default=8000)
    ap.add_argument('--minutes', type=float, default=30)
    o = ap.parse_args(); mode = 'move' if o.move else 'leds' if o.leds else 'view'
    cal = stereo.Stereo.load()
    if mode != 'view':
        import sys                                                  # the servo and serial libraries live in the tree's own venv
        sys.path.append(str(Path.home() / 'venv' / 'lib' / f'python{sys.version_info[0]}.{sys.version_info[1]}' / 'site-packages'))
        from joint1 import holder
        if holder(): raise SystemExit('A scene is holding the tree up. Lower it first: python jingle_dance.py --down')
    stop = []
    for sg in (signal.SIGTERM, signal.SIGINT, signal.SIGHUP): signal.signal(sg, lambda *_: stop.append(1))
    eyes = [Eye(d, r, o.model) for d, r in zip(stereo.DEVS, stereo.ROTATE)]; mirror, follow, lights = Mirror(), Follow(), Lights()
    st = State({'view': 'nothing on the real tree moves or lights', 'leds': 'the real LEDs follow you, the motors stay off', 'move': 'THE REAL TREE MOVES AND LIGHTS'}[mode]); st.lights = lights
    made = str(os.path.getmtime(__file__))
    def watch():
        """pairs the newest points of both cameras, places them in 3D, and tells Mirror"""
        last, t_last, shown = (-1, -1), time.perf_counter(), 0.0
        while not stop:
            if eyes[0].k is None or eyes[1].k is None or eyes[0].n == last[0]: time.sleep(.003); continue
            last = (eyes[0].n, eyes[1].n); now = time.perf_counter(); dt = min(.2, max(.01, now - t_last)); t_last = now
            k0 = eyes[0].k; k1 = eyes[1].at(eyes[0].t); ok = (k0[:, 2] > SEEN) & (k1[:, 2] > SEEN)    # camera 1's points at the moment of camera 0's picture
            P = cal.points3d(k0[:, :2], k1[:, :2]); mirror.see(P, ok, dt); st.P, st.ok = P, ok
            if now - shown > .07:
                shown = now; jpg = cv2.imencode('.jpg', picture(eyes), [cv2.IMWRITE_JPEG_QUALITY, 70])[1].tobytes()
                with st.cond: st.jpg, st.n = jpg, st.n + 1; st.cond.notify_all()
    threading.Thread(target=watch, daemon=True).start(); threading.Thread(target=serve, args=(st, o.web), daemon=True).start()
    pos = [[int(K[i]), float(ANG[i]), float(Y[i]), i] for i in range(N) if K[i] < 3]
    port = t = None; HZ = 50; dt = 1 / HZ
    try:
        if mode == 'move':
            from tree import Tree, V, j1pose, j2pose, J3_MAX
            t = Tree(o.port, o.force); port = t.s.port; t.start(); t.go(np.r_[j1pose(0), 0, 0, 0], V(20, 8, 40))
        elif mode == 'leds':
            import serial; port = serial.Serial(o.port, 1000000, timeout=0)
        say(f'Watching: {st.mode}. Open http://<the Pi>:{o.web} on the PC. Ctrl+C to stop.')
        t0, i = time.time(), 0
        while not stop and time.time() - t0 < 60 * o.minutes:
            tick = time.perf_counter(); pose = follow.step(mirror.want, dt); c = lights.frame(mirror, dt)
            if port is not None: leds.show(port, c.round().astype(int).tolist())
            if t is not None:
                L1 = max(1.0, math.hypot(pose['s1'], pose['f1']))           # a full lean at most, whichever way
                q = np.r_[j1pose(pose['h'], 9.0 * pose['s1'] / L1, 9.0 * pose['f1'] / L1), j2pose(7.0 * pose['s2'], 7.0 * pose['f2']), max(-J3_MAX, min(J3_MAX, pose['t']))]
                t.step(q, V(400, 400, 400))                         # waits for the next 1/50 s itself
            else:
                w = tick + dt - time.perf_counter()
                if w > 0: time.sleep(w)
            i += 1
            if i % 3 == 0:
                Pm = mirror.P; where = None
                if mirror.person and Pm is not None: hip = (Pm[KP['l_hip']] + Pm[KP['r_hip']]) / 2; where = dict(head=round(float(Pm[KP['nose']][2])), hips=round(float(hip[2])), out=round(float(hip[1])), side=round(float(hip[0])), shoulders=round(float(np.linalg.norm(Pm[KP['l_sho']] - Pm[KP['r_sho']]))))
                s = dict(made=made, person=mirror.person, where=where, seen=[int(x) for x in getattr(st, 'ok', np.zeros(17, bool))], pose={x: round(v, 3) for x, v in pose.items()}, hands=[round(x, 2) for x in mirror.hands],
                         leds=c.round().astype(int).ravel().tolist(), lamp_pos=pos, fps=[e.fps for e in eyes], colours=[x[0] for x in COLOURS], choice=lights.choice)
                with st.lock: st.json = json.dumps(s).encode()
    except Exception as e: say('STOPPED:', repr(e))
    finally:
        stop.append(1)
        if t is not None:
            try: t.park()
            except Exception as e: say('STOPPED while parking:', repr(e))
            t.s.off()
        if port is not None: leds.off(port)
        say('Done.' + (' Sat down, motors off.' if t is not None else ''))

if __name__ == '__main__': main()
