# Duplo knight

**Status:** ready to print · started 2026-12-19

**Source:** `D:/assets/models/chess/legacy/knight/knight_white_norse.glb` (own Blender model),
processed by `model.py`

## Purpose

Norse knight chess piece that clicks onto Duplo bricks.

## What model.py does

1. Loads the GLB (Y-up → Z-up), scales the knight to 60 mm tall.
2. Rebuilds it as one closed solid. The source is 1.9 M triangles in 264 overlapping
   open shells, which slicers and booleans can't handle reliably. It's re-meshed on a
   0.1 mm voxel grid, which is finer than a 0.4 mm nozzle can print.
3. Trims 0.8 mm off the uneven bottom of the foot, centres the foot on a 2x2
   Duplo-compatible base (`printkit/duplo.py`), and fuses them.
4. Slices to `out/duplo-knight.gcode.3mf` with a support enforcer on the nose and a
   support blocker over the Duplo cavity, then checks bed/nozzle temperatures, the
   P2S start G-code, and that no supports ended up inside the cavity.

Takes about 1.5 minutes. `--slice-only` re-slices the existing STL in ~20 s (after
changing `SUPPORT_ENFORCERS`). For another piece: `python models/duplo-knight/model.py other.glb`.

## Dimensions

| What | Value |
|------|-------|
| Knight | 60 mm tall, foot 31.4 mm |
| Base | 2x2 Duplo, 31.7 x 31.7 x 7.2 mm |
| Total | 36.7 x 31.7 x 66.7 mm |
| Grip (`CLUTCH`) | 0.00 mm, from duplo-fit-test (2026-12-20) |

## Print settings

| Setting | Value |
|---------|-------|
| Filament | Bambu PLA Basic (white) |
| Plate | Textured PEI (bed 55 °C) |
| Process | 0.20mm Standard @BBL P2S |
| Supports | tree (auto) for jaw and collar, plus an enforcer on the nose and lips (35–55° slopes Bambu skips by default); blocked in the Duplo cavity |
| Time / weight | ~1 h 02 min / ~15 g |

## Notes

- Grip calibrated with `duplo-fit-test` for Bambu PLA Basic. Other filaments may need a re-test.
- The reins are thin arcs. If they print badly, try `0.16mm Standard @BBL P2S`, or
  thicken them in Blender.

## Print log

| Date | Version | Result | Notes |
|------|---------|--------|-------|
|      |         |        |       |
