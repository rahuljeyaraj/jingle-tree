"""The tree listens: play any song near it and its lights play along. THE TREE DOES NOT MOVE: only the LEDs. Runs on the Pi.

  python listen.py               listens through the webcam's microphone: a quiet gold glow that rises with the sound,
                                 and while it hears music, lights on the beat. Ctrl+C or --minutes: lights off
  python listen.py --ear         only listens: prints the beat it hears (beats a minute, how sure), no lights
  python listen.py --minutes 10  stops by itself after this long (default 10)
  python listen.py --wav x.wav   on any computer: hears a wav file instead of the microphone, lights on paper

How it hears: the sound is cut into 10 ms steps. A step where some pitches get suddenly louder is an onset (a drum, a plucked
note, a sung syllable). The onsets of the last 8 s are laid over themselves, shifted by every beat length from 0.33 to 1 s:
the shift where they line up best is the beat, and how well they line up says how sure it is. Then the beats are found on the
time line, and the tree's own beat clock is pulled towards them gently, so a missed beat never makes it jump.
The lights: nothing at random. Four pictures, each for 16 beats, then the next (blended over a beat), all counted 1 2 3 4 on the beat:
  pulse     the whole tree breathes on every beat, beat 1 white
  count     1 the bottom layer, 2 the middle, 3 the top, 4 the whole tree
  rings     every beat a ring climbs the tree, beat 1's ring white
  stripes   red and white stripes step one strip round the tree on every beat
A new colour every bar of 4 beats (red, gold, rose, gold). The star flashes white on every beat. Only the overall brightness follows
how loud the music is, slowly. (A first version followed small sound details: pitch bars, sparkles, bass hits. It looked random.)
"""
import argparse, math, re, signal, subprocess, sys, threading, time, wave
from pathlib import Path
import numpy as np
import leds

SR, HOP, WIN = 16000, 160, 512           # the microphone is read at 16 kHz, one onset value every 10 ms
FPS = SR / HOP
HIST, PHASE_SPAN = 8.0, 4.0              # s of onsets the tempo is found from; s the beats are placed from
BPM_LO, BPM_HI = 60, 180
BEAT_LO, BEAT_HI = 68, 136               # a beat faster than this is followed at half speed, slower at double
CONF_ON, CONF_OFF = .30, .15             # how sure it must be to start the music lights, and below which it counts as no music
ON_SECS, OFF_SECS = 2.0, 2.0             # sure for this long: the music lights start; no music for this long: back to the quiet glow
LOUDER = 8.0                             # dB above the room's quiet that counts as music
MIC_LATE = .03                           # s from the sound reaching the microphone to the program having it

