# Photo heart

**Status:** ready for the rail test print · started 2026-12-21
<!-- idea → designing → test print → done -->

**Source:** parametric, `model.py`; `preview.py` assembles the parts, checks them and draws `out/preview.png`

## Purpose

A heart on a desk stand, made of two heart-shaped halves, one behind the other. The front
half slides up and uncovers four small pictures: two on the back half, seen from the
front, and two inside the front half, seen from behind.

| Part | Size | What it is |
|------|------|------------|
| `heart-back` | 142 × 122 × 11 mm | rail with a click spring, two picture pockets, groove for the stand |
| `heart-front` | 142 × 122 × 7 mm | slides up 82 mm, two picture pockets |
| `stand` | 100 × 84 × 65 mm | oval base, post with a tongue; leans back 10° |
| `rail-test-a`, `-b` | 24 × 38 mm | the two sliding ends, cut out of the halves |

## Requirements and measurements

| What | Value |
|------|-------|
| Pictures | 4 × passport size, 35 × 45 mm, portrait |
| Picture pocket | 35.6 × 45.6 mm, corners held by 5 mm tabs with a 0.6 mm slot |
| Closed / open height on the desk | about 135 / 215 mm |
| Rail still engaged when open | 20 mm |
| Rail gap | 0.25 mm per side, `CLEARANCE_SLIDE`, not calibrated yet |

## Design decisions

- 2026-12-21: front/back split and 35 × 45 mm pictures, picked by the user over a
  left/right split and over 25 × 32 and 45 × 60 mm pictures.
- The heart is 142 mm wide because a smaller one leaves too little rail when open.

## Rail test first

Print `out/rail-test.gcode.3mf`. Slide part b onto the rail of part a, starting with its
narrow end (the heart's tip). It should need a push over the bump, slide with light
friction and then click.

| Result | Change in `model.py` |
|--------|----------------------|
| Too tight to slide | `RAIL_GAP` 0.35 → 0.45 |
| Slides, but the click is too weak or the front would drop | `BUMP_H` 1.0 → 1.2 |
| Click too hard | `BUMP_H` 1.0 → 0.8 |

## Assembly

1. Remove any strings under the thin strip in the rail; it must spring when pressed.
2. Put the pictures in: tuck two corners under the tabs, bend the picture slightly and
   tuck in the other two. The round notch below each picture is for a fingernail.
3. Hold the front half above the back half, picture sides together, and slide it **down**
   onto the rail until it clicks shut.
4. Slide the heart down onto the stand's tongue.

To open, hold the stand or the back half with one hand and push the front half up until it
clicks. There is no hard stop: pulled past the click, the front half comes off, which is
also how the pictures are changed.

## Print settings

| Setting | Value |
|---------|-------|
| Filament | Bambu PLA Basic; the halves and the stand can be different colours |
| Plate | Textured PEI (the outside of the heart gets its texture) |
| Process | 0.20mm Standard @BBL P2S |
| Walls / infill | preset defaults |
| Supports | **none**. The red areas in the previews are short bridges; supports under the spring could not be removed |
| Orientation | as modelled, picture sides up |

| File | Time (with startup) | Weight |
|------|---------------------|--------|
| `rail-test.gcode.3mf` | 13m 17s (20m 19s) | 7.1 g |
| `heart.gcode.3mf` (both halves) | 1h 41m (1h 48m) | 79.1 g |
| `stand.gcode.3mf` | 46m 28s (53m 30s) | 29.1 g |

For two colours of heart, slice `heart-back.stl` and `heart-front.stl` separately.

## Print log

| Date | Version | Result | Notes |
|------|---------|--------|-------|
|      |         |        |       |
