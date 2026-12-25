# Building a Jingle Tree

This is the order that worked: the frame and all the LEDs first, the shells and the star last.
The `.json` files and trims in `show/` were measured on the original tree; steps 7 and 8 make your own.

## 1. Print

Every part is in [`models/`](../models), as STEP and 3MF, already turned the way it prints.
`x4` in a name means print four. See [`models/README.md`](../models/README.md) for what each part is.

| What | Colour |
|---|---|
| The star, all the petals and the top shell | White, so the light shows through |
| Base and stem (files 25 and 5) | Brown |
| Everything else | Any colour you like |

Fits: a 0.15 mm gap a side for round pegs; the long hex of the collar needed 0.3 mm.

## 2. Set the power supplies before connecting anything

Turn the trim screw on each buck converter to **7.5 V** (servos) and **5 V** (LEDs), measuring
with a meter, *then* wire them. The LED buck must give at least 5 A: the code keeps all 196 LEDs
together under about 4 A. Never put 12 V into the servos: the servo board passes its input
straight on to them, and they are 7.4 V servos (5 to 8.4 V). Add about 2000 µF of capacitors
across the servo supply: when the tree brakes on the way down, the servos push the voltage up.

## 3. Flash the XIAO

Before the XIAO goes on the Seeed Bus Servo Driver Board, take the board's "TTL Model" jumper off and
leave the JP1/JP2 pads on the back open. Don't connect the servos yet: they get their IDs in step 6.

Plug the XIAO's USB into the PC, open [`firmware/led-bridge`](../firmware/led-bridge) in PlatformIO and upload,
or run `pio run -t upload` in that folder. If the board is not found, hold the XIAO's BOOT button
while plugging in the USB. Then plug it into the Pi. Servos go on the board's bus (D6/D7), the LED data line on D10.

## 4. Set up the PC

The show runs on the Pi; the PC only sends commands over SSH. Add this to your SSH config
(`~/.ssh/config`, on Windows `C:\Users\<you>\.ssh\config`):

```
Host jingletree
    HostName jingletree.local
    User <your user name on the Pi>
```

Then:

```
pip install numpy soundfile
python show/show.py
```

This joins the scenes' music into `show/sounds/show.wav`. Rebuilding a scene's music from single
notes is optional: the `*_sound.py` scripts fetch about 180 MB of samples and also need `scipy`.

## 5. Set up the Pi

- Flash Raspberry Pi OS Lite (64-bit) with Raspberry Pi Imager. In its settings, name the Pi `jingletree`, set a user and turn SSH on.
- For music from the Pi: install Seeed's `respeaker-2mic-v2_0` overlay for the ReSpeaker 2-Mics HAT v2.0
  (Seeed's wiki gives the commands), add `dtoverlay=respeaker-2mic-v2_0` to `/boot/firmware/config.txt`
  and reboot. `aplay -l` must list a card called `seeed2micvoicec`.
- Make a Python environment: `python3 -m venv ~/venv`, then `~/venv/bin/pip install feetech-servo-sdk pyserial numpy`.
- From the PC:
  ```
  ssh jingletree mkdir -p motion music
  scp show/*.py show/*.json show/*.sh jingletree:motion/
  scp show/sounds/*.wav jingletree:music/
  ```
- On the Pi, the commands below run in `~/motion` after `source ~/venv/bin/activate`. The XIAO shows up as `/dev/ttyACM0`; `joint1.py` and `tree.py` need `--port /dev/ttyACM0`.

## 6. Set the servo IDs

All six servos share one cable, and each acts only on messages with its own ID. New servos all answer
as ID 1. Plug in **one** servo at a time and, on the Pi, run

```
python servo_setid.py /dev/ttyACM0 4
```

with the new ID last: joint 1 (hips): 1, 2, 3; joint 2 (waist): 4, 5; head: 6. The script stops if it finds
more than one servo, saves the ID in the servo, then turns it about 45 degrees each way and back and
prints PASS: do this before the arms go on. Label each one. Seen from above, servos 1, 2 and 3 go
clockwise round joint 1. If the tree later leans the mirror way, swap two numbers in `LEGS` at the
top of `joint1.py`.

## 7. Build joint 1 and calibrate it

- Each ball sits between a servo arm's tip and its push rod. Check that the top plate is not twisted round before you go on.
- `python joint1.py watch --port /dev/ttyACM0` (motors off). Push the top plate right down, then lift it until the gap
  from the top of the base plate to the underside of the top plate is 119 mm, level. Hold it there and press Ctrl+C.
- `python joint1.py level --port /dev/ttyACM0` saves that as the middle.
- `python joint1.py test --port /dev/ttyACM0` is the first gentle move: slow and weak, up, down and a small lean all round.
- Make the holes for the 1.2 mm ball wire snug. A plate with loose holes lets the tree twist as it rises.

## 8. Add joint 2, joint 3, the LEDs and the shells

Bottom to top. Mount the LED strips (all running bottom to top) and their supports before the
shells, and test them while they are still easy to reach: `python rainbow.py --port /dev/ttyACM0`
runs a rainbow along all 196 LEDs (Ctrl+C stops it). Then set the home of joints 2 and 3: `python joints23_home.py --port /dev/ttyACM0` turns
servos 4, 5 and 6 off; stand joint 2 straight, turn the star to face the front and press Enter.
It saves their positions in `joints23-home.json`.

`python tree.py slow --port /dev/ttyACM0` then moves each joint on its own, slowly, then all three together: the place
to catch a wrong ID. Four numbers at the top of `tree.py` (`J1_TURN`, `J2_TURN`, `J3_SIGN`, and the
trims `J1_RIGHT`, `J2_RIGHT`) were measured on the original tree. If a lean or the turn goes the
wrong way on yours, change them; set the two trims to 0 to start.

## 9. Play

- On paper first: `python jingle_dance.py --scene ceremony --dry`. The scenes are `ceremony`, `showoff`, `deck` and `wish`, or `show` for all four.
- For real: `python jingle_dance.py --scene ceremony --music`. Scene 1 keeps the tree still, so it is a safe first test of all 196 LEDs.
- From the PC: `python show/play.py` (on Windows, double-click `show/Play the tree.bat`).
- Brightness, also mid-show: `python show/bright.py 20` (0 to 100).

**Lower the tree before you switch off the power** (`python jingle_dance.py --down`, or `d` in the
menu). Without power the motors let go, and a raised tree drops.
