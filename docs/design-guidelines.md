# FDM design guidelines (0.4 mm nozzle)

The numbers live in code in [printkit/p2s.py](../printkit/p2s.py); this page explains them.

## Walls and features

| Rule | Value | Why |
|------|-------|-----|
| Thinnest wall | 0.84 mm (2 lines) | Thinner walls print as one line or vanish |
| Sturdy wall | 1.6–2.0 mm (4 lines) | Default for anything that takes load |
| Smallest feature | 0.4 mm | One nozzle width |
| Text, raised or engraved | 4 mm tall or more, 0.6 mm deep | Smaller text blurs |
| Wall thickness | multiple of 0.42 mm | Avoids thin gap fill |
| Heights | multiple of 0.2 mm | Lands on whole layers |

## Overhangs and bridges

- Up to **45° from vertical** prints without support. The preview renders mark steeper
  down-facing surfaces red.
- Horizontal **bridges up to ~20 mm** print cleanly between two supports.
- Replace overhangs with **45° chamfers** instead of fillets on the bottom of a part.
  Fillets on top edges are fine.
- **Horizontal holes**: use a teardrop or a flat-topped (diamond) hole so the top
  doesn't sag.
- If supports are unavoidable, design a flat area for them and leave 0.2 mm gap
  where supports touch.

## Fits (clearance per side)

Starting values. Print [models/tolerance-test](../models/tolerance-test/) and replace them.

| Fit | Gap per side |
|-----|--------------|
| Press fit | 0.10 mm |
| Snug, removable | 0.15 mm |
| Sliding / rotating | 0.25 mm |
| Print-in-place hinge | 0.40 mm |

Vertical holes print slightly small; add about 0.1 mm to the radius, or drill/ream them.

## Strength and orientation

- Layers are the weak direction. Orient parts so the load runs **along** layers, not
  pulling them apart. A hook printed standing up snaps; printed on its side it holds.
- More walls add more strength than more infill. For strong parts: 4 walls, 25–40% infill.
- Screw bosses: outer diameter ≥ 2.5 × screw diameter.
- Heat-set inserts (M3): hole 4.0–4.2 mm, depth = insert length + 1 mm.
- Self-tapping M3 into plastic: 2.5–2.7 mm hole.

## Bed adhesion and warping

- Largest flat face down.
- Fillet or chamfer vertical corners of large parts; sharp corners lift first.
- Add a brim (in Bambu Studio) for tall, thin parts or for ABS/ASA.
- A 0.4–0.6 mm 45° chamfer on bottom edges hides elephant's foot.

## Splitting large parts

Anything over ~250 mm in X/Y or Z must be split. Use alignment pins (pin + hole with
snug clearance) or a dovetail, and glue. Put the split on a flat face.
