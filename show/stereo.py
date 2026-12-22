"""Two webcams on the wall above the tree, calibrated with a printed checkerboard, so that a point both see can be placed in 3D
(in mm, on the floor in front of the tree). Standard OpenCV stereo calibration. Runs on the Pi.

  python stereo.py                 the calibration page: open http://<the Pi>:8000 on the PC
  python stereo.py --square 29.6   the printed square size, measured (default 30 mm)
  python stereo.py --from-saved    calibrate again from the pictures already taken, no cameras needed

The board: calib/board.pdf (A4, 9 x 6 squares of 30 mm: 8 x 5 inner corners), printed at actual size,
glued flat on stiff card.
On the page: both cameras live. A camera's frame turns green when it sees the whole board. Hold the board still for a second where
both see it and a pair is taken by itself (the picture flashes). Then move it: different places, near and far (1 to 3 m), high
and low, tilted different ways, some near the edges of the pictures. 20 pairs. Then lay the board flat on the floor in front of
the tree where camera 0 sees it and press "Floor photo": that sets which way is up. Then "Calibrate": it writes stereo.npz.
Pictures are kept in calib/pairs, so the calibration can be done again without the cameras (--from-saved).

Library use (puppet.py): Cam (one webcam in its own thread), Stereo.load() and its points3d() (pixels in both -> mm on the floor:
x to the right seen from the tree, y away from the tree, z up).
"""
import argparse, json, threading, time
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from pathlib import Path
import numpy as np
import cv2

HERE = Path(__file__).resolve().parent
CALIB = HERE / 'calib'; PAIRS = CALIB / 'pairs'; FLOOR_IMG = CALIB / 'floor_0.png'; FILE = HERE / 'stereo.npz'
DEVS = ('*Vimicro*Lenovo_FHD*-video-index0', '*Sonix*Lenovo_FHD*-video-index0')   # the two Lenovo FHD webcams, found in /dev/v4l/by-id by the maker inside
                                             # them, so a camera keeps its number whichever USB port it is in
W, H = 1280, 720                             # both run at this size. Change it and calibrate again
BOARD, SQUARE = (8, 5), 30.0                 # inner corners (columns, rows), mm
ROTATE = ('ccw', 'cw')                       # each camera's picture, turned upright (they hang in portrait, camera 1 the other way up)
TURN = {'ccw': cv2.ROTATE_90_COUNTERCLOCKWISE, 'cw': cv2.ROTATE_90_CLOCKWISE}

def board_points(square):
    p = np.zeros((BOARD[0] * BOARD[1], 3), np.float32); p[:, :2] = np.mgrid[0:BOARD[0], 0:BOARD[1]].T.reshape(-1, 2) * square; return p

def find_board(gray):
    """the inner corners in pixels, or None. Only the SB finder: the classic one sometimes numbers them from the other end (Spellbound)"""
    ok, c = cv2.findChessboardCornersSB(gray, BOARD, flags=cv2.CALIB_CB_EXHAUSTIVE | cv2.CALIB_CB_ACCURACY)
    return c if ok else None

def find_flat(gray):
    """for the board lying on the floor, far and slanted, where the SB finder fails: SB first, then the classic finder, sharpened.
    Which end the corners are numbered from does not matter here: only the board's plane is used"""
    c = find_board(gray)
    if c is not None: return c
    ok, c = cv2.findChessboardCorners(gray, BOARD, flags=cv2.CALIB_CB_ADAPTIVE_THRESH | cv2.CALIB_CB_NORMALIZE_IMAGE)
    return cv2.cornerSubPix(gray, c, (5, 5), (-1, -1), (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 40, .01)) if ok else None

def quick_find(img):
    """a fast look on the whole picture (30-90 ms on the Pi): corners in half-size pixels, to match the page, or None.
    Not at half size: from the wall the squares are only ~18 px across, and at half size the board was missed (2026-12-22)"""
    ok, c = cv2.findChessboardCorners(cv2.cvtColor(img, cv2.COLOR_BGR2GRAY), BOARD, flags=cv2.CALIB_CB_ADAPTIVE_THRESH | cv2.CALIB_CB_NORMALIZE_IMAGE | cv2.CALIB_CB_FAST_CHECK)
    return c.reshape(-1, 2) / 2 if ok else None

