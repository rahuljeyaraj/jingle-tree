# The show

What makes the tree move, light up and play music. It is built scene by scene.

| Scene | File | What happens |
|---|---|---|
| 1. Lighting up the tree | `ceremony.py` | Amber light fills the tree from the bottom. The star comes on, flares up, and its light runs down the tree and leaves it gold and twinkling. The tree stands still. |
| 2. Head, sway, hop | `showoff.py` | The tree adds one move at a time, to a very slow Jingle Bells: it turns its head, then sways as well, then hops on top of both. It ends with a HEY, tall and bright. |
| 3. Deck the Halls | `deck.py` | The celebration: one verse, every move lands on a sung word. The light follows the dance: it climbs when the tree rises, and on the side it leans to. |
| All of it | `show.py` | Every scene, one after the other, without a break. |
| Jingle Bells (work in progress) | `jingle_score.py` | The dance to the whole song. |

## Playing a scene

The show runs on a Raspberry Pi 4. The PC only sends commands over SSH.

- **On Windows:** double-click `Play the tree.bat`. Type `1`, `2` or `3` to play a scene, `a` for the whole show, `d` to lower the tree. The PC needs Python and an SSH host called `jingletree`.
- **On the Pi:** `python jingle_dance.py --scene ceremony --music`

After a scene the tree stays up and lit for 30 minutes, or until `python jingle_dance.py --down`.
**Lower the tree before you switch the power off.** Without power the motors let go and it drops.

To check a scene without any hardware: `python jingle_dance.py --scene ceremony --dry`

## Setting up the Pi

1. Run `python show.py` on the PC: it joins the scenes' sounds into `sounds/show.wav`.
2. Copy the `.py`, `.json` and `.sh` files of this folder to `~/motion`, and the `.wav` files of `sounds` to `~/music`.
3. Make a Python environment in `~/venv` with `numpy` and Feetech's `scservo_sdk`.
4. Flash [`firmware/led-bridge`](../firmware/led-bridge) to the XIAO ESP32-S3. It carries the servos and the LEDs over one USB cable.
5. The two `.json` files hold the zero positions of **this** tree. For another tree run `python joint1.py watch` and `level`, and set `joints23-home.json` to your own servo counts first.

## Files

| File | Job |
|---|---|
| `ceremony.py`, `ceremony_sound.py` | Scene 1: its light, and its music made from the same times |
| `showoff.py`, `showoff_sound.py` | Scene 2: its moves, and its music |
| `deck.py`, `deck_sound.py` | Scene 3: its moves, and its music |
| `show.py` | Joins the scenes into one piece: one program, one sound file, one clock |
| `orchestra.py` | plays the music of the scenes from single notes of real instruments |
| `jingle_score.py`, `choreo.py` | the dance, written as a score, and the engine that turns it into motion |
| `jingle_dance.py` | the player: motors, LEDs and music together |
| `tree.py`, `joint1.py` | the three joints: geometry, limits, safety stops |
| `leds.py`, `bright.py` | the 196 LEDs, and their brightness |
| `play.py`, `play.sh`, `Play the tree.bat` | the window on the PC |
| `jingle_play.py` | plays the dance with the music coming from the PC |

`tree.py move` needs the move catalogue, which is not in this repo yet.

## Sounds

- `ceremony.wav`, `showoff.wav` and `deck.wav` in `sounds` are made by the `_sound.py` files from single notes of the [VSCO 2 Community Edition](https://github.com/sgossner/VSCO-2-CE) orchestra library (CC0). The script fetches the notes it needs, about 180 MB.
- The dance uses "Jingle Bells" by Kevin MacLeod ([incompetech.com](https://incompetech.com)), 120 bpm version, [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/). The recording is not in this repo.
