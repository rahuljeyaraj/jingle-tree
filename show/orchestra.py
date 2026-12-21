"""The orchestra behind the scenes' music: single notes of real instruments from the VSCO 2 Community Edition library (github.com/sgossner/VSCO-2-CE, CC0),
listed in sounds/vsco-notes.txt; the first run fetches them into sounds/vsco (180 MB). Needs numpy, scipy, soundfile.

  start(seconds)                                  an empty score
  pluck('harp', 'F4', t, loudness, pan)           harp, glock
  bow('violin', 'A4', from, to, loud, loud, pan)  violin, viola, cello, bass, horn
  add(sound, t, loudness, pan, room)              any recording
  finish(file, fade, more)                        adds the hall and writes the wav
"""
import re
from pathlib import Path
from urllib.parse import unquote
from urllib.request import urlopen
import numpy as np
import soundfile as sf
from scipy.ndimage import maximum_filter1d, minimum_filter1d, uniform_filter1d
from scipy.signal import fftconvolve, resample_poly, butter, sosfilt
HERE = Path(__file__).resolve().parent; LIB = HERE / 'sounds' / 'vsco'
LIB.mkdir(exist_ok=True)
for url in (HERE / 'sounds' / 'vsco-notes.txt').read_text().split():
    f = LIB / unquote(url.rsplit('/', 1)[1])
    for tries in range(4):
        if f.exists(): break
        try: print('fetching', f.name); t = f.with_suffix('.part'); t.write_bytes(urlopen(url, timeout=20).read()); t.replace(f)
        except OSError as e: print('  again:', e)
R = 48000; NM = 'C C# D D# E F F# G G# A A# B'.split()
midi = lambda s: 12 * (int(s[-1]) + 1) + NM.index(s[:-1])
HEAD = dict(harp='KSHarp_', violin='VlnEns_susVib_', viola='ViolaEns_susvib_', cello='susvib_', bass='BKCtbss_SusVib_', horn='MOHorn_sus_', glock='glock_')          # their names are an octave low, but for the harp
BANK = {k: {midi(''.join(re.search(r'_([A-G]#?)(\d)', '_' + p.stem[len(h):]).groups())) + (0 if k == 'harp' else 12): p for p in LIB.glob(h + '*.wav')} for k, h in HEAD.items()}
STORE = {}
def note(ins, m):
    """the nearest recording, moved to the pitch, cut to its first sound, all equally loud"""
    if (ins, m) not in STORE:
        near = min(BANK[ins], key=lambda q: abs(q - m)); assert abs(near - m) <= (3 if ins in ('glock', 'violin') else 2), (ins, m, near)
        x, r = sf.read(BANK[ins][near], always_2d=True); a = np.abs(x).max(1); x = x[max(0, int(np.argmax(a > .08 * a.max())) - int(.004 * r)):]
        cents = 0
        if ins in ('harp', 'glock'):                      # as recorded the harp is a little flat and the glockenspiel a little sharp: tune both to the strings
            s = x[int(.2 * r):int(2.2 * r)].mean(1); F = abs(np.fft.rfft(s * np.hanning(len(s)), 1 << 19)); f = np.fft.rfftfreq(1 << 19, 1 / r); f0 = 440 * 2 ** ((near - 69) / 12); k = abs(np.log2(np.maximum(f, 1) / f0)) < .025
            cents = 12 * np.log2(f[k][F[k].argmax()] / f0)
        q = int(round(1000 * 2 ** ((m - near - cents) / 12) * r / R)); g = np.gcd(q, 1000); x = resample_poly(x, 1000 // g, q // g)
        s = x[:int((.6 if ins in ('harp', 'glock') else 5) * R)]; x[:int(.003 * R)] *= np.linspace(0, 1, int(.003 * R))[:, None]; STORE[ins, m] = x / np.sqrt((s ** 2).mean()) * .1
    return STORE[ins, m]
def start(seconds):
    global y, wet, n
    n = int(seconds * R); y, wet = np.zeros((n, 2)), np.zeros((n, 2))
def finish(out, fade=1.2, more=1.0):
    """more: louder than its loudest peak would allow; the few peaks above are turned down for a moment"""
    global y
    rng = np.random.default_rng(1); L = int(2.4 * R); s = np.arange(L) / R; ir = rng.standard_normal((L, 2)) * np.exp(-s / .42)[:, None] * np.minimum(1, s / .015)[:, None]; ir = sosfilt(butter(2, [180, 5200], 'band', fs=R, output='sos'), ir, axis=0); ir /= np.sqrt((ir ** 2).sum(0))
    y += np.stack([fftconvolve(wet[:, k], ir[:, k])[:n] for k in (0, 1)], 1); y = sosfilt(butter(2, 32, 'high', fs=R, output='sos'), y, axis=0)
    y *= .80 * more / abs(y).max()
    if more > 1: e = np.minimum(1, .80 / np.maximum(maximum_filter1d(abs(y).max(1), int(.02 * R)), 1e-9)); e = minimum_filter1d(e, int(.06 * R)); y *= uniform_filter1d(e, int(.05 * R))[:, None]; y = np.clip(y, -.98, .98)
    k = int(fade * R); y[-k:] *= np.cos(np.pi / 2 * np.linspace(0, 1, k))[:, None] ** 2
    sf.write(out, y, R, subtype='PCM_16')
    r = [round(float(np.sqrt((y[int(a * R):int((a + 1) * R)] ** 2).mean())), 3) for a in range(int(n / R))]; print('loudness per second:', ' '.join(f'{a}:{v}' for a, v in enumerate(r)), '| the song itself: 0.05 to 0.14')
def add(x, t, gain, pan=0, room=.35):
    i = max(0, int(t * R)); x = x[:n - i]; x = x * gain * np.array([np.cos((pan + 1) * np.pi / 4), np.sin((pan + 1) * np.pi / 4)]) * 1.414; y[i:i + len(x)] += x; wet[i:i + len(x)] += x * room
def pluck(ins, m, t, gain, pan=0, room=.5, stop=None):
    """stop: when the harpist's hand damps the string, so that it does not ring into the next chord"""
    x = note(ins, midi(m))
    if stop: s = np.arange(len(x)) / R; x = x * np.cos(np.pi / 2 * np.clip((s - stop + t) / .5, 0, 1))[:, None] ** 2
    add(x, t, gain, pan, room)
def bow(ins, m, t0, t1, g0, g1, pan=0, up=.9, down=1.1):
    """a held note from t0 to t1, from loudness g0 to g1"""
    x = note(ins, midi(m)); L = min(len(x), int((t1 - t0 + down) * R)); s = np.arange(L) / R; g = np.interp(s, [0, t1 - t0], [g0, g1]) * np.sin(np.pi / 2 * np.clip(s / up, 0, 1)) ** 2 * np.cos(np.pi / 2 * np.clip((s - L / R + down) / down, 0, 1)) ** 2
    add(x[:L] * g[:, None], t0, 1, pan, .6)
