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
