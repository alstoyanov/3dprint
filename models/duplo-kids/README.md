# Duplo kids

**Status:** ready to print · started 2026-12-23

**Source:** `D:/assets/models/3dprint/dani.glb` and `lubcho.glb` (3D models of the two
children), processed by `model.py`

## Purpose

Figures of Dani and Lubcho that click onto Duplo bricks, like
[duplo-knight](../duplo-knight/).

## Requirements and measurements

| What | Value |
|------|-------|
| Dani | 102 cm tall |
| Lubcho | 122 cm tall |
| Scale | 1:20 for both (`SCALE`), so they keep their real height difference |
| Base | 2x2 Duplo, 31.7 x 31.7 x 7.2 mm |
| Grip (`CLUTCH`) | 0.00 mm, from duplo-fit-test (2026-12-20) |

## What model.py does

1. Loads each GLB (Y-up → Z-up). Each is one textured 5 M-triangle mesh, made of
   ~150-180 overlapping open shells, normalised to 1 unit tall.
2. Scales it to real height × `SCALE`, then rebuilds it as one closed solid on a
   0.1 mm voxel grid (as for the knight).
3. Trims 0.3 mm off the soles, centres the feet on a 2x2 base, sinks them 0.6 mm
   into it, and fuses them.
4. Slices each figure to `out/duplo-<kid>.gcode.3mf`. It uses tree supports, with
   enforcers on the chins and on Lubcho's shoe straps and a blocker over the Duplo
   cavity. Then it checks bed/nozzle temperatures, the P2S start G-code, and that no
   supports ended up inside the cavity.

Takes about 2 minutes for both. `python models/duplo-kids/model.py lubcho` builds
one figure. `--slice-only` re-slices the existing STLs (after changing
`SUPPORT_ENFORCERS`).

## Dimensions

| Figure | Figure height | Total with base | Feet |
|--------|---------------|-----------------|------|
| Dani | 51 mm | 31.7 x 31.7 x 57.7 mm | 14.9 x 8.9 mm |
| Lubcho | 61 mm | 31.7 x 31.7 x 67.7 mm | 14.7 x 11.0 mm |

## Print settings

| Setting | Value |
|---------|-------|
| Filament | Bambu PLA Basic |
| Plate | Textured PEI (bed 55 °C) |
| Process | 0.20mm Standard @BBL P2S |
| Supports | tree (auto) for hands and the back hoodie hem, plus enforcers on the chins and Lubcho's shoe straps; blocked in the Duplo cavity |
| Orientation | standing, as modelled |
| Time / weight | Dani ~36 min / ~7.3 g · Lubcho ~42 min / ~8.5 g |

## Notes

- Lubcho's undone velcro shoe straps stick out sideways about 2 mm. They are thin
  (~1.2 mm): break the supports off them gently.
- Front hoodie hems and the trouser folds at the knees are small ledges (≤ 1.7 mm)
  left unsupported on purpose. Supports there would scar the trousers. Their
  undersides may droop slightly.
- Faces are about 10 mm tall, so expect a likeness in shape (hair, hood, clothes)
  rather than in facial features. For more detail, try `0.16mm Standard @BBL P2S` or
  a bigger `SCALE`. At 1:15, Lubcho is 81 mm and still fits a 2x2 base.
- Grip calibrated with `duplo-fit-test` for Bambu PLA Basic. Other filaments may need a re-test.

## Print log

| Date | Version | Result | Notes |
|------|---------|--------|-------|
|      |         |        |       |
