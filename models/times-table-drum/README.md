# Times-table drum

**Status:** ready for the click test print · started 2026-12-26
<!-- idea → designing → test print → done -->

**Source:** parametric, `model.py`; `preview.py` puts the parts together, checks all 100 sums
and draws `out/top.png` and `out/slices.png`

## Purpose

A mechanical times table for the kids (4 and 7), 1–10 × 1–10. Turn the orange roller to one
number and the white roller to the other; the answer appears in the window. No carries, so
every position shows a right answer.

- **7-year-old:** 3 × 7 and 7 × 3 show the same 21 in different places. Quiz: put the loose
  cover in the window, dial a sum, say the answer, lift the cover.
- **4-year-old:** clicks, turning gears, and orange answers to hunt for (tables 2, 5 and 10).

## How it works

- **Drum:** ten number strips, one per table, on a core. The orange roller turns it.
- **Sleeve:** a black tube round the drum with ten holes in a spiral, one per column. The
  white roller turns it, and only the hole of the dialled column is at the window.
- **Gears:** four equal gears with 20 teeth, so roller and drum turn 1:1. They show through
  the lid.
- **Clicks:** two flat springs press a round nose into a ten-wave ring on drum and sleeve.

Turn the top of a roller towards you for the next number. The rollers go round without a
stop: after 10 comes 1.

## Requirements and measurements

| What | Specification | Built |
|------|---------------|-------|
| Size | about 140 × 110 × 45 mm | 174 × 95 × 51 mm, rollers stick out 9 mm more |
| Numbers in the window | 7–8 mm | 6.8 mm |
| Gear backlash | 0.2–0.3 mm | 0.3 mm |
| Gears | 5 | 4, plus 2 click rings |

## Design decisions

- 2026-12-26, changes to the user's specification:
  - A **turning sleeve instead of a sliding shutter**. A straight shutter with one hole must
    cover nine columns on either side of it, so it would need about 250 mm. The specification
    allows a turning mask as well. It needs no rack.
  - **Wider than 140 mm:** ten columns of 12.5 mm are 125 mm, plus gears and click rings.
  - The quiz cover is a **loose bar** that drops into the window instead of a sliding tab, so
    the lid prints flat on its face.
  - Numbers are **separate flat strips**: black digits need one filament change per plate.
- The click springs bend sideways to their layers and can be replaced (PETG lasts longer).
- Colours: case and sleeve black, side A orange, side B white.

## Click test first

Print `out/plate-click-test.gcode.3mf` (56 min): a spring, the end of the drum, a corner of the
case, a pin and a piece of number strip. Put the spring in its pocket, hold the drum end
in place (gear against the wall) and press the pin in from outside. Then slide the strip into
a groove.

| Result | Change in `model.py` |
|--------|----------------------|
| Click too weak | `PRELOAD` 0.5 → 1.0 |
| Too hard for the 4-year-old | `PRELOAD` 0.5 → 0.2 |
| Pin falls out / won't go in | `CLEARANCE_PRESS` in `printkit/p2s.py` 0.10 → 0.05 / 0.15 (used by other models too) |
| Strip won't slide in | `STRIP_GAP` 0.1 → 0.15 |

Rebuild with `python models/times-table-drum/model.py --slice`.

## Assembly

1. **Drum:** hold it with the gear on the left. Slide the strips in from the right, numbers
   upright. Table 1 goes anywhere; table 2 goes in the groove **below** it (nearer to you),
   then 3 below that, and so on.
2. **Rollers:** orange with the gear on the left, white with the gear on the right. Slide the
   tiles in from the inner end, upright. Tile 2 goes **above** tile 1 (away from you), then 3
   above that. A small drop of glue under each tile keeps it from sliding out.
3. Press both springs into their pockets on the floor, block towards the front.
4. Slide the sleeve over the drum, put both into the case at the back, orange gear on the left.
   Hold them down against the springs and press the pins in from outside: short left, long right.
5. Turn the drum until table 1 is on top and the sleeve until the **leftmost** hole is on top.
6. Lower each roller in with its **1 on top**, the stub into the slot of the middle post, and
   press in a short pin from the side. If a number is off by some positions, take the roller
   out and put it back in a few teeth further.
7. Press the lid on until it clicks. Try 1 × 1, 3 × 7 and 10 × 10.

The tiles and pins are small parts: not for children under 3, and glue the pins if they
come loose.

## Print settings

| Setting | Value |
|---------|-------|
| Filament | Bambu PLA Basic, colours below |
| Plate | Textured PEI |
| Process | 0.20mm Standard @BBL P2S |
| Walls / infill | preset defaults |
| Supports | **none**. The overhang warnings are chamfer steps, short bridges and the engraving in the lid's face |
| Orientation | as modelled: turning parts standing on their gear, lid face down |

| File in `out/` | Colour | Time (with startup) | Weight |
|------|------|------|--------|
| `plate-click-test.gcode.3mf` | any | 49m (56m) | 25 g |
| `base.gcode.3mf` | black | 2h 16m (2h 23m) | 108 g |
| `sleeve.gcode.3mf` | black | 1h 9m (1h 16m) | 45 g |
| `plate-small-parts.gcode.3mf` | black | 27m (34m) | 10 g |
| `drum.gcode.3mf` | orange | 2h 4m (2h 11m) | 45 g |
| `roller-a.gcode.3mf` | orange | 1h 5m (1h 12m) | 32 g |
| `roller-b.gcode.3mf` | white | 1h 5m (1h 12m) | 32 g |
| `lid.gcode.3mf` | filament 1 white, 2 black from z 0.8 | 47m (54m) | 25 g |
| `plate-numbers-orange.gcode.3mf` | filament 1 black, 2 orange from z 1.4 | 29m (36m) | 10 g |
| `plate-numbers-white.gcode.3mf` | filament 1 black, 2 white from z 1.4 | 53m (1h) | 18 g |

The three two-colour files change filament once, through the AMS. Check on the printer that
filaments 1 and 2 are matched to the right slots.

## Print log

| Date | Version | Result | Notes |
|------|---------|--------|-------|
|      |         |        |       |
