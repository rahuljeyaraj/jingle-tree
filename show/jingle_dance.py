"""Jingle Bells on the tree: all six motors and all 196 LEDs at full brightness, in time with the music. Runs on the Pi.
The music plays on the PC: start it there with  python jingle_play.py  (it starts this over ssh and keeps both clocks together).

  python jingle_dance.py --music    without the PC: the music comes from the Pi's own sound board (ReSpeaker, card seeed2micvoicec)
  python jingle_dance.py --new      version 4: the dance written in jingle_score.py (engine: choreo.py); goes with --music, --part and --dry
  python jingle_dance.py --scene ceremony --music   scene 1, the lighting up (ceremony.py)
  python jingle_dance.py --down     after a scene the tree stays up, lit, for HOLD_MIN minutes or until the next scene or dance: this lowers it now
  python jingle_dance.py --dry      no servos: checks the whole dance against the limits, and the LED power

Song: Kevin MacLeod, "Jingle Bells (120bpm)", CC BY 3.0 (incompetech.com). 120.0 beats a minute. Intro 0-4.02 s, then three times
verse (32 beats, 16 s) + chorus (32 beats, 16 s), last note at 100.02 s. A "hey" hit falls on beat 31 of each part.
LED power: the 3 channels of a lamp add up to 255 at most (star more), all lamps together at most MAX_SUM: the same as
rainbow.py --total 255, about 4 A, the most this tree's supply gives.
If the PC stops or the link breaks, the tree parks itself.
"""
import argparse, json, math, os, select, signal, subprocess, sys, time
from pathlib import Path
import numpy as np
import leds, tree
from tree import Tree, V, HZ, Stop, j1pose, j2pose, J3_MAX
from joint1 import kf, holder

sin, cos, PI, TAU = math.sin, math.cos, math.pi, 2 * math.pi
START, END, LENGTH = 4.02, 100.02, 103.0
LEAD, GLIDE_LEAD = .08, .01                              # s. The servos follow about 80 ms late, so they are told this much early. In a scene they glide, and follow 10 ms late
MAX_SUM = 196 * 255
HOLD_MIN = 30                                            # after a scene the tree stays up this long, then it sits down by itself
PID = Path(__file__).resolve().with_name('holding.pid')

