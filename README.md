# Jingle Tree

A Christmas tree that dances and glows.

<p align="center">
  <img src="https://github.com/rahuljeyaraj/jingle-tree/releases/download/media/jingle-tree.gif" width="270" alt="The Jingle Tree lights up from the bottom, then dances to Deck the Halls and bows in changing colours">
</p>

Jingle Tree is a 62 cm, 3D-printed tree in three layers. Six serial bus servos inside
make it hop, lean, sway and turn its head, and 196 LEDs light it from the inside. It
plays a short show of four scenes, each one a carol, with every move landing on a sung
word. It has no face: it tells everything through movement and light.

## What it does

- **Scene 1, lighting up:** amber light climbs the tree, the star flares up, and gold
  light runs down and leaves it twinkling.
- **Scene 2, head, sway, hop:** one move at a time, to a very slow Jingle Bells, ending in a HEY.
- **Scene 3, Deck the Halls:** every line its own move; the light follows the dance.
- **Scene 4, We Wish You a Merry Christmas:** each part of the tree gets a beat of its own, then a deep bow.
- **Extras:** a listening mode where the lights follow any music in the room (the tree stays still),
  a puppet mode where two webcams watch you dance and the tree copies you, and short demos of each joint.

## How it works

| Part | What it does |
|---|---|
| Joint 1 (hips): 3 servos and 3 push rods | lifts the whole tree up to 8 cm, and leans it about 10° any way |
| Joint 2 (waist): 2 servos | leans the top two layers |
| Joint 3 (head): 1 servo | turns the top layer and the star |
| 196 WS2812B LEDs | strips along the folds of each layer, behind white printed shells, each LED set on its own |
| Raspberry Pi 4 | runs the show and plays the music |
| Seeed XIAO ESP32-S3 on a Seeed Bus Servo Driver Board | one USB cable from the Pi carries the servo bus and the LED data |

Each scene is written like a music score: moves and light changes sit on the beats and
words of the song, and the same times build the music, so sound, motion and light stay together.

## Parts

- 6 × Feetech STS3215 (ST3215) 7.4 V serial bus servos
- Raspberry Pi 4, with Seeed ReSpeaker 2-Mics Pi HAT v2.0 and a small speaker for the music
- Seeed Studio XIAO ESP32-S3 (Sense) and Seeed Bus Servo Driver Board for XIAO
- WS2812B LED strip, 60 LEDs/m, 5 V (one 5 m roll)
- 12 V power adapter and two adjustable buck converters: 7.5 V for the servos, 5 V for the LEDs
- 2000 µF of capacitors on the servo supply, against voltage spikes when the tree brakes
- PLA for the frame, white ABS and PLA for the shells, 2 mm and 1.2 mm wire for pins, M3 bolts and nuts
- Optional: two USB webcams for the puppet and listening modes

## What is here

| Folder | What it holds |
|---|---|
| [`models/`](models) | every printed part, as STEP and 3MF, turned the way it prints |
| [`show/`](show) | the program that moves, lights and plays the tree, scene by scene |
| [`firmware/led-bridge/`](firmware/led-bridge) | firmware for the XIAO: servos and LEDs over one USB cable |
| [`docs/BUILD.md`](docs/BUILD.md) | how to print, wire, set up and calibrate your own |

## Try it without a tree

The scenes can be checked on any computer, with no hardware:

```
cd show
pip install numpy
python jingle_dance.py --scene ceremony --dry
```

`--dry` runs the whole scene against the joint limits and the LED power budget, and moves nothing.

## Known issues

- **The tree turns a little as it rises.** When joint 1 lifts the tree from its lowest
  position to the middle, everything above it turns by roughly 20° (judged by eye), and
  turns back on the way down. The likely cause is play in the hinges and ball joints of
  the three push rods. Snug holes for the ball wire help; it has caused no trouble in use.
- **The servos are not smooth at very low speed.** Slow moves are sent with a speed for every goal to hide this.
- Positions in the two `.json` files and the trims at the top of `show/tree.py` were measured on this tree. Yours will need its own, see [docs/BUILD.md](docs/BUILD.md).

## Credits

- Ball joint sizes: [ball joint design on MakerWorld](https://makerworld.com/en/models/3491551). The rods are drawn new around those sizes.
- Music: built from single notes of the [VSCO 2 Community Edition](https://github.com/sgossner/VSCO-2-CE) orchestra library (CC0). The carols are traditional; Jingle Bells is by James Lord Pierpont (1857).
- The separate Jingle Bells dance (`show/jingle_play.py`) uses "Jingle Bells" by Kevin MacLeod ([incompetech.com](https://incompetech.com)), [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/). The recording is not in this repo.
- Puppet mode uses Google's MoveNet Lightning model (Apache 2.0), not in this repo.

## License

[MIT](LICENSE): code, firmware and print files. Third-party parts keep their own licences (see Credits).