class Looker:
    """looks for the board in one camera's newest picture, again and again, in its own thread"""
    def __init__(self, cam):
        self.cam, self.found, self.img = cam, None, None
        threading.Thread(target=self.run, daemon=True).start()
    def run(self):
        last = -1
        while True:
            img, n, _ = self.cam.get()
            if img is None or n == last: time.sleep(.01); continue
            last = n; self.found, self.img = quick_find(img), img

class Cam:
    """one webcam, read in its own thread: the newest picture, its number and the time it came.
    If it stops (a loose cable, the supply dipping), it is opened again by itself, wherever it is plugged in now"""
    TARGET = 120                                 # the brightness wanted (0-255) where you stand: the middle and lower part of the upright picture
    def __init__(self, dev, rotate='none'):
        self.dev, self.cap, self.img, self.n, self.t, self.lock, self.drops = dev, None, None, 0, 0.0, threading.Lock(), 0
        self.turn, self.exp, self.gain, self.metered = TURN.get(rotate), 150.0, 0.0, 0.0
        threading.Thread(target=self.run, daemon=True).start()
    def open(self):
        found = sorted(Path('/dev/v4l/by-id').glob(self.dev)) if '*' in self.dev else [Path(self.dev)]
        if not found: return False
        cap = cv2.VideoCapture(str(found[0].resolve()), cv2.CAP_V4L2)
        cap.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc(*'MJPG')); cap.set(3, W); cap.set(4, H); cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
        if not cap.isOpened(): cap.release(); return False
        import subprocess                         # 50 Hz mains here; no slower pictures in the dark; no backlight brightening; exposure set by meter() below
        self.path = str(found[0].resolve())
        for c in ('power_line_frequency=1', 'auto_exposure=1', f'exposure_time_absolute={int(self.exp)}', 'exposure_dynamic_framerate=0', 'backlight_compensation=0', f'gain={int(self.gain)}'):
            subprocess.run(['v4l2-ctl', '-d', self.path, '-c', c], capture_output=True)      # one at a time: a camera without one of them refuses the whole line
        self.cap = cap; return True
    def meter(self, img):
        """our own auto exposure, 3 times a second: the camera's own looks at the whole picture, and the ceiling light or the window fooled it"""
        now = time.perf_counter()
        if now - self.metered < .33: return
        self.metered = now; g = cv2.cvtColor(cv2.resize(img, (160, 90)), cv2.COLOR_BGR2GRAY)
        if self.turn is not None: g = cv2.rotate(g, self.turn)
        h, w = g.shape; m = float(g[int(.35 * h):int(.95 * h), int(.15 * w):int(.85 * w)].mean()) + 1
        k = (self.TARGET / m) ** .5                                                 # half the way there each time: no pumping
        if abs(k - 1) < .04: return
        e = self.exp * k
        if e > 300 and k > 1: self.gain = min(100.0, self.gain + 8); e = 300.0       # 30 ms at most (30 pictures a second, little blur); then gain
        elif k < 1 and self.gain > 0: self.gain = max(0.0, self.gain - 8); e = self.exp
        self.exp = float(np.clip(e, 3, 300))
        import subprocess
        for c in (f'exposure_time_absolute={int(self.exp)}', f'gain={int(self.gain)}'): subprocess.run(['v4l2-ctl', '-d', self.path, '-c', c], capture_output=True)
    def run(self):
        while True:
            if self.cap is None and not self.open(): time.sleep(.5); continue
            ok, img = self.cap.read()
            if ok and img.shape[1] == W:
                with self.lock: self.img, self.n, self.t = img, self.n + 1, time.perf_counter()
                self.meter(img)
            elif time.perf_counter() - self.t > 1.5 and self.t > 0 or not ok:
                self.cap.release(); self.cap = None; self.drops += 1; time.sleep(.3)      # stopped: open it again
                with self.lock: self.t = time.perf_counter()
    def alive(self): return time.perf_counter() - self.t < 1.0
    def get(self):
        with self.lock: return self.img, self.n, self.t

