# All-in-one enclosure (Pi 4 + camera + window hood)

One box holds both the Raspberry Pi 4 and the camera. The camera sits behind
the front wall and looks out through a screw-on hood whose foam rim rests on
the window glass to block reflections from the room. A GoPro-style mount
plate under the box clips onto a standard GoPro suction-cup mount (on the
glass) or a GoPro tabletop stand (on the sill). The camera and Pi are a few
centimetres apart, so the short ribbon cable that came with the camera is
enough.

Outside size: about 75 × 53 × 116 mm, plus the hood (12 to 40 mm).

## Lenses and hoods

The kit uses three lenses from the Arducam 10-lens M12 set (labelled by
horizontal field of view on a 1/4" sensor like the OV5647). Each gives a view
about 1 m wide at its distance, so a chickadee comes out around 290 px across
in the full-resolution frame (the ID model looks at 224 px).

| Feeder distance | Lens | View width there | Hood |
|---|---|---|---|
| Under 5 ft | 60° | 0.7 m at 2 ft, 1.8 m at 5 ft | `hood_60deg.stl` (short, so the wide lens doesn't see it) |
| About 10 ft | 20° | 1.1 m | `hood_20deg.stl` |
| About 20 ft | 10° | 1.1 m | `hood_10deg.stl` (longest, best at blocking reflections) |

Between those distances, pick the narrower lens if the feeder still fits with
room around it.

![assembly sections](assembly_sections.png)

| Part | Print orientation | Notes |
|---|---|---|
| `shell.stl` | Top plate on the bed (as exported) | Walls, vents, camera ribs, USB-C and SD-card notches |
| `base.stl` | Flat side down | Pi standoffs, mount bosses |
| `hood_60deg/20deg/10deg.stl` | Rim on the bed | 45° skirt into the mounting flange, so no supports needed. Print all three |
| `mount.stl` | Plate down, prongs up | Test the prong fit on your suction mount first |

All parts print **without supports**. Outside edges are softened: 3.5 mm rounded vertical corners and 1 mm (0.8 mm on thin plates) 45° chamfers on top and bottom edges, set by `CORNER_R` and `EDGE_CHAMFER`. Use black PETG or ASA: black keeps stray
light out of the hood, and PLA can soften in a sunny window. 0.2 mm layers,
4 walls, 25 to 30% infill.

## Before printing: measure the camera board

Set these at the top of `make_housing.py`, then run `python make_housing.py`:

| Setting | What to measure | Default |
|---|---|---|
| `CAM_HOLE_DX`, `CAM_HOLE_DY` | Camera mounting hole spacing, centre to centre | 29 × 29 mm |
| `CAM_HOLDER_H` | Board surface to the front face of the lens holder / IR-cut module | 11 mm |
| `LDR_HOLE` | Only if the day/night light sensor is on the front of the main board | none |

The Pi 4 dimensions come from the official mechanical drawing (holes 58 × 49 mm,
USB-C 11.2 mm from the SD-card end).

## Hardware

| Screw | Qty | Where |
|---|---|---|
| M2 × 6 mm self-tapping | 4 | Camera board onto the ribs |
| M2.5 × 6 mm self-tapping | 7 | Pi onto the base (4), hood onto the front (3) |
| M2.5 × 8 mm self-tapping | 8 | Base into the shell from below (4), mount plate into the base (4) |

Also: a GoPro-compatible suction-cup mount, foam weatherstrip (about 6 mm
wide) for the hood rim, and a small stick-on heatsink for the Pi's main chip.

## Assembly order

1. Unscrew the IR LED boards from the camera and swap in the lens for her feeder distance.
2. Plug the ribbon cable into the camera (contacts toward the camera board).
3. Screw the camera to the ribs inside the shell, lens through the front hole,
   **ribbon connector at the top**. The picture will then be upside down; tick
   "Picture is upside down" in Settings.
4. Stick the heatsink on the Pi's main chip, then screw the Pi onto the base
   (SD-card end toward the back notch).
5. Plug the ribbon into the Pi's CAMERA connector (contacts toward the HDMI ports).
6. Lower the shell onto the base and screw it together from below.
7. Screw the mount plate under the base and the matching hood onto the front, then
   stick the foam on the hood rim.

## Fit check (done in software, not on a real print)

`make_housing.py` was checked against dummy models of the Pi 4 (board, USB and
Ethernet block, USB-C, SD card, a 10 mm heatsink) and the camera (36 mm board,
lens holder, connector): no collisions, notches line up with the USB-C and SD
card, the lens sightline through the hood is clear, and the screw holes line up
between parts. Print the shell first and test-fit the real boards before
printing the rest.
