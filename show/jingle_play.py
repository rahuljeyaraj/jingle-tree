"""Plays Jingle Bells on this PC's speakers and makes the tree dance to it. THE TREE MOVES, FAST, for 1 min 45 s.

  python jingle_play.py            (needs sounddevice and numpy; the Pi on, reachable as "ssh jingletree")
  python jingle_play.py --sound    only 5 s of music, the tree stays still

Starts jingle_dance.py on the Pi, measures the difference between the two clocks (ping-pong over ssh), starts the music, and
tells the Pi the moment the first note is heard. Ctrl+C stops the music and the tree parks itself.
"""
import argparse, subprocess, sys, threading, time, wave
from pathlib import Path
import numpy as np
import sounddevice as sd

ap = argparse.ArgumentParser(); ap.add_argument('--sound', action='store_true'); ap.add_argument('--size', type=float, default=1.0)
ap.add_argument('--wav', default=str(Path(__file__).resolve().parent / 'sounds' / 'jingle_bells_120.wav'))
o = ap.parse_args(); clock = time.perf_counter
w = wave.open(o.wav); RATE = w.getframerate(); song = np.frombuffer(w.readframes(w.getnframes()), np.int16).reshape(-1, w.getnchannels())
LEAD_IN = int(1.5 * RATE)                                # silence first, so START reaches the Pi in time
wasapi = next(a for a in sd.query_hostapis() if 'WASAPI' in a['name']); dev = wasapi['default_output_device']
print('Speakers:', sd.query_devices(dev)['name'], flush=True)

pos, heard, end = -LEAD_IN, [], threading.Event()
def fill(out, n, t, status):
    global pos
    heard.append(clock() + (t.outputBufferDacTime - t.currentTime) - pos / RATE)     # when song sample 0 is (or was) heard
    out[:] = 0; a, b = max(pos, 0), min(pos + n, stop_at)
    if b > a: out[a - pos:b - pos] = song[a:b]
    pos += n
    if pos >= stop_at: end.set()
stop_at = 5 * RATE if o.sound else len(song)
def music(): return sd.OutputStream(samplerate=RATE, device=dev, channels=2, dtype='int16', callback=fill, extra_settings=sd.WasapiSettings(auto_convert=True))

if o.sound:
    with music(): end.wait(20); time.sleep(.3)
    print(f'played; start time steady within {1000 * np.ptp(heard[5:]):.0f} ms'); sys.exit()

pi = subprocess.Popen(['ssh', 'jingletree', f'cd ~/motion && exec ~/venv/bin/python jingle_dance.py --size {o.size}'], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, bufsize=0)
def send(s): pi.stdin.write((s + '\n').encode())
def line(): return pi.stdout.readline().decode(errors='replace').rstrip()
while True:
    x = line()
    if x: print(x, flush=True)
    if x == 'READY': break
    if pi.poll() is not None: sys.exit('the Pi program ended')
best = (9, 0)
for _ in range(40):
    a = clock(); send('PING'); x = line(); b = clock()
    if x.startswith('PONG'): best = min(best, (b - a, float(x.split()[1]) - (a + b) / 2))
    time.sleep(.02)
print(f'clocks matched, reply in {1000 * best[0]:.1f} ms', flush=True)
with music() as s:
    while len(heard) < 8: time.sleep(.01)
    send(f'START {np.median(heard) + best[1]:.6f}')
    while True:
        x = line()
        if not x and pi.poll() is not None: break
        if x: print(x, flush=True)
        if x.startswith('STOPPED'): s.stop()
print(f'music start time steady within {1000 * np.ptp(heard[5:]):.0f} ms')
