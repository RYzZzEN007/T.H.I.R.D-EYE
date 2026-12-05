# T.H.I.R.D. Eye enclosures, parametric source

Two scripts regenerate all five printed parts into `./stl`. Both were verified to
reproduce the shipped STLs byte for byte.

```
pip install cadquery numpy matplotlib
python3 ceiling.py     # A1 ceiling shell, A2 ceiling lid
python3 revf.py        # B1 demo box, B2 demo door, C1 nameplate
python3 overhang.py stl    # support audit
python3 renderf.py         # renders into ./stl
```

`tilogo.py` parses `thapar_logo.svg` into CadQuery polygons. It is imported by
both build scripts, not run directly.

## The five parts

| file | part | size mm | PLA |
|---|---|---|---|
| A1_ceiling_shell.stl | ceiling unit body | 124 x 182 x 48 | 192 g |
| A2_ceiling_lid.stl | ceiling unit lid, keyhole mount | 124 x 182 x 8 | 115 g |
| B1_demo_box.stl | lock box, 130 x 100 x 70 standing | 144 x 100 x 74 | 154 g |
| B2_demo_door.stl | lock box door | 144 x 100 x 10 | 61 g |
| C1_nameplate.stl | removable nameplate | 150 x 116 x 4 | 59 g |

469 cm3, about 581 g total, plus roughly 3.5 g of support.

## Printing

0.2 mm layers, **5 perimeters**, 15 % gyroid, 5 mm brim on A1. Print every part in
the orientation it is exported in and do not let the slicer auto rotate anything.

Five perimeters matters more than the infill number. Walls are 2.0 mm, so at 5
perimeters on a 0.4 mm nozzle they come out fully solid. At 3 they get a hollow
core and the box goes noticeably flimsy.

Supports on B1 only, touching buildplate. Four of the five parts need none. B1's
two hinge lugs cantilever 14 mm past the wall but are only 7.6 mm thick, and a 45
degree chamfer cannot cover a cantilever longer than its own thickness, so those
two small towers are unavoidable.

Everything else that `overhang.py` flags is engraved lettering bridging 1 to 3 mm
letter strokes, slot roofs under 21 mm, or hexagon tops in the side walls.

## Build time assertions

`revf.py` checks two things that were both wrong at some point and that no render
would have revealed:

- the door's lowest point after laying it flat is exactly z = 0. It was once
  floating 2 mm above the bed on its hinge knuckle, which would have meant a
  support raft under the whole door.
- the door knuckle's swept radius from the hinge axis (5.52 mm) is smaller than the
  box's front left corner radius (7.01 mm), so the door cannot grind into the
  corner as it opens.

It also prints the hinge bores found on both parts so they can be eyeballed as
collinear, and the strike bore against the solenoid bolt axis.

## Lock geometry

Hinge axis x = -72, z = 69.7, running along y. One 3 mm rod or M3 x 110 screw
passes through both box lugs and the door knuckle.

Bolt axis x = 38, y = -8, travelling along +z into a 7 mm hole through a 28 mm
boss on the door's inner face.

The solenoid lies in a U channel that is open at the top and does not trap it along
its length. Slide it until the retracted bolt tip sits about 2 mm short of the
strike boss, then zip tie it through the slots. The channel is 36 mm clear, so any
body from 20 to 34 mm wide fits and the exact length does not matter.

**The solenoid is fail secure: the bolt is out whenever power is off.** You cannot
push the door shut while it is locked. Tap unlock, close the door, let it re-lock.
The firmware holds for 5 s for exactly this.

See `../docs/` and the build sheet for wiring and assembly.