# ---------- the ear ----------
class Ear:
    """turns sound into onsets, and onsets into a beat: period (s), the time of one beat (perf_counter s), how sure (0-1)"""
    def __init__(self):
        n = int(HIST * FPS); self.env, self.times, self.dbs = np.zeros(n), np.zeros(n), np.full(n, -90.0)
        self.buf = np.zeros(WIN); self.prev = None; self.win = np.hanning(WIN); self.rest = np.zeros(0)
        self.level, self.floor, self.quiet_t = -90.0, None, 0.0
        self.beat, self.active = None, False; self.lock = threading.Lock(); self.frames = 0
    def feed(self, x, t_end):
        """x: samples (-1 to 1), the last of them heard at t_end. Samples short of a whole step wait for the next call"""
        x = np.r_[self.rest, x]; whole = len(x) // HOP * HOP; self.rest = x[whole:]; t_end -= (len(x) - whole) / SR; x = x[:whole]
        for i in range(0, len(x), HOP):
            self.buf = np.r_[self.buf[HOP:], x[i:i + HOP]]
            m = np.log1p(100 * np.abs(np.fft.rfft(self.buf * self.win))[2:160])     # 60 Hz to 5 kHz
            flux = 0.0 if self.prev is None else float(np.maximum(m - self.prev, 0).mean()); self.prev = m
            t = t_end - (len(x) - i - HOP) / SR - WIN / 2 / SR - MIC_LATE
            db = 10 * math.log10(float((x[i:i + HOP] ** 2).mean()) + 1e-12)
            self.level += .05 * (db - self.level)                                    # about 0.2 s
            with self.lock: self.env = np.r_[self.env[1:], flux]; self.times = np.r_[self.times[1:], t]; self.dbs = np.r_[self.dbs[1:], db]
            self.frames += 1
            if self.frames == int(1.5 * FPS): self.floor = self.level                # the first 1.5 s: the room's quiet
            elif self.floor is not None:
                self.floor = min(self.level, self.floor + .02 / FPS)                 # falls at once, rises 1 dB a minute (a long song must not become "quiet")
    def loud(self):
        """music now: the last second not 12 dB quieter than the loudest second of the last 8, and louder than the room's quiet (or, if the music was
        already playing when it started listening, a very sure beat)"""
        return self.active and self.floor is not None and (self.level > self.floor + LOUDER or self.beat is not None and self.beat[2] > .5)
    def analyse(self):
        with self.lock: e, tt, db = self.env.copy(), self.times.copy(), self.dbs.copy()
        if self.frames < 3 * FPS: return None
        k = int(.25 * FPS); avg = np.convolve(e, np.ones(k) / k, 'same'); x = np.maximum(e - avg, 0)
        g = np.exp(-.5 * (np.arange(-4, 5) / 1.5) ** 2); x = np.convolve(x, g / g.sum(), 'same')
        n0 = len(x) - min(self.frames, len(x)); y = x[n0:] - x[n0:].mean(); n = len(y)
        sec = np.convolve(db, np.ones(int(FPS)) / FPS, 'valid'); self.active = sec[-1] > sec[n0:].max() - 12     # the last second is not much quieter than the music before
        F = np.fft.rfft(y, 2 * n); ac = np.fft.irfft(F * np.conj(F))[:n]
        if ac[0] <= 1e-12: return None
        ac = ac / ac[0] * n / (n - np.arange(n))
        lags = np.arange(int(60 * FPS / BPM_HI), int(60 * FPS / BPM_LO) + 1)
        score = np.maximum(ac[lags] + .5 * ac[np.minimum(2 * lags, n - 1)], 0)
        prior = np.exp(-.5 * (np.log2(60 * FPS / lags / 120) / 1.0) ** 2)
        i = int(np.argmax(score * prior)); L = lags[i]; conf = float(ac[L])
        a, b, c = ac[L - 1], ac[L], ac[L + 1]; d = .5 * (a - c) / (a - 2 * b + c) if a - 2 * b + c < 0 else 0.0
        P = L + max(-.5, min(.5, d))                                                 # frames
        span = int(PHASE_SPAN * FPS); best, phi = -1, 0
        for p in range(int(P)):
            idx = len(x) - 1 - p - np.round(np.arange(int(span / P)) * P).astype(int)
            s = float((x[idx] * .9 ** np.arange(len(idx))).sum())
            if s > best: best, phi = s, p
        self.beat = (P / FPS, float(tt[len(x) - 1 - phi]), conf)
        return self.beat

def webcam_card():
    """the ALSA card of the USB webcam's microphone"""
    for line in Path('/proc/asound/cards').read_text().splitlines():
        m = re.match(r'\s*(\d+)\s+\[(\S+)\s*\]:\s+(.*)', line)
        if m and re.search(r'webcam|camera|cam|usb', m.group(2) + m.group(3), re.I) and 'seeed' not in line.lower(): return m.group(2)
    sys.exit('No webcam microphone found (arecord -l): is the camera plugged in?')

