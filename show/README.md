# The show

What makes the tree move, light up and play music. It is built scene by scene.

| Scene | File | What happens |
|---|---|---|
| 1. Lighting up the tree | `ceremony.py` | Amber light fills the tree from the bottom. The star comes on, flares up, and its light runs down the tree and leaves it gold and twinkling. The tree stands still. |
| 2. Head, sway, hop | `showoff.py` | The tree adds one move at a time, to a very slow Jingle Bells: it turns its head, then sways as well, then hops on top of both. It ends with a HEY, tall and bright. |
| 3. Deck the Halls | `deck.py` | The celebration: one verse, every move lands on a sung word. The light follows the dance: it climbs when the tree rises, and on the side it leans to. |
| 4. We Wish You a Merry Christmas | `wish.py` | The first line of the carol. Each part of the tree gets a beat of its own; it bows deep to the people, then climbs up like stairs on "happy new year". |
| All of it | `show.py` | All four scenes, one after the other, without a break (about 110 s). |
| Jingle Bells (work in progress) | `jingle_score.py` | The dance to the whole song. |

## Playing a scene

The show runs on a Raspberry Pi 4. The PC only sends commands over SSH.

- **On Windows:** double-click `Play the tree.bat`. Type `1` to `4` to play a scene, `a` for the whole show, `h`, `w`, `t`, `r` or `j` for the joint demos, `d` to lower the tree. The PC needs Python and an SSH host called `jingletree`.
- **On the Pi:** `python jingle_dance.py --scene ceremony --music`

After a scene the tree stays up and lit for 30 minutes, or until `python jingle_dance.py --down`.
**Lower the tree before you switch the power off.** Without power the motors let go and it drops.

To check a scene without any hardware: `python jingle_dance.py --scene ceremony --dry`

Brightness, also while it plays: `python bright.py 20` (0 to 100), from the PC or the Pi.

## Extras

| What | File | How |
|---|---|---|
| Joint demos, for filming | `demos.py`, `demo_*.py` | `python jingle_dance.py --scene demo_hips --music` (also `demo_waist`, `demo_head`, `demo_rise`, `demo_all`). Run `python demos.py` first: it writes their silent sound files. |
| The tree listens | `listen.py` | The lights follow any music in the room, heard through a USB webcam's microphone. **The tree does not move.** `python listen.py`, or `--wav x.wav` on any computer. |
| Puppet | `puppet.py`, `stereo.py` | Two webcams watch you dance and the tree copies you in 3D: legs and hips drive joint 1, the body joint 2, the head the star, the hands the lights. Calibrate the cameras with `stereo.py` and the printed board `calib/board.pdf`. `python puppet.py --view` moves nothing; `--leds`, then `--move`. Needs `opencv`, `ai-edge-litert` and Google's MoveNet Lightning model (not in this repo). |

## Setting up the Pi

The full guide, with wiring and calibration, is in [docs/BUILD.md](../docs/BUILD.md). In short:


1. Run `python show.py` on the PC: it joins the scenes' sounds into `sounds/show.wav`.
2. Copy the `.py`, `.json` and `.sh` files of this folder to `~/motion`, and the `.wav` files of `sounds` to `~/music`.
3. Make a Python environment in `~/venv` with `numpy` and Feetech's `scservo_sdk`.
4. Flash [`firmware/led-bridge`](../firmware/led-bridge) to the XIAO ESP32-S3. It carries the servos and the LEDs over one USB cable.
5. The two `.json` files hold the zero positions of **this** tree. For another tree run `python joint1.py watch` and `level`, and `python joints23_home.py` for `joints23-home.json`.

## Files

| File | Job |
|---|---|
| `ceremony.py`, `ceremony_sound.py` | Scene 1: its light, and its music made from the same times |
| `showoff.py`, `showoff_sound.py` | Scene 2: its moves, and its music |
| `deck.py`, `deck_sound.py` | Scene 3: its moves, and its music |
| `wish.py`, `wish_sound.py` | Scene 4: its moves, and its music |
| `show.py` | Joins the scenes into one piece: one program, one sound file, one clock |
| `orchestra.py` | plays the music of the scenes from single notes of real instruments |
| `jingle_score.py`, `choreo.py` | the dance, written as a score, and the engine that turns it into motion |
| `jingle_dance.py` | the player: motors, LEDs and music together |
| `tree.py`, `joint1.py` | the three joints: geometry, limits, safety stops |
| `servo_setid.py` | gives a new servo its ID (one servo on the bus at a time), then tests it |
| `joints23_home.py` | saves the home of the waist and head (`joints23-home.json`): motors 4, 5, 6 off, you set the pose by hand |
| `leds.py`, `bright.py` | the 196 LEDs, and their brightness |
| `rainbow.py` | LED test before the shells: a rainbow flowing along all 196 LEDs; the motors stay as they are |
| `play.py`, `play.sh`, `Play the tree.bat` | the window on the PC |
| `jingle_play.py` | plays the dance with the music coming from the PC |

`tree.py move` needs the move catalogue, which is not in this repo yet.

## Sounds

- `ceremony.wav`, `showoff.wav`, `deck.wav` and `wish.wav` in `sounds` are made by the `_sound.py` files from single notes of the [VSCO 2 Community Edition](https://github.com/sgossner/VSCO-2-CE) orchestra library (CC0). The script fetches the notes it needs, about 180 MB.
- The dance uses "Jingle Bells" by Kevin MacLeod ([incompetech.com](https://incompetech.com)), 120 bpm version, [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/). The recording is not in this repo.
