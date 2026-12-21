"""Sets how bright the tree's LEDs are, for every program that uses leds.py. Works while the tree dances, and stays until it is changed.

  python bright.py 20     20 % of the light (0-100): dark room, filming
  python bright.py 100    full
  python bright.py        shows the setting

Run it on the PC (it goes to the Pi over ssh) or on the Pi.
"""
import socket, subprocess, sys
import leds

HERE = socket.gethostname() == 'jingletree'
def pi(cmd): return subprocess.run(['ssh', '-o', 'ConnectTimeout=8', 'jingletree', cmd], check=True, capture_output=True, text=True).stdout

if len(sys.argv) > 1:
    try: x = float(sys.argv[1].rstrip('%'))
    except ValueError: x = -1
    if not 0 <= x <= 100: sys.exit('Give a number from 0 to 100')
    if HERE: leds.BRIGHT_FILE.write_text(f'{x:g}\n')
    else: pi(f'echo {x:g} > ~/motion/brightness.txt')
now = f'{100 * leds.bright():g}' if HERE else pi('cat ~/motion/brightness.txt 2>/dev/null || echo 100').strip()
print(f'LED brightness: {now} %')
