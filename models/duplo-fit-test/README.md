# Duplo fit test

**Status:** done · started 2026-12-19 · result: `00` (CLUTCH = 0.00)

**Source:** parametric, `model.py` using `printkit/duplo.py`

## Purpose

Find how tightly a printed base should grip Duplo studs. Five 2x2 bases, each with
a different gap between the studs and the base's walls and centre tube. The number on
top is that gap in hundredths of a mm: `00` is tightest, `40` loosest.

## How to use

1. Print `out/duplo-fit-test.gcode.3mf` (Textured PEI, Bambu PLA Basic, ~41 min, ~20 g).
2. Press each base onto a real Duplo brick and pull it off again.
3. Pick the one that feels most like a real Duplo brick: goes on with a push,
   stays on when you lift the brick by it, comes off without a fight.
4. Tell Claude the number. It goes into `CLUTCH` in `printkit/duplo.py`, and pieces
   like `duplo-knight` are rebuilt with it.

If `00` is still loose or `40` still too tight, say so and the range gets shifted.

## Results

| Label | Gap | Fit (won't go on / tight / good / loose / falls off) |
|-------|-----|------------------------------------------------------|
| 00 | 0.00 mm | good (Bambu PLA Basic) |
| 10 | 0.10 mm | loose |
| 20 | 0.20 mm | loose |
| 30 | 0.30 mm | loose |
| 40 | 0.40 mm | loose |

## Print settings

| Setting | Value |
|---------|-------|
| Filament | Bambu PLA Basic |
| Plate | Textured PEI (bed 55 °C) |
| Process | 0.20mm Standard @BBL P2S |
| Supports | none; the cavity roof prints as a bridge |
| Orientation | as modelled, cavity down |

## Print log

| Date | Version | Result | Notes |
|------|---------|--------|-------|
| 2026-12-20 | 1 | `00` fits; `10`–`40` too loose | CLUTCH set to 0.00 in printkit/duplo.py |