def listen_live(ear, stop):
    """a thread: reads the microphone, feeds the ear, finds the beat 4 times a second"""
    card = webcam_card()
    p = subprocess.Popen(['arecord', '-q', '-D', f'plughw:CARD={card},DEV=0', '-f', 'S16_LE', '-r', str(SR), '-c', '1', '-t', 'raw',
                          '--buffer-time=40000', '--period-time=10000'], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    last = 0.0
    try:
        while not stop:
            d = p.stdout.read(2 * HOP)
            if not d: stop.append('the microphone stopped'); break
            ear.feed(np.frombuffer(d, np.int16) / 32768.0, time.perf_counter())
            if time.perf_counter() - last > .25: last = time.perf_counter(); ear.analyse()
    finally: p.kill()
    return card

def read_wav(path):
    with wave.open(str(path)) as w:
        R, C = w.getframerate(), w.getnchannels(); x = np.frombuffer(w.readframes(w.getnframes()), np.int16).reshape(-1, C).mean(1) / 32768.0
    return np.interp(np.arange(0, len(x) / R, 1 / SR), np.arange(len(x)) / R, x)

# ---------- the beat clock ----------
def beat_period(P):
    while 60 / P > BEAT_HI: P *= 2
    while 60 / P < BEAT_LO: P /= 2
    return P

class Clock:
    """the tree's own beat count B: runs at its own steady speed, pulled gently towards the beats the ear hears"""
    def __init__(self): self.B, self.P, self.other = 0.0, .5, 0.0
    def sync(self, beat, now):
        self.P = beat_period(beat[0]); self.B = ((now - beat[1]) / self.P) % 1
    def tick(self, dt, beat, now):
        if beat:
            P = beat_period(beat[0]); r = P / self.P
            if abs(r - 1) < .06: self.P += .02 * (P - self.P); self.other = 0.0
            else:
                self.other += dt
                if self.other > 3: self.P, self.other = P, 0.0                   # a new song, or it heard the beat wrong before
            e = ((now - beat[1]) / self.P - self.B + .5) % 1 - .5                   # beats the clock is off by
            pull = max(-.1, min(.1, 1.0 * e))                                      # at most 10 % faster or slower: no jerk
        else: pull = 0.0
        self.B += dt * (1 / self.P + pull / self.P)


# ---------- the lights: every lamp by itself ----------
K, ANG, Y, H = leds._layout(); N = leds.NUM; STAR = list(leds.STAR)
X = np.cos(ANG)                                          # -1 your left ... +1 your right, seen from the front
GOLD, WHITE, RED, BLUE, ROSE = (np.array(c, float) for c in ((255, 112, 18), (85, 85, 85), (255, 0, 0), (0, 40, 255), (255, 0, 70)))
PALETTE = np.array([RED, GOLD, BLUE, WHITE * 2, ROSE]); MAX_SUM = 196 * 255; HZ = 50
def mix(c, d, w):
    w = np.asarray(w, float); w = w[:, None] if w.ndim else w
    return c * (1 - w) + np.asarray(d) * w
def mj(x): x = max(0.0, min(1.0, x)); return x * x * x * (10 - 15 * x + 6 * x * x)

def quiet_lights(T, hear, rng):
    """no music: a warm gold glow, twinkles, and the light rises with the sound it hears"""
    c = np.tile(GOLD * .35, (N, 1))
    c = mix(c, GOLD, np.clip((hear - H) / .1 + 1, 0, 1) * (hear > .02))
    c[rng.random(N) < .02] = WHITE * 1.5
    c[STAR] = GOLD; return c

class Lights:
    """the music lights: nothing at random, nothing from small sound details. Everything lands on the beat, in a pattern that can be
    counted 1 2 3 4; a new picture every 16 beats. Only the overall brightness follows how loud the music is, slowly"""
    NAMES = ('pulse', 'count', 'rings', 'stripes')
    COLOURS = (RED, GOLD, ROSE, GOLD)                    # one colour for each bar of 4 beats, in turn
    def __init__(self): self.loud = .8
    def update(self, dt, ear):
        want = .75 + .25 * min(1.0, max(0.0, (ear.level - (ear.floor if ear.floor is not None else ear.level)) / 15))
        self.loud += (want - self.loud) * min(1.0, dt / 1.5)
    def picture(self, name, n, age, P):
        """n: beats since the music lights began, age: beats since this beat"""
        bar, one = n // 4, n % 4; col = self.COLOURS[bar % len(self.COLOURS)]
        flash = math.exp(-age * P / .18)                                                         # the hit of a beat dies away in about 0.2 s
        if name == 'pulse':                                                                      # the whole tree breathes on every beat, beat 1 the strongest
            c = np.tile(col * (.3 + .7 * flash), (N, 1));
            if one == 0: c = mix(c, WHITE * 3, .6 * flash)
        elif name == 'count':                                                                    # 1: the bottom layer, 2: the middle, 3: the top, 4: all of it and the star
            c = np.tile(GOLD * .18, (N, 1))
            if one < 3: c[K == one] = mix(col, WHITE * 3, .5 * flash) * (.55 + .45 * flash)
            else: c = mix(np.tile(col, (N, 1)), WHITE * 3, .7 * flash)
        elif name == 'rings':                                                                    # each beat a ring climbs the tree in one beat; beat 1's ring is white
            pos = min(age, 1.0) * 1.15; ring = WHITE * 3 if one == 0 else col
            c = mix(np.tile(GOLD * .15, (N, 1)), ring, np.exp(-((H - pos) / .09) ** 2) * (1 - .3 * max(0.0, age - 1)))
        else:                                                                                    # red and white stripes step one strip on every beat, the other way every bar
            turn = (n + mj(age / .35)) * (2 * math.pi / 8) * (1 if bar % 2 else -1)
            stripe = np.clip(3 * np.sin(4 * (ANG - turn)), -1, 1) * .5 + .5
            c = mix(RED, WHITE * 3, stripe) * (.55 + .45 * flash)
        c = np.asarray(c, float).copy(); c[STAR] = WHITE * 3 if age < .25 else GOLD
        return c
    def frame(self, B, start, P):
        x = B - start; n = int(math.floor(x)); age = x - n; p = n // 16
        c = self.picture(self.NAMES[p % 4], n, age, P)
        if p > 0 and n % 16 == 0: c = mix(self.picture(self.NAMES[(p - 1) % 4], n, age, P), c, mj(age))     # blended over the first beat
        return c * self.loud

def cap(c):
    c = np.clip(c, 0, 255); x = c.sum(); return c * (MAX_SUM / x) if x > MAX_SUM else c

class Player:
    """one tick every 1/HZ s: is there music, where is the beat, what does every lamp show"""
    def __init__(self, seed=None):
        self.clock, self.lights, self.rng = Clock(), Lights(), np.random.default_rng(seed)
        self.g, self.state, self.since, self.glow, self.start, self.cand, self.pic = 0.0, 'quiet', 0.0, np.zeros((N, 3)), 0.0, None, 'quiet glow'
    def tick(self, T, ear, dt=1 / HZ):
        b, say = ear.beat, None; sure = b is not None and ear.loud() and b[2] >= (CONF_OFF if self.state == 'music' else CONF_ON)
        self.since = self.since + dt if (sure if self.state == 'quiet' else not sure) else 0.0
        if self.state == 'quiet' and sure and (self.cand is None or abs(b[0] / self.cand - 1) > .03): self.cand, self.since = b[0], 0.0     # the same beat all the time, not only a sure one
        if self.state == 'quiet' and self.since > ON_SECS:
            self.clock.sync(b, T); self.start = math.ceil(self.clock.B); self.state, self.since = 'music', 0.0
            say = f'music! {60 / b[0]:.0f} beats a minute (lights at {60 / self.clock.P:.0f}), sure {b[2]:.2f}'
        elif self.state == 'music' and self.since > OFF_SECS: self.state, self.since = 'quiet', 0.0; say = 'the music stopped: quiet glow'
        self.clock.tick(dt, b if sure else None, T)
        self.g += max(-dt / 1.0, min(dt / .5, (1.0 if self.state == 'music' else 0.0) - self.g))      # in over 0.5 s, out over 1 s
        self.lights.update(dt, ear)
        hear = 0.0 if ear.floor is None else max(0.0, min(1.0, (ear.level - ear.floor) / 30))
        c = quiet_lights(T, hear, self.rng)
        if self.g > 0: c = mix(c, self.lights.frame(self.clock.B, self.start, self.clock.P), mj(self.g))
        self.pic = Lights.NAMES[int((self.clock.B - self.start) // 16) % 4] if self.state == 'music' else 'quiet glow'
        self.glow = self.glow + .7 * (cap(c) - self.glow); return self.glow, say

def paper(sound, seed=0):
    """the lights for a whole recording (samples at SR), as the tree would show them: one frame every 1/HZ s, what it said when, the picture in each frame"""
    ear, pl, frames, said, pics, fed, last = Ear(), Player(seed), [], [], [], 0, -1.0
    for i in range(int(len(sound) / SR * HZ)):
        T = i / HZ; n = min(len(sound), int((T + 1 / HZ) * SR)); ear.feed(sound[fed:n], T + 1 / HZ); fed = n
        if T - last >= .25: last = T; ear.analyse()
        c, say = pl.tick(T, ear); frames.append(c.copy()); pics.append(pl.pic)
        if say: said.append((T, say))
    return np.array(frames), said, pics

# ---------- the show ----------
def say(*a):
    try: print(*a, flush=True)
    except (BrokenPipeError, OSError): pass

def run(o):
    stop = []; ear = Ear()
    for sg in (signal.SIGTERM, signal.SIGINT, getattr(signal, 'SIGHUP', signal.SIGINT)): signal.signal(sg, lambda *_: stop.append('told to stop'))
    if o.ear:
        threading.Thread(target=listen_live, args=(ear, stop), daemon=True).start(); t0 = time.time()
        while not stop and time.time() - t0 < 60 * o.minutes:
            time.sleep(.5); b = ear.beat
            say(f'level {ear.level:6.1f} dB (quiet {ear.floor if ear.floor is not None else 0:6.1f})  ' + (f'{60 / b[0]:5.1f} beats a minute, sure {b[2]:.2f}' if b else 'listening...'))
        return
    if o.wav:
        t0 = time.perf_counter(); frames, said, _ = paper(read_wav(o.wav), o.seed or 0)
        for T, x in said: say(f'{T:6.1f} s  {x}')
        say(f'{len(frames)} frames in {time.perf_counter() - t0:.1f} s; most light in one frame {frames.sum((1, 2)).max():.0f} of {MAX_SUM}'); return
    from joint1 import holder
    if holder(): sys.exit('A scene is holding the tree up and drives its lights. Lower it first: python jingle_dance.py --down')
    import serial; port = serial.Serial(o.port, 1000000, timeout=0)
    threading.Thread(target=listen_live, args=(ear, stop), daemon=True).start()
    pl = Player(o.seed); dt = 1 / HZ; t_start = time.perf_counter(); last_say = -9.0
    say('Listening. The tree does not move.')
    try:
        while not stop:
            T = time.perf_counter()
            if T - t_start > 60 * o.minutes: say(f'{o.minutes} min are over'); break
            c, x = pl.tick(T, ear)
            if x: say(f'{T - t_start:6.1f} s  {x}')
            leds.show(port, c.round().astype(int).tolist())
            b = ear.beat
            if T - last_say > 8 and b: last_say = T; say(f'{T - t_start:6.1f} s  {pl.state:5s}  {60 / b[0]:5.1f} beats a minute, sure {b[2]:.2f}, level {ear.level - (ear.floor or 0):4.1f} dB over quiet')
            w = T + dt - time.perf_counter()
            if w > 0: time.sleep(w)
        if stop: say('Stopped:', stop[0])
    finally: leds.off(port); port.close()

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--port', default='/dev/ttyACM0', help='the XIAO bridge (LEDs). The servos are never touched')
    ap.add_argument('--ear', action='store_true'); ap.add_argument('--wav', help='hear this file instead (goes with --dry)')
    ap.add_argument('--minutes', type=float, default=10); ap.add_argument('--seed', type=int)
    o = ap.parse_args()
    run(o)

if __name__ == '__main__': main()
