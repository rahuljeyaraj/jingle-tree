# Fusion model scripts

These Python scripts build the whole Jingle Tree in Autodesk Fusion, part by part, with a real timeline: user parameters, sketches, extrudes, revolves, lofts and cuts.
Each part's sizes are user parameters (**Modify > Change Parameters**) that you can change afterwards.

See the finished model in your browser: [Jingle Tree in the Fusion viewer](https://a360.co/4AIcvo6).
The print files that came out of it are one folder up, in [models/](../README.md).

## What is here

| File | What it does |
|---|---|
| `parts/pNN_*.py` | One script per printed part. Each makes a component named after its file number (`14 layer 1 petal`), its user parameters (prefixed per part, such as `p1_`), its features in one timeline group, a STEP file and a picture in `out/`, then saves a new version of the design. Run one again and it replaces its own component. |
| `jt.py` | Helpers the parts share: parameters, sketches, extrude, revolve, loft, cut, pictures, STEP export. Lengths are in mm. |
| `stand.py` | The servo stand that parts 7 and 10 join onto. |
| `geo/*.json` | Exact outlines and loft slices for the shapes that are not plain sketches (petals, top shell, star, struts, cut-outs), and `placements.json`: where every part sits in the tree. |
| `assemble.py` | Places every part in the tree and adds the copies (3 arms, 3 rods, 6 inserts, 8 + 8 + 6 strip supports, 4 + 4 petals, 2 brackets, 3 struts), as one timeline snapshot. Saves. |
| `appearance.py` | Colours each part. Does not save. |
| `explode.py` | Frames of the exploding view into `out/explode/`. Puts every part back; does not save. |
| `layout.py` | One of each part lying flat, grouped by tier, into `out/layout/`. Puts everything back; does not save. |
| `label_tiers.py` | Runs on your computer, not in Fusion: adds the tier titles and part names to the layout picture (`--names`). Needs Pillow and numpy; uses Windows' Segoe UI font. |
| `build123d-export/` | How the `geo/` files were made, from the original build123d models. See below. |

There is no part 8 (a ring the tree no longer needs). `p21b_strut45.py` is one of the three layer 1 struts as the assembly places it; for printing, all three are part 21.

## Build the tree in Fusion

1. Install and start [Fusion Script Runner](../../tools/fusion-script-runner/README.md).
2. In Fusion, make a new design (with design history on) and save it once into a project: each part script saves a new version.
3. Run the part scripts in number order, then the assembly and the colours:

```
python tools/fusion-script-runner/send.py models/fusion/parts/p01_arm.py
python tools/fusion-script-runner/send.py models/fusion/parts/p02_rod.py
...
python tools/fusion-script-runner/send.py models/fusion/parts/p25_round_base.py
python tools/fusion-script-runner/send.py models/fusion/assemble.py
python tools/fusion-script-runner/send.py models/fusion/appearance.py
```

Each prints the mass in PLA (1.24 g/cm3) and the size of each body, so you can check a part before the next.
`out/` (STEP files and pictures) is not kept in git.

## build123d-export

The tree was first modelled in [build123d](https://github.com/gumyr/build123d). These scripts read those models and wrote what Fusion needs:

| Script | Writes |
|---|---|
| `geo.py` | exact 2D outlines (lines, arcs, circles, splines) for `jt.draw` |
| `petal_sections.py 1` or `2` | `geo/petal1.json`, `geo/petal2.json`: a petal's level slices and its tab |
| `shell3_sections.py` | `geo/shell3.json`: the top shell's outside and inside slices |
| `star_sections.py` | `geo/star.json`: the star's sizes and its cap's slices |
| `placements.py` | `geo/placements.json`: each part's place in the assembled tree |
| `servo_place.py` | `geo/servos.json`: where the six servos sit |
| `ref.py`, `compare.py` | a build123d part as STEP, and a check that a Fusion part matches it (volume, size, the pieces in one and not the other) |

They need build123d and the build123d sources, which are not in this repository, so they are here to show how the data was made.
You do not need them to build the tree: their output is already in `geo/`.
