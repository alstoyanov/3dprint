# CLAUDE.md

This repo holds 3D print models for a **Bambu Lab P2S** (256³ mm, 0.4 mm nozzle,
enclosed, chamber not actively heated). The user slices and prints in Bambu Studio;
Claude designs, modifies and checks models. See README.md for layout and workflow.

## Environment

- Windows. Use the project venv: `.venv/Scripts/python` (Bash) or `.venv\Scripts\python` (PowerShell).
- CAD: build123d (Python, OpenCascade). Mesh tools: trimesh. No OpenSCAD.
- Bambu Studio and Blender are installed but driven by the user, not by scripts.

## Designing a model

1. Ask for the real-world measurements that matter (what it fits, mounts to, holds)
   if the user hasn't given them, and record them in the model's README.
2. `python -m printkit.new <name>`, then write `model.py`:
   - millimetres, Z up, part resting on Z=0 **in its print orientation**;
   - all dimensions as named constants at the top;
   - use `printkit.p2s` for walls, clearances and limits instead of magic numbers;
   - end with `export({...}, __file__)`.
3. Run it, read the check report, and **look at `out/<part>.png`** with the Read tool
   before telling the user it is done. Red faces are overhangs > 45° that need support.
4. Fix: doesn't fit plate, not watertight, unintended extra bodies, unwanted overhangs,
   walls under `p2s.MIN_WALL`, features under `p2s.MIN_FEATURE`.
5. Update the model README: status, print settings (filament, plate, supports,
   orientation), and anything the user should know before printing.

Follow docs/design-guidelines.md: chamfer (not fillet) bottom edges, 45° max overhang,
teardrop horizontal holes, load along layers, fillet vertical corners of big parts.

## Slicing (printkit/slice.py)

The user prints from a flash drive, so the deliverable is often a `.gcode.3mf`.
Always slice through `printkit.slice.slice_to_3mf`, never by calling bambu-studio.exe
with the stock preset files directly:

- Bambu presets use `inherits` chains and `include` templates (the P2S start/end
  G-code lives in the includes). The CLI ignores both: called directly it produces a
  file with a **generic start G-code** and wrong plate temperatures. slice.py merges them.
- slice.py refuses files whose first-layer bed/nozzle temps, plate type or start
  G-code don't match the presets. Don't bypass that check.
- Support placement is controlled with `enforcers=` / `blockers=` meshes (written into
  a Bambu project 3mf by `printkit/project3mf.py`, like support painting in the GUI).
  Bambu only supports surfaces flatter than 30° from horizontal (`support_threshold_angle`),
  so detailed overhangs at 35–55° (a knight's nose) need an enforcer. Raising the
  threshold instead puts supports all over carved detail.
- AMS colour changes by layer go through `colours=` / `colour_changes=` (written into the
  project as `custom_gcode_per_layer.xml`, like "change filament" on the layer slider).
  slice.py checks the G-code has exactly those changes. Tell the user the AMS slot mapping.
- Anything with a cavity open to the plate (Duplo bases) gets a blocker over the
  cavity, verified with `supports_inside_footprint`.
- The user checks supports in Bambu Studio's Preview tab: when they say an area lacks
  support, measure it (which down-facing faces have support lines under them) before
  arguing either way.
- Report print time and weight from the slice result to the user.

## Meshes from Blender / the web (printkit/repair.py)

Sculpted or generated meshes are often many open, overlapping shells. Don't feed them
to booleans or the slicer as-is: `load_any` (GLB is Y-up) → `decimate` →
`scale_to_height` → `solidify` (voxel rebuild) → `cut_below` → `simplify`.
After `solidify`, reduce with `simplify` (stays closed), not `decimate` (opens holes).

## Duplo-compatible pieces (printkit/duplo.py)

`duplo.base(nx, ny, clutch)` makes the underside of a Duplo brick. `CLUTCH` comes from
the user's `duplo-fit-test` result (0.00 for Bambu PLA Basic, 2026-12-20). For another
filament, suggest a re-test.
Never put LEGO/Duplo names or logos on parts.

## Downloaded models

Files go in `models/<name>/src/`. Run `python -m printkit.check` on them and report
size, fit, overhangs and problems. Never commit files whose licence forbids it;
note the source URL and licence in the README.

## Conventions

- Model folders: lowercase-with-dashes.
- `out/` is generated and git-ignored; don't hand-edit files there.
- Bambu Studio projects (`print/*.3mf`) are the user's; don't overwrite them.
- When the user reports a print result, add it to the model's print log. When a
  tolerance-test result comes in, update the `CLEARANCE_*` values in `printkit/p2s.py`.
