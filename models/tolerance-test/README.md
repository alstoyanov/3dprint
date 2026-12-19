# Tolerance test

**Status:** designing · started 2026-12-19

**Source:** parametric, `model.py`

## Purpose

Measure how tight parts fit on this P2S, so new designs get the right clearances
the first time. The numbers engraved on the pegs and beside the holes are the
clearance per side in hundredths of a mm (`15` = 0.15 mm gap all round).

Holes are 10.0 mm nominal with no hole compensation, so the test shows what the
printer does unaided.

## How to use

1. `python models/tolerance-test/model.py`
2. Open `out/holes.stl` and `out/pegs.stl` in Bambu Studio, print both in one go
   in the filament you want to calibrate. Don't scale them.
3. Try each peg in its matching hole and fill in the table.
4. Put the results into the `CLEARANCE_*` values in `printkit/p2s.py`.

## Results

Fit: **won't go in** / **press** (needs force) / **snug** (by hand, stays) /
**slide** (moves freely) / **loose** (wobbles).

| Clearance | PLA | PETG |
|-----------|-----|------|
| 0.05 | | |
| 0.10 | | |
| 0.15 | | |
| 0.20 | | |
| 0.25 | | |
| 0.30 | | |

Caliper check of hole diameter (nominal 10.00): PLA ____ · PETG ____

## Print settings

| Setting | Value |
|---------|-------|
| Filament | PLA (then PETG) |
| Plate | Textured PEI |
| Process | 0.20mm Standard @BBL P2S |
| Walls / infill | 2 / 15% |
| Supports | none |
| Orientation | as modelled |

## Print log

| Date | Version | Result | Notes |
|------|---------|--------|-------|
|      |         |        |       |