class Stereo:
    """the calibration: both cameras' lenses (K, D), where camera 1 is from camera 0 (R, T), and the floor (Rf, tf: camera 0 -> floor)"""
    def __init__(self, **d): self.__dict__.update(d)
    @classmethod
    def load(cls, f=FILE):
        if not Path(f).exists(): raise SystemExit(f'{f} is missing: calibrate first (python stereo.py)')
        d = dict(np.load(f)); s = cls(**d)
        s.P0 = s.K0 @ np.c_[np.eye(3), np.zeros(3)]; s.P1 = s.K1 @ np.c_[s.R, s.T.reshape(3)]; return s
    def points3d(self, p0, p1):
        """matching pixels in camera 0 and 1 (n x 2, raw pictures) -> n x 3 mm in the floor's frame"""
        u0 = cv2.undistortPoints(np.asarray(p0, np.float64).reshape(-1, 1, 2), self.K0, self.D0, P=self.K0).reshape(-1, 2)
        u1 = cv2.undistortPoints(np.asarray(p1, np.float64).reshape(-1, 1, 2), self.K1, self.D1, P=self.K1).reshape(-1, 2)
        X = cv2.triangulatePoints(self.P0, self.P1, u0.T, u1.T); X = (X[:3] / X[3]).T       # camera 0's frame, mm
        return X @ self.Rf.T + self.tf

def calibrate(square):
    obj = board_points(square); objs, a, b = [], [], []
    for f0 in sorted(PAIRS.glob('*_0.png')):
        c0 = find_board(cv2.imread(str(f0), cv2.IMREAD_GRAYSCALE)); c1 = find_board(cv2.imread(str(f0).replace('_0.png', '_1.png'), cv2.IMREAD_GRAYSCALE))
        if c0 is None or c1 is None: print(f'  {f0.name}: board not found in both, left out'); continue
        objs.append(obj); a.append(c0); b.append(c1)
    if len(objs) < 8: return f'only {len(objs)} usable pairs: take at least 15'
    e0, K0, D0, _, _ = cv2.calibrateCamera(objs, a, (W, H), None, None); e1, K1, D1, _, _ = cv2.calibrateCamera(objs, b, (W, H), None, None)
    e, K0, D0, K1, D1, R, T, _, _ = cv2.stereoCalibrate(objs, a, b, K0, D0, K1, D1, (W, H), flags=cv2.CALIB_FIX_INTRINSIC)
    out = [f'{len(objs)} pairs. Errors: camera 0 {e0:.2f} px, camera 1 {e1:.2f} px, both together {e:.2f} px (under 0.5 good, under 1 usable)',
           f'the cameras are {np.linalg.norm(T):.0f} mm apart, turned {np.degrees(np.arccos(np.clip((np.trace(R) - 1) / 2, -1, 1))):.0f} deg from each other']
    Rf, tf = np.eye(3), np.zeros(3)
    if FLOOR_IMG.exists() and (c := find_flat(cv2.imread(str(FLOOR_IMG), cv2.IMREAD_GRAYSCALE))) is not None:
        _, rv, tv = cv2.solvePnP(obj, c, K0, D0); Rb = cv2.Rodrigues(rv)[0]; tv = tv.reshape(3)
        z = Rb[:, 2] * (1 if Rb[:, 2] @ -tv > 0 else -1)                          # up: the board's normal, towards the cameras (all in camera 0's frame)
        y = np.array([0, 0, 1.0]); y = y - (y @ z) * z; y /= np.linalg.norm(y)    # away from the tree: camera 0's view direction, laid on the floor
        x = np.cross(y, z)                                                         # to the right, seen from the tree
        Rf = np.array([x, y, z]); foot = (z @ tv) * z; tf = -Rf @ foot             # origin: the floor under camera 0
        cam1 = (-R.T @ T).reshape(3); out.append(f'camera 0 is {-(z @ tv):.0f} mm above the floor, camera 1 {(Rf @ cam1 + tf)[2]:.0f} mm, {(Rf @ cam1 + tf)[0]:.0f} mm to the side')
    else: out.append('no floor photo yet: up is camera 0\'s, not the floor\'s. Lay the board on the floor and press "Floor photo"')
    np.savez(FILE, K0=K0, D0=D0, K1=K1, D1=D1, R=R, T=T, Rf=Rf, tf=tf, size=np.array([W, H]), err=np.array([e0, e1, e]))
    out.append(f'written: {FILE.name}'); return '\n'.join(out)

