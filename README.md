# 3dprint

Models for my Bambu Lab P2S: designed in Python ([build123d](https://build123d.readthedocs.io/)),
or downloaded and checked here, then sliced in Bambu Studio.

## Layout

```
3dprint/
├── models/
│   ├── _template/          # copied by `python -m printkit.new`
│   └── <model-name>/
│       ├── README.md       # purpose, measurements, print settings, print log
│       ├── model.py        # parametric source (if designed here)
│       ├── src/            # downloaded files, reference photos, drawings
│       ├── print/          # Bambu Studio project .3mf (plate + settings)
│       └── out/            # generated STL/STEP/PNG (not in git, rebuild any time)
├── printkit/               # shared Python helpers
│   ├── p2s.py              # printer limits, design rules, fit clearances
│   ├── build.py            # export parts → out/, check, render
│   ├── mesh.py             # mesh checks + 6-view preview PNG
│   ├── check.py            # CLI: check any STL/3MF
│   ├── slice.py            # CLI: slice to a print-ready .gcode.3mf (Bambu Studio CLI)
│   ├── repair.py           # fix messy meshes (Blender/GLB): solidify, cut, merge
│   ├── duplo.py            # Duplo-compatible base generator
│   └── new.py              # CLI: create a model folder
├── docs/
│   ├── printer-p2s.md      # specs, my setup, maintenance log
│   └── design-guidelines.md
└── materials/filaments.md  # inventory and settings that worked
```

STL, 3MF and STEP files are stored with Git LFS.

## Setup (once)

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -e .
```

## Workflow

**Design a new part**

```powershell
python -m printkit.new cable-clip
python models/cable-clip/model.py
```

This writes `out/cable-clip.stl`, `.step` and a preview `.png`, and prints a check:
size, whether it fits the plate, watertight, volume and weight, and overhang area.
Drag the STL (or STEP) into Bambu Studio, slice, print. Save the Bambu Studio project
into `print/` once the settings are right, and add a line to the print log.

**Check a downloaded model**

```powershell
python -m printkit.new benchy --downloaded
# copy files into models/benchy/src/
python -m printkit.check models/benchy/src/*.stl
```

**Get a file to print**

```powershell
python -m printkit.slice models/foo/out/foo.stl -o models/foo/out/foo.gcode.3mf [--supports]
```

Copy the `.gcode.3mf` to the printer's flash drive and start it from the printer screen.
Defaults: P2S 0.4 nozzle, 0.20mm Standard, Bambu PLA Basic, Textured PEI plate. The
script checks the bed/nozzle temperatures and the P2S start G-code in the result.

**Chess pieces on Duplo bricks**

Export the piece from Blender (GLB or STL), then see
[models/duplo-knight](models/duplo-knight/). Calibrate the grip once with
[models/duplo-fit-test](models/duplo-fit-test/).

**Start here:** print [models/tolerance-test](models/tolerance-test/) to calibrate fit
clearances for your printer and filament.
