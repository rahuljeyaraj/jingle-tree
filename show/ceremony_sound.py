"""Makes sounds/ceremony.wav, the sound of Scene 1, at the times in ceremony.py. Real instruments only: single notes from the VSCO 2 Community Edition library
(github.com/sgossner/VSCO-2-CE, CC0), listed in sounds/vsco-notes.txt; the first run fetches them into sounds/vsco (130 MB). Needs numpy, scipy, soundfile.
A harp climbs with the light while strings and horn swell; the cymbal opens into the star; two glockenspiel notes, as the star comes on and at its brightest;
then the harp comes down with the star's light. F major, like the song that follows.
"""
import re, sys
from pathlib import Path
from urllib.parse import unquote
from urllib.request import urlretrieve
import numpy as np
import soundfile as sf
from scipy.signal import fftconvolve, resample_poly, butter, sosfilt
import ceremony as C
HERE = Path(__file__).resolve().parent; LIB = HERE / 'sounds' / 'vsco'; OUT = HERE / 'sounds' / 'ceremony.wav'
LIB.mkdir(exist_ok=True)
for url in (HERE / 'sounds' / 'vsco-notes.txt').read_text().split():
    f = LIB / unquote(url.rsplit('/', 1)[1])
    if not f.exists(): print('fetching', f.name); t = f.with_suffix('.part'); urlretrieve(url, t); t.replace(f)
