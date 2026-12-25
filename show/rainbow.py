"""LED test before the shells go on: one rainbow along all 196 LEDs, flowing all the time. LEDs only: no servo messages, the motors stay as they are.

  python rainbow.py --port /dev/ttyACM0                 on the Pi; stop with Ctrl+C, the LEDs go dark
  python rainbow.py --port /dev/ttyACM0 --still         the same frame again and again: the colours must not move or flicker

Every LED gets its own colour, so a dark LED, a wrong colour or a strip in the wrong order shows at once.
The LEDs are one chain: if everything from some point on stays dark, look at the joint or plug where the dark part starts.
--level 16: brightness of each colour (0-255). --lap 8: seconds for one lap of the rainbow. --hz 50: frames a second.
--smooth: each LED fades red > green > blue at a steady total of --total (24 = the power of level 16), dithered, for a supply at its limit.
"""
import argparse, signal, time
import serial
import leds

ap = argparse.ArgumentParser()
ap.add_argument('--port', default='/dev/ttyACM0'); ap.add_argument('--level', type=int, default=16)
ap.add_argument('--lap', type=float, default=8.0); ap.add_argument('--hz', type=float, default=50)
ap.add_argument('--smooth', action='store_true'); ap.add_argument('--total', type=float, default=24)
ap.add_argument('--still', action='store_true', help='the same frame again and again (flicker test: the colours should not move)')
o = ap.parse_args()

port = serial.Serial(o.port, 115200, timeout=0.1)
stop = False
def done(*_):
    global stop; stop = True
signal.signal(signal.SIGTERM, done); signal.signal(signal.SIGINT, done)

import math, random
def fade(h, t):
    """h 0-1: red > green > blue > red, the two lit levels always add up to t"""
    k = h % 1 * 3; i = int(k); f = k - i; c = [0.0, 0.0, 0.0]; c[i % 3] = t * (1 - f); c[(i + 1) % 3] = t * f; return c
err = [[random.random() for _ in range(3)] for _ in range(leds.NUM)]     # each lamp starts its dither at its own place, so they never step together
def dither(i, c):
    out = []
    for k in range(3):
        v = c[k] + err[i][k]; q = math.floor(v); err[i][k] = v - q; out.append(q)
    return out
t0 = time.perf_counter()
while not stop:
    a = time.perf_counter(); shift = 0 if o.still else (a - t0) / o.lap
    if o.smooth: leds.show(port, [dither(i, fade(shift + i / leds.NUM, o.total)) for i in range(leds.NUM)])
    else: leds.show(port, [leds.hsv(shift + i / leds.NUM, o.level) for i in range(leds.NUM)])
    time.sleep(max(0, 1 / o.hz - (time.perf_counter() - a)))
leds.show(port, [(0, 0, 0)] * leds.NUM); port.flush(); port.close()