PAGE = r'''<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>Jingle Tree: calibrate the two cameras</title>
<style>body{margin:0;background:#111;color:#eee;font:16px system-ui,sans-serif}h1{font-size:20px;margin:12px}p,pre{margin:8px 12px}img{display:block;margin:8px 12px;max-width:calc(100% - 24px)}
button{font:inherit;padding:6px 12px;margin:0 6px 0 12px}#st{font-size:22px;color:#fc5;min-height:1.3em}pre{white-space:pre-wrap;color:#9f9}</style></head><body>
<h1>Calibrate the two cameras</h1>
<p>Hold the board still for a second where both cameras see it (both frames green): a pair is taken by itself. Then move or tilt it somewhere new: near and far, high and low, edges of the pictures. Aim for 20.
Then lay it flat on the floor in front of the tree and press Floor photo. Then Calibrate.</p>
<p id="st">...</p><div><button data-c="take">Take a pair now</button><button data-c="floor">Floor photo</button><button data-c="cal">Calibrate</button><button data-c="auto">Auto on/off</button></div>
<pre id="out"></pre><img src="/view.mjpg" alt="Both cameras, with the board's corners when seen">
<script>let made=null;document.querySelectorAll('[data-c]').forEach(b=>b.onclick=()=>fetch('/cmd/'+b.dataset.c,{method:'POST'}));
const im=document.querySelector('img');im.onerror=()=>setTimeout(()=>{im.src='/view.mjpg?'+Date.now()},1000);
async function tick(){try{const s=await(await fetch('/state')).json();if(made&&s.made!=made)location.reload();made=s.made;document.getElementById('st').textContent=s.status;document.getElementById('out').textContent=s.out}catch(e){document.getElementById('st').textContent='the Pi does not answer'}setTimeout(tick,300)}tick()</script></body></html>'''

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--square', type=float, default=SQUARE); ap.add_argument('--from-saved', action='store_true'); ap.add_argument('--web', type=int, default=8000)
    ap.add_argument('--rotate', nargs=2, default=ROTATE, choices=('ccw', 'cw', 'none'), help='how the page shows each camera (they hang in portrait, camera 1 the other way up)'); ap.add_argument('--still', type=float, default=1.0)
    o = ap.parse_args()
    if o.from_saved: print(calibrate(o.square)); return
    PAIRS.mkdir(parents=True, exist_ok=True)
    cams = [Cam(d, r) for d, r in zip(DEVS, o.rotate)]; turns = [TURN.get(r) for r in o.rotate]; lookers = [Looker(c) for c in cams]
    st = dict(status='starting', out='', made=str(Path(__file__).stat().st_mtime)); view = {'jpg': None, 'n': 0}; cond = threading.Condition(); cmds = []
    class Hd(BaseHTTPRequestHandler):
        def log_message(self, *a): pass
        def do_POST(self):
            cmds.append(self.path.rsplit('/', 1)[-1]); self.send_response(204); self.end_headers()
        def do_GET(self):
            if self.path == '/': self.send_response(200); self.send_header('Content-Type', 'text/html; charset=utf-8'); self.end_headers(); self.wfile.write(PAGE.encode())
            elif self.path == '/state': self.send_response(200); self.send_header('Content-Type', 'application/json'); self.end_headers(); self.wfile.write(json.dumps(st).encode())
            elif self.path == '/view.mjpg':
                self.send_response(200); self.send_header('Content-Type', 'multipart/x-mixed-replace; boundary=f'); self.end_headers(); n = -1
                try:
                    while True:
                        with cond: cond.wait_for(lambda: view['n'] != n, timeout=2); n, j = view['n'], view['jpg']
                        if j: self.wfile.write(b'--f\r\nContent-Type: image/jpeg\r\nContent-Length: ' + str(len(j)).encode() + b'\r\n\r\n' + j + b'\r\n')
                except (BrokenPipeError, ConnectionResetError): pass
            else: self.send_error(404)
    threading.Thread(target=lambda: ThreadingHTTPServer(('0.0.0.0', o.web), Hd).serve_forever(), daemon=True).start()
    print(f'Open http://<the Pi>:{o.web} on the PC', flush=True)
    n = len(list(PAIRS.glob('*_0.png'))); auto, prev, since, last, taken, flash = True, None, None, None, [[], []], 0.0
    while True:
        frames = [c.get()[0] for c in cams]
        if any(f is None for f in frames) or not all(c.alive() for c in cams):
            st['status'] = 'waiting for camera ' + ' and '.join(str(k) for k, c in enumerate(cams) if c.img is None or not c.alive()) + ' (opening it again)'; time.sleep(.1); continue
        time.sleep(.08); now = time.monotonic(); q = [lk.found for lk in lookers]; both = all(x is not None for x in q); status = ''
        frames = [lk.img if lk.img is not None else f for lk, f in zip(lookers, frames)]                 # the pictures the corners were found in
        if both and prev is not None and np.abs(q[0] - prev).mean() < 1.0: since = since or now
        else: since = None
        prev = q[0]
        def save(tag):
            nonlocal n, last, flash
            full = [find_board(cv2.cvtColor(f, cv2.COLOR_BGR2GRAY)) for f in frames]
            if any(c is None for c in full): return 'the board was not found sharply in both: hold it stiller'
            cv2.imwrite(str(PAIRS / f'{n:03d}_0.png'), frames[0]); cv2.imwrite(str(PAIRS / f'{n:03d}_1.png'), frames[1]); n += 1
            last = q[0]; [taken[k].append(q[k].mean(0)) for k in range(2)]; flash = now; return f'pair {n} taken'
        while cmds:
            c = cmds.pop(0)
            if c == 'take': st['out'] = save('now') if both else 'both cameras must see the whole board'
            elif c == 'auto': auto = not auto; st['out'] = f'auto {"on" if auto else "off"}'
            elif c == 'floor':
                full = find_flat(cv2.cvtColor(frames[0], cv2.COLOR_BGR2GRAY))
                if full is None: st['out'] = 'camera 0 does not see the whole board on the floor'
                else: cv2.imwrite(str(FLOOR_IMG), frames[0]); st['out'] = 'floor photo taken. Now press Calibrate'
            elif c == 'cal': st['out'] = 'calibrating ...'; st['out'] = calibrate(o.square)
        if both and last is not None and np.abs(q[0] - last).mean() < 25: status = 'move the board to a new place, or tilt it'; since = None
        elif both and since is not None:
            left = o.still - (now - since); status = f'hold still {max(left, 0):.1f} s'
            if auto and left <= 0: st['out'] = save('auto'); since = None
        elif not both: seen = [f'camera {k}' for k in range(2) if q[k] is not None]; status = f'board seen by {seen[0]} only' if seen else 'board not seen'
        st['status'] = f'{n} of 20 pairs   {status}' + (f'   (cameras dropped out {cams[0].drops} and {cams[1].drops} times)' if cams[0].drops + cams[1].drops else '')
        tiles = []
        for k, (f, c) in enumerate(zip(frames, q)):
            t = cv2.resize(f, (W // 2, H // 2))
            for p in taken[k]: cv2.circle(t, tuple(int(v) for v in p), 8, (255, 200, 0), 2)
            if c is not None: cv2.drawChessboardCorners(t, BOARD, c.reshape(-1, 1, 2).astype(np.float32), True)
            cv2.rectangle(t, (0, 0), (t.shape[1] - 1, t.shape[0] - 1), (0, 255, 0) if c is not None else (0, 0, 255), 6)
            tiles.append(cv2.rotate(t, turns[k]) if turns[k] is not None else t)
        for k, t in enumerate(tiles): cv2.putText(t, f'camera {k}', (14, 40), cv2.FONT_HERSHEY_SIMPLEX, 1.1, (0, 255, 255), 2)
        v = np.hstack(tiles)
        if now - flash < .3: v = cv2.addWeighted(v, .4, np.full_like(v, 255), .6, 0)
        with cond: view['jpg'] = cv2.imencode('.jpg', v, [cv2.IMWRITE_JPEG_QUALITY, 70])[1].tobytes(); view['n'] += 1; cond.notify_all()

if __name__ == '__main__': main()