# ---------- the moves: song time s -> heave mm, joint 1 lean side, front, joint 2 lean side, front, turn (deg) ----------
# + side = YOUR RIGHT, + front = towards you, + turn = the star goes to your right
def where(T):
    """round 0-2, 'verse' or 'chorus', beat 0-32 in it"""
    b = (T - START) * 2; r = int(b // 64); b -= 64 * r
    return (r, 'verse', b) if b < 32 else (r, 'chorus', b - 32)

# Version 3 (version 2 swung slowly and freely, and felt random). Now POSES that
# land on the sung notes, held a moment, and then the next one. The recording (measured): first note of the verse at 4.02 s, 2 beats a second, a line of
# the song is 4 beats, two notes a beat. Chorus: "jin-gle bells" = beats 0, .5, 1 (held); again 2, 2.5, 3 (held); "jin-gle all the way" 4, 4.5, 5, 5.5, 6 (held).
# A pose: (beat it lands on, beats the way there takes, {channel: value}). Channels: h mm, s and f the lean of the whole tree to your right and towards you
# (1 = full), t turn deg (+ = your right). The ways are minimum-jerk curves, so there is no jump anywhere however they follow each other.
SMOOTH, FOLLOW, R1, R2 = .04, .3, 9.0, 10.0              # s; beats the middle joint comes after the bottom one; deg: a full lean of joint 1 and of joint 2
def P(land, way, **k): return (land, way, k)

def verse(r):
    m = -1 if r % 2 else 1
    k = [P(2, 1.7, h=14, s=m, f=.2, t=70 * m), P(4.4, 1.2, h=-18, s=.3 * m, f=.4),                                       # DASHING through the SNOW: thrown to one side
         P(6, 1.6, h=14, s=-m, f=.2, t=-70 * m), P(8.4, 1.2, h=-20, s=0, f=.6, t=0),                                     # in a one horse open SLEIGH: to the other
         P(10, 1.6, h=32, f=-.7), P(13, 1.6, h=0, f=.3),                                                                 # o'er the FIELDS we go: tall, looking far
         P(14, .9, h=12, f=-.5), P(16, 1.2, h=-6, f=0)]                                                                  # LAUGHING all the way: head back (ha ha ha: LAUGH)
    k += [P(17.2, 1.4, t=50 * m, s=.6 * m), P(19, 1.7, t=-50 * m, s=-.6 * m)]                                            # BELLS on bobtail RING: the star rings
    k += [P(20.6, 1.5, h=-34, f=.5, s=0, t=0), P(23, 2.2, h=34, f=-.4)]                                                  # making spirits BRIGHT: from the floor to the top
    k += [P(24.6, 1.2, h=0, f=0)]                                                                                        # what fun it is to ride and sing: the big circle (CIRCLE)
    k += [P(30, 1.6, h=-37, f=.9, s=0, t=0)]                                                                             # a sleighing song tonight: bows low, waits ...
    return k
def chorus(m, last):
    k = [P(1, 1.15, h=26, s=m, f=0, t=60 * m), P(2.1, .9, h=2), P(3, 1.35, h=26, s=-m, t=-60 * m), P(4.4, 1.1, h=-14, s=0),      # jingle BELLS, jingle BELLS
         P(6.2, 2.0, h=36, f=-.45, t=100 * m), P(8.1, 1.2, h=-6, f=.2),                                                                    # jingle all the WAY: up and round
         P(11, 3.6, t=0),                                                                                                                # oh what fun it is to ride (RIDE)
         P(12.7, 1.1, h=-24, s=.9 * m, f=.3, t=45 * m), P(14, 1.3, h=6, s=-.9 * m, t=-45 * m)]                                           # in a one horse open SLEIGH: a swoosh
    k += [P(15.1, 1.0, h=34, s=0, f=-.5, t=0), P(16.3, .9, h=2, f=0)] if not last else [P(15.6, 1.4, h=-34, s=0, f=.8, t=0)]             # ... HEY!
    return k
INTRO = [P(-6, 1.6, h=-36, f=.7), P(-4.5, 1.2, t=45, s=.3), P(-3, 1.2, t=-45, s=-.3), P(-1.4, 1.2, t=0, s=0), P(.2, 1.4, h=0, f=0)]
OUTRO = [P(192, 1.2, h=37, f=-.6), P(193.6, 1.4, t=0)]

KEYS = {c: [] for c in 'hsft'}
def add(b0, poses):
    for land, way, k in poses:
        for c, v in k.items(): KEYS[c].append((b0 + land, way, v))
add(0, INTRO)
for r_ in range(3):
    m_ = -1 if r_ % 2 else 1
    add(64 * r_, verse(r_)); add(64 * r_ + 32, chorus(m_, False)); add(64 * r_ + 48, chorus(-m_, r_ == 2))
add(0, OUTRO)
MOST = dict(h=(520, 135), s=(60, 30), f=(60, 30), t=(850, 215))      # the hardest a way may be: per s2 and per s; a way that is too short starts earlier
for c_ in KEYS:
    KEYS[c_].sort(); last_ = 0.0
    for i_, (l_, w_, v_) in enumerate(KEYS[c_]):
        d_ = abs(v_ - last_); last_ = v_; KEYS[c_][i_] = (l_, max(w_, 2 * math.sqrt(5.77 * d_ / MOST[c_][0]), 2 * 1.875 * d_ / MOST[c_][1]), v_)

def track(c, b):
    v = last = 0.0
    for land, way, to in KEYS[c]:
        x = (b - land - .12) / way + 1                   # .12 beat: a minimum-jerk curve looks "there" a little before its end
        if x > 0: x = min(1, x); v += (to - last) * x * x * x * (10 - 15 * x + 6 * x * x)
        last = to
    return v
def window(b, a, z, e=.7):                               # 0 outside beats a to z, 1 inside, soft edges
    x = max(0, min(1, (b - a) / e, (z - b) / e)); return x * x * (3 - 2 * x)
def whole(b):
    """h, s, f, t at beat b: the poses, and the moves that go on and on"""
    h, s_, f, t = (track(c, b) for c in 'hsft')
    if 0 <= b < 192:
        r = int(b // 64); c = b % 64; m = -1 if r % 2 else 1
        w = window(c, 13.6, 16.2, .4); f += .45 * w * sin(TAU * c)                                                       # ha ha ha: two nods a second
        w = window(c, 24, 28.6); a = PI * (c - 24) / 2; s_ += w * sin(a) * m; f += w * cos(a); t += 60 * w * sin(a - .5) * m; h += 10 * w * sin(a)
        for q in (32, 48):
            w = window(c, q + 7.7, q + 12.2); h += 11 * w * -cos(PI * (c - q)); f += .6 * w * cos(PI * (c - q) - .4)     # ride: a hop on every second beat
    return h, s_, f, t

def song(T):
    """heave mm, joint 1 lean side and front, joint 2 lean side and front, turn (deg) at song time T"""
    b = (T - START) * 2; h, s1, f1, _ = whole(b); _, s2, f2, _ = whole(b - FOLLOW); t = whole(b - .1)[3]
    return h, R1 * s1, R1 * f1, R2 * s2, R2 * f2, t

def path(size=1.0):
    P = [np.r_[j1pose(0), 0, 0, 0]]
    for i in range(int(LENGTH * HZ)):
        g = min(1, i / HZ / 1.0); u, s1, f1, s2, f2, tn = (size * g * x for x in song(i / HZ))
        P.append(np.r_[j1pose(u, s1, f1), j2pose(s2, f2), max(-J3_MAX, min(J3_MAX, tn))])
    P = np.array(P); n = int(4 * SMOOTH * HZ) + 1; k = np.exp(-.5 * (np.arange(-n, n + 1) / (SMOOTH * HZ)) ** 2); k /= k.sum()
    P = np.r_[np.repeat(P[:1], n, 0), P, np.repeat(P[-1:], n, 0)]                                    # a mean of allowed poses, so it stays inside the limits
    return np.array([np.convolve(P[:, j], k, 'valid') for j in range(6)]).T[1:]

# ---------- the lights: every lamp by itself ----------
K, ANG, Y, H = leds._layout()                            # layer, angle round the tree, height in its layer, height on the tree (0-1)
N = leds.NUM; STAR = list(leds.STAR)
RED, GREEN, WHITE, GOLD, BLUE = (np.array(c, float) for c in ((255, 0, 0), (0, 255, 0), (85, 85, 85), (180, 75, 0), (0, 0, 255)))
XMAS = np.array([RED, GREEN, WHITE, GOLD]); PARTY = np.array([RED, GREEN, BLUE, WHITE, GOLD])
def rainbow(h):
    x = (np.asarray(h) % 1) * 3; i = x.astype(int) % 3; f = x - np.floor(x); c = np.zeros((N, 3)); n = np.arange(N)
    c[n, i] = 255 * (1 - f); c[n, (i + 1) % 3] += 255 * f; return c
def dice(seed, k): return np.random.default_rng(int(seed)).integers(0, k, N)      # the same throw for the same beat
TURNS = ANG / TAU
def mix(c, d, w):                                        # w (0-1, one number or one per lamp) of d over c
    w = np.asarray(w, float); w = w[:, None] if w.ndim else w
    return c * (1 - w) + np.asarray(d) * w
VERSE_NOTES = [4 * k + x for k in range(8) for x in (0, .5, 1, 1.5, 2, 3.5)]                                             # C A G F C, and the pick-up
CHORUS_NOTES = [0, .5, 1, 2, 2.5, 3, 4, 4.5, 5, 5.5, 6, 8, 8.5, 9, 9.5, 10, 10.5, 11, 11.5, 12, 12.5, 13, 13.5, 14, 15]
def note(b, notes):                                      # number of the note that sounds at beat b, and beats since it began
    k = max(0, int(np.searchsorted(notes, b + 1e-6)) - 1); return k, b - notes[k]

body = whole                                             # what the lamps follow; --new puts version 4's body here
def lights(T):
    """the lamps do what the body does, and change on every sung note"""
    if T < .02: return np.zeros((N, 3))
    b = (T - START) * 2; h, s_, f, t = body(b); up = max(0, min(1, (h + 38) / 74))
    side = np.cos(ANG - math.atan2(-f, s_)) * min(1, math.hypot(s_, f)); star = np.cos(ANG - 1.5 * PI - math.radians(t))     # 1 = on the side it leans to / the star looks to
    strip = np.floor(8 * TURNS + .5).astype(int)
    if T < START:                                        # sleigh bells: gold and white sparks, the light rises to the first note
        c = np.where((dice(b * 4 + 99, 3) == 0)[:, None], WHITE, GOLD) * (H < .15 + T / 3.8)[:, None]
    elif T >= END: c = np.where((dice((T - END) * 8, 3) == 0)[:, None], WHITE, GOLD)
    else:
        r, part, q = where(T)
        if part == 'verse':
            k, age = note(q, VERSE_NOTES); hit = math.exp(-age / .35)
            if q < 8: c = mix(np.array([BLUE, WHITE])[(strip + k) % 2], WHITE, np.clip(side, 0, 1)); c = mix(c, GOLD, hit * (side > .3))              # snow flies to the side it leans to
            elif q < 13.3: c = mix(np.array([GREEN, RED])[(np.floor(H * 6).astype(int) + k) % 2], GOLD, np.exp(-((H - up) / .13) ** 2))              # fields: rings, a gold ring at its height
            elif q < 16.4: c = PARTY[dice(1000 * r + int(q * 2), 5)]                                                                                # ha ha ha: new colours on every ha
            elif q < 20: c = mix(np.array([RED, GREEN])[(strip + k) % 2], GOLD, np.clip(2 * star, 0, 1)); c = mix(c, WHITE, hit * (star > .6))       # bells: gold where the star points
            elif q < 24: c = np.where((H < .05 + 1.05 * up)[:, None], np.where((dice(q * 6, 4) == 0)[:, None], WHITE, GOLD), RED)                    # spirits bright: gold climbs with it
            elif q < 28.4: c = mix(rainbow(TURNS + .4 * H), WHITE, np.clip(2.2 * side - 1.1, 0, 1))                                                  # the circle: a white beam goes round with the lean
            else: c = np.where((H < max(.12, 1.15 - (q - 28.4) / 2.2))[:, None], np.where(((strip + k) % 2 == 0)[:, None], RED, GOLD), 0.)           # it bows, the light sinks to the floor ...
        else:
            m = q % 16; k, age = note(m, CHORUS_NOTES); hit = math.exp(-age / .3)
            if q >= 31 and r < 2 or m >= 14.9 and q < 31: c = np.tile(WHITE, (N, 1)) if m % 1 < .5 and m >= 15 else PARTY[dice(1000 * r + int(q * 4), 5)]    # hey!
            elif m < 4.1: c = mix(np.array([RED, GREEN])[(strip + k) % 2], GOLD, np.clip(2.5 * side, 0, 1)); c = mix(c, WHITE, .9 * hit * (side > .2) if m % 2 >= .9 else .5 * hit)   # jingle BELLS
            elif m < 8: c = mix(rainbow(TURNS - t / 180 + .8 * H), WHITE, np.exp(-((H - (m - 4) / 2) / .12) ** 2) if m < 6.4 else .5 * hit)            # all the WAY: a white ring runs up, colours turn with the star
            elif m < 12: c = np.array([RED, GREEN, WHITE])[(np.floor(H * 7).astype(int) - k) % 3]                                                    # ride: rings run up, a step on every note
            else: c = mix(np.array([BLUE, GREEN])[(strip + k) % 2], WHITE, np.clip(2 * side, 0, 1))                                                  # sleigh: a white swoosh
        c = c.copy()
    c[STAR] = np.array([255., 255, 255]) if b % 1 < .3 and b >= 0 else np.array([255, 190, 90.])                                                     # star: a white blink on every beat
    x = c.sum(); return c * (MAX_SUM / x) if x > MAX_SUM else c

def say(*a):
    try: print(*a, flush=True)
    except (BrokenPipeError, OSError): pass              # the PC has gone: carry on, so the tree still parks

WAV, CARD = Path.home() / 'music' / 'jingle_bells_120.wav', 'seeed2micvoicec'
def pi_music(a=0.0, z=1e9):
    """starts the song (second a to z of it) on the Pi's sound board: (player, perf_counter at which second 0 of the song was or would have been). ALSA's trigger_time is the same clock"""
    wav = WAV
    if a > 0 or z < LENGTH:
        import wave
        wav = Path('/tmp/jingle-part.wav')
        with wave.open(str(WAV)) as w, wave.open(str(wav), 'wb') as o:
            o.setparams(w.getparams()); R = w.getframerate(); w.setpos(int(a * R)); o.writeframes(w.readframes(int((min(z, w.getnframes() / R) - a) * R)))
    p = subprocess.Popen(['aplay', '-q', '-D', f'plughw:CARD={CARD},DEV=0', str(wav)], stdin=subprocess.DEVNULL)
    f = Path(f'/proc/asound/{CARD}/pcm0p/sub0/status'); end = time.time() + 4
    while time.time() < end and p.poll() is None:
        d = dict(x.split(':', 1) for x in f.read_text().splitlines() if ':' in x); d = {k.strip(): v.strip() for k, v in d.items()}
        if d.get('state') == 'RUNNING' and int(d.get('hw_ptr', 0)) > 0: return p, float(d['trigger_time']) - a
        time.sleep(.005)
    p.kill(); raise Stop('the sound board plays nothing')

def take_over(sig):
    """asks the process that holds the tree up to let go: SIGUSR1 = leave the motors on, somebody else takes them; SIGTERM = lower the tree first"""
    pid = holder()
    if not pid: return False
    os.kill(pid, sig); end = time.time() + (5 if sig == signal.SIGUSR1 else 25)
    while holder() and time.time() < end: time.sleep(.02)
    if holder(): sys.exit(f'The process that holds the tree up (pid {pid}) does not let go')
    return True

def hold_up(t, q, T0):
    """a process of its own from here on: the tree stays standing and lit, still watched 50 times a second (heat, supply, blocked joints)"""
    if os.fork(): os._exit(0)
    os.setsid(); log = os.open(str(PID.with_name('holding.log')), os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o644); nul = os.open(os.devnull, os.O_RDONLY)
    os.dup2(nul, 0); os.dup2(log, 1); os.dup2(log, 2)
    told = []
    for s in (signal.SIGTERM, signal.SIGINT, signal.SIGHUP, signal.SIGUSR1): signal.signal(s, lambda n, _: told.append(n))
    PID.write_text(str(os.getpid())); t.t = time.perf_counter(); end = time.time() + 60 * HOLD_MIN; bad = beat = 0
    try:
        while not told and time.time() < end:
            leds.show(t.s.port, lights(time.perf_counter() - T0).round().astype(int).tolist())
            try: t.step(q, V(60, 60, 60)); bad = 0
            except Stop as e:
                bad += 1
                if 'impossible readings' not in str(e) or bad > 5: raise
                t.s._last = t.s._rej = None; t.t = time.perf_counter()
            if len(t.trace) >= 3000:
                d = np.array(t.trace); beat += 1; say(f'{beat} min: load {abs(d[:, 13:19]).max(0).round()} %, supply {d[:, 19:25].min()}-{d[:, 19:25].max()} V, off by {abs(d[:, 1:7] - d[:, 7:13]).max().round(1)} deg, {t.s.read()[3].max():.0f} C, missed {t.s.misses}'); t.trace.clear()
        if told and told[-1] == signal.SIGUSR1: say('handed over, motors on'); PID.unlink(); os._exit(0)
        say('sitting down:', 'told to' if told else f'{HOLD_MIN} min are over')
    except BaseException as e: say('STOPPED:', repr(e))
    try:
        try: t.park()
        except Stop as e: say('STOPPED while parking:', e)
        t.s.off(); leds.off(t.s.port); say('motors off')
    finally: PID.unlink(missing_ok=True); os._exit(0)

def main():
    global body, lights, LENGTH, WAV
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--port', default='/dev/ttyACM0'); ap.add_argument('--dry', action='store_true'); ap.add_argument('--music', action='store_true'); ap.add_argument('--new', action='store_true'); ap.add_argument('--scene', help='a scene by itself, with its own sound: ceremony')
    ap.add_argument('--down', action='store_true', help='lower the tree that a scene left standing'); ap.add_argument('--park', action='store_true', help='with --scene: sit down at the end')
    ap.add_argument('--part', type=float, nargs=2, metavar=('FROM', 'TO'), help='with --music: only these seconds of the song')
    ap.add_argument('--size', type=float, default=1.0); ap.add_argument('--force', type=float, default=100)
    o = ap.parse_args()
    if o.down: print('Sat down, motors off.' if take_over(signal.SIGTERM) else 'The tree is not being held up.'); return
    if o.scene:
        s = __import__(o.scene); Q = s.make().servos(o.size); lights, LENGTH, WAV = s.lights, s.LENGTH, Path.home() / 'music' / f'{o.scene}.wav'
    elif o.new:
        import jingle_score; d = jingle_score.make(); Q = d.servos(o.size); body = d.body
    else: Q = path(o.size)
    o.part = (o.part[0], min(o.part[1], LENGTH)) if o.part else (0, LENGTH)      # only now is it known how long the scene is
    if o.dry:
        t = Tree(o.port, o.force, True); [t.limits(q) for q in Q]; [t.to_steps(q) for q in Q]
        v = np.gradient(Q, 1 / HZ, axis=0); a = np.gradient(v, 1 / HZ, axis=0)
        print(f'plays from {o.part[0]:.1f} to {o.part[1]:.1f} s of {LENGTH:.1f}')
        print('arms', Q[:, :3].min().round(1), 'to', Q[:, :3].max().round(1), '| joint 2', abs(Q[:, 3:5]).max(0).round(1), '| turn', Q[:, 5].min().round(), 'to', Q[:, 5].max().round())
        print('top speed', abs(v).max(0).round(), 'deg/s | top acceleration', abs(a).max(0).round())
        if not o.new and not o.scene:
          raw = np.array([np.r_[j1pose(*song(i / HZ)[:3]), 0, 0, song(i / HZ)[5]] for i in range(len(Q))]); e = abs(raw - Q)
          print('behind the plan, 95 % of the time under: joint 1', np.percentile(e[:, :3], 95).round(1), 'turn', np.percentile(e[:, 5], 95).round(1), 'deg')
        S = []; t0 = time.perf_counter()
        for i in range(len(Q)): S.append(lights(i / HZ))
        print(f'LED frame {1000 * (time.perf_counter() - t0) / len(Q):.2f} ms'); S = np.array(S)
        lit = (S.sum(2) > 0).sum(1); print('lamps lit: fewest after the intro', lit[int(4.1 * HZ):].min(), '| channel sum of a lamp, mean', S[int(4.1 * HZ):].sum(2).mean().round(), '| most in one frame', S.sum((1, 2)).max().round(), 'of', MAX_SUM)
        return
    stop = []
    for s in (signal.SIGTERM, signal.SIGINT, signal.SIGHUP): signal.signal(s, lambda *_: stop.append(1))
    player = None
    if not o.music: os.set_blocking(0, False)
    buf = b''
    def lines():
        nonlocal buf
        if o.music: return []
        if select.select([0], [], [], 0)[0]:
            d = os.read(0, 4096)
            if not d: stop.append(1)                     # the PC has gone
            buf += d
        *full, buf = buf.split(b'\n'); return [x.decode().split() for x in full]
    if take_over(signal.SIGUSR1): say('The tree is already standing')
    t = Tree(o.port, o.force); skipped = 0
    try:
        if o.scene: leds.show(t.s.port, lights(o.part[0]).round().astype(int).tolist())       # a scene starts from the dark (or as --part begins): also while the tree stands up
        t.start(); t.go(Q[int(o.part[0] * HZ)], V(20, 8, 40)); hold = t.q.copy(); say('READY')
        if o.scene: t.stiff(t.STIFF)
        t0, wait = None, time.time()
        if o.music: player, t0 = pi_music(*o.part); say(f'music from the Pi, song is {1000 * (time.perf_counter() - t0):.0f} ms in')
        while t0 is None:
            for w in lines():
                if w[0] == 'PING': say('PONG', time.perf_counter())
                if w[0] == 'START': t0 = float(w[1])     # this Pi's perf_counter at which the song's first sample is heard
            if stop or time.time() - wait > 60: raise Stop('no music')
            time.sleep(.0005)
            if t0 is None and time.perf_counter() - t.t > 1: t.step(hold, V(60, 60, 60))
        t.t = time.perf_counter(); n0 = len(t.trace); last = -1; glow = np.array(lights(o.part[0]), float) if o.scene else np.zeros((N, 3))
        while True:
            T = time.perf_counter() - t0
            if T >= o.part[1] - .2: break
            lines()
            if stop: raise Stop('told to stop')
            glow = glow + .6 * (lights(T + .03) - glow)      # crisp on the note, without a hard flicker
            leds.show(t.s.port, glow.round().astype(int).tolist())
            x = max(0, o.part[0] * HZ, min(len(Q) - 1.001, (T + (GLIDE_LEAD if o.scene else LEAD)) * HZ)); i = int(x); q = Q[i] + (Q[i + 1] - Q[i]) * (x - i)
            z = min(len(Q) - 1.001, x + t.AHEAD * HZ); j = int(z); ahead = Q[j] + (Q[j + 1] - Q[j]) * (z - j) if o.scene else None      # scenes glide, see Tree.step
            try: t.step(q, V(400, 400, 400), ahead)
            except Stop as e:
                if 'impossible readings' not in str(e) or skipped > 5: raise
                skipped += 1; t.s._last = t.s._rej = None; say('  bad reading, carrying on'); t.t = time.perf_counter()
            if int(T) // 16 != last and T > 0: last = int(T) // 16; say(f'  song {T:5.1f} s')
        lag, sp, load, vhi, vlo = tree.group_stats(t, n0)
        say(f'  played to {T:.1f} s of {LENGTH:.1f}')
        say(f'  lag {np.round(lag, 1)} deg | top speed {np.round(sp)} deg/s | load {np.round(load)} % | supply {vlo:.1f}-{vhi:.1f} V (joint 1, 2, 3)')
        if o.scene and not o.park:
            say(f'Done. Missed replies {t.s.misses}, bad readings {skipped}. The tree stays up, motors on, for {HOLD_MIN} min. To lower it: python jingle_dance.py --down')
            Path(__file__).resolve().with_name('jingle-last-run.json').write_text(json.dumps(t.trace)); t.trace.clear(); t.stiff(); hold_up(t, t.q.copy(), t0)
        leds.show(t.s.port, lights(LENGTH - .5 if o.scene else END + 1).round().astype(int).tolist()); t.park()
        say(f'Done. Missed replies {t.s.misses}, bad readings {skipped}. Motors off.')
    except Stop as e:
        say('STOPPED:', e)
        if player: player.terminate()
        try: t.park()
        except Stop as e2: say('STOPPED while parking:', e2)
    finally:
        if player and player.poll() is None: player.terminate()
        t.s.off(); leds.off(t.s.port)
        if t.trace: Path(__file__).resolve().with_name('jingle-last-run.json').write_text(json.dumps(t.trace))

if __name__ == '__main__': main()