R = 48000; n = int(C.LENGTH * R); y, wet = np.zeros((n, 2)), np.zeros((n, 2)); NM = 'C C# D D# E F F# G G# A A# B'.split()
midi = lambda s: 12 * (int(s[-1]) + 1) + NM.index(s[:-1])
HEAD = dict(harp='KSHarp_', violin='VlnEns_', viola='ViolaEns_', cello='susvib_', bass='BKCtbss_', horn='MOHorn_', glock='glock_')          # their names are an octave low, but for the harp
BANK = {k: {midi(''.join(re.search(r'_([A-G]#?)(\d)', '_' + p.stem[len(h):]).groups())) + (0 if k == 'harp' else 12): p for p in LIB.glob(h + '*.wav')} for k, h in HEAD.items()}
STORE = {}
def note(ins, m):
    """the nearest recording, moved to the pitch, cut to its first sound, all equally loud"""
    if (ins, m) not in STORE:
        near = min(BANK[ins], key=lambda q: abs(q - m)); assert abs(near - m) <= 2, (ins, m, near)
        x, r = sf.read(BANK[ins][near], always_2d=True); a = np.abs(x).max(1); x = x[max(0, int(np.argmax(a > .08 * a.max())) - int(.004 * r)):]
        cents = 0
        if ins in ('harp', 'glock'):                      # as recorded the harp is a little flat and the glockenspiel a little sharp: tune both to the strings
            s = x[int(.2 * r):int(2.2 * r)].mean(1); F = abs(np.fft.rfft(s * np.hanning(len(s)), 1 << 19)); f = np.fft.rfftfreq(1 << 19, 1 / r); f0 = 440 * 2 ** ((near - 69) / 12); k = abs(np.log2(np.maximum(f, 1) / f0)) < .025
            cents = 12 * np.log2(f[k][F[k].argmax()] / f0)
        q = int(round(1000 * 2 ** ((m - near - cents) / 12) * r / R)); g = np.gcd(q, 1000); x = resample_poly(x, 1000 // g, q // g)
        s = x[:int((.6 if ins in ('harp', 'glock') else 5) * R)]; x[:int(.003 * R)] *= np.linspace(0, 1, int(.003 * R))[:, None]; STORE[ins, m] = x / np.sqrt((s ** 2).mean()) * .1
    return STORE[ins, m]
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

S = C.STAR; F0 = C.FALL[0]
# ---------- strings and horn: four soft chords, each a little fuller, then home at the star ----------
CH = [(1.2, 3.4, 'cello F2 cello C3 viola A3', .10, .20), (3.4, 5.8, 'cello D2 cello A3 viola D4 viola F4 violin C5', .20, .28),
      (5.8, 7.8, 'bass A#1 cello F3 viola D4 violin F4 violin A4', .26, .36), (7.8, S - .05, 'bass C2 cello G3 viola A#3 violin D4 violin F4 violin C5 horn G3', .34, .62),
      (S - .05, F0 + 1.8, 'bass F1 cello F2 cello C3 cello A3 viola C4 violin F4 violin A4 violin C5 violin F5 horn F3 horn C4', .62, .42), (F0 + 1.8, 15.9, 'bass A#1 cello F2 viola D4 cello A#3 violin F4 violin A#4 horn F3', .40, .34),
      (15.9, 18.5, 'bass F1 cello F2 cello C3 viola A3 viola C4 violin F4 violin A4 horn C4', .34, .26), (18.5, 20.3, 'bass C2 cello G3 viola A#3 violin D4 violin F4', .25, .22),
      (20.3, 21.9, 'bass F1 cello F2 cello C3 viola A3 violin F4 violin C5', .24, .14)]
PAN = dict(violin=-.45, viola=.15, cello=.4, bass=.3, horn=-.2)
for a, b, names, g0, g1 in CH:
    w = names.split()
    for ins, m in zip(w[::2], w[1::2]): k = {'horn': .7, 'violin': .85}.get(ins, 1); bow(ins, m, max(0, a - .25), b, g0 * k, g1 * k, PAN[ins], up=.45 if a == S - .05 else .9)
# ---------- harp: climbs with the light, comes down with the star's light ----------
def harp(names, t0, dt, g0, g1, stop=None):
    w = names.split()
    for i, m in enumerate(w): u = i / max(1, len(w) - 1); pluck('harp', m, t0 + i * dt, g0 + (g1 - g0) * u, .35 * (2 * u - 1), stop=stop)
harp('F2 C3 F3 A3 C4 F4', 1.0, .4, .42, .42, 3.3); harp('D3 A3 D4 F4 A4 C5', 3.4, .4, .45, .48, 5.7); harp('A#2 F3 D4 F4 A4', 5.8, .4, .5, .52, 7.7)
harp('C3 G3 A#3 D4 F4 G4 A#4 D5 F5 G5', 7.8, .19, .5, .62, S)
for m in 'F2 C3 A3 F4 C5'.split(): pluck('harp', m, S, .5, stop=F0 + 1.8)
for i, m in enumerate('C6 A5 F5 C5 A4 F4 D5 A#4 F4 D4 A#3 F3'.split()): t = F0 + C.FALL[1] / 12 * i; pluck('harp', m, t, (.22, .30, .36)[min(i, 2)] - .06 * i / 12, .3 - .05 * i, stop=F0 + 1.8 if i < 6 else 15.9)      # down together with the glow, calmly: at 2.2 s it felt rushed
for t, m, g in ((16.3, 'C6', .19), (17.2, 'F5', .21), (18.0, 'A5', .18), (19.0, 'G5', .19), (19.7, 'D5', .20)): pluck('harp', m, t, g, .5 * np.sin(9 * t))      # single soft notes among the twinkles
harp('F3 C4 A4 F5', 20.3, .42, .32, .26)
# ---------- the star: the cymbal opens into its flare, one glockenspiel note as it comes on, one at its brightest ----------
x, r = sf.read(LIB / 'susp_hit_softmall_roll2_cresc.wav', always_2d=True); x = resample_poly(x, R, r); e = np.sqrt(np.convolve((x ** 2).mean(1), np.ones(R // 10) / (R // 10), 'same')); p = int(e.argmax()); x = x / e.max() * .1
add(x[max(0, p - int(2.6 * R)):] * np.minimum(1, np.arange(len(x) - max(0, p - int(2.6 * R))) / (1.5 * R))[:, None], C.FLARE + .1 - min(2.6, p / R), .55, .1, .4)
pluck('glock', 'C6', S + .03, .60, -.1, .6); pluck('glock', 'F6', C.FLARE + .03, .85, .1, .6); pluck('glock', 'F6', 21.9, .10, .1, .6)
# (at .2 the bells were buried, and the harp's first C6 at the glow's start was heard as the second bell: 2026-12-21)
# ---------- the hall ----------
rng = np.random.default_rng(1); L = int(2.4 * R); s = np.arange(L) / R; ir = rng.standard_normal((L, 2)) * np.exp(-s / .42)[:, None] * np.minimum(1, s / .015)[:, None]; ir = sosfilt(butter(2, [180, 5200], 'band', fs=R, output='sos'), ir, axis=0); ir /= np.sqrt((ir ** 2).sum(0))
y += np.stack([fftconvolve(wet[:, k], ir[:, k])[:n] for k in (0, 1)], 1); y = sosfilt(butter(2, 32, 'high', fs=R, output='sos'), y, axis=0)
y *= .80 / abs(y).max(); k = int(1.2 * R); y[-k:] *= np.cos(np.pi / 2 * np.linspace(0, 1, k))[:, None] ** 2
sf.write(OUT, y, R, subtype='PCM_16')
r = [round(float(np.sqrt((y[int(a * R):int((a + 1) * R)] ** 2).mean())), 3) for a in range(int(C.LENGTH))]; print('loudness per second:', ' '.join(f'{a}:{v}' for a, v in enumerate(r)), '| the song itself: 0.05 to 0.14')
