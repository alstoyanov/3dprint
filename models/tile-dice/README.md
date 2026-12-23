# Tile dice

**Status:** ready to print with the tested 24.4 mm fit · started 2026-12-20
<!-- idea → designing → test print → done -->

**Source:** parametric, `model.py`

## Purpose

A six-sided die whose faces are small square ceramic mosaic tiles. The printed part is
a cube with large 45° chamfers instead of square edges and a pocket on each face. One
tile is pressed into each pocket. Little plastic shows: a 1 mm ledge around each tile and
the sloped strips along the edges.

## Requirements and measurements

| What | Value |
|------|-------|
| Tile | square, press-fits a 24.4 mm opening; 5 mm thick, slightly rounded corners |
| Pocket | 24.4 × 24.4 mm, 3.5 mm deep; side pockets 0.2 mm taller |
| Tile stands out of the plastic | 1.5 mm |
| Printed part | 32.8 mm, edges chamfered 3.2 mm |
| Finished die, across the tiles | 35.8 mm |

The side pockets' ceilings print on supports and sag slightly, so they are raised by
one 0.2 mm layer. The tiles there are gripped from left and right. The bottom pocket
has a 0.3 mm chamfer at its mouth against elephant's foot.

## Design decisions

- 2026-12-21: this shape and the 3.5 mm depth were picked over a square cube with a
  wide border, a version with 1.5 mm pockets, and 4.0 and 4.5 mm pockets. The other
  versions were removed.

## Fit test

`fit_test.py` makes six frames, 24.2 to 25.2 mm in 0.2 mm steps: the rim of one die
face without the floor, 3.5 mm deep. The number on the tab is the pocket width.
Print `out/tile-fit-test.gcode.3mf` (19m 12s, 26m 14s with startup, 8.8 g, no
supports) and try all six tiles, each turned both ways. The best size goes into
`POCKET` in `model.py`.

| Pocket width | Result |
|--------------|--------|
| 25.5 mm | too wide (2026-12-21) |
| 24.4 mm | **very tight, fits the tiles perfectly** (2026-12-21); used in `model.py` |

## Assembly

1. Remove the supports from the bottom pocket and the four side pockets. The surfaces
   they touched are a little rough, but the tiles cover them. Scrape off leftover bits
   so the tiles sit flat.
2. For a numbered die, paint the pips on the tiles first, with opposite faces adding
   up to 7.
3. Test one tile in a side pocket and one in the bottom pocket before pressing them all
   in: a tile pressed fully in is hard to get out again.
4. Press the tiles in evenly, flat against the pocket floor. Glue is optional; use a
   drop of epoxy or gel superglue on any tile that is loose or works loose.

## Print settings

| Setting | Value |
|---------|-------|
| Filament | Bambu PLA Basic |
| Plate | Textured PEI |
| Process | 0.20mm Standard @BBL P2S |
| Walls / infill | preset defaults |
| Supports | tree (auto), with "remove small overhangs" off: the pocket ceilings span 24.4 mm, over the 20 mm clean-bridge limit |
| Orientation | as modelled, one pocket facing the plate |
| Time / weight | 35m 10s print (42m 12s with startup), 13.2 g |

The part stands on the 1 mm wide walls of its bottom pocket, about 70 mm² of contact
with the plate. If it comes loose, add a brim in Bambu Studio.

## Print log

| Date | Version | Result | Notes |
|------|---------|--------|-------|
| 2026-12-21 | fit test, 24.2–25.2 mm frames | good | 24.4 is very tight and fits the tiles perfectly |
