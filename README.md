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

**Start here:** print [models/tolerance-test](models/tolerance-test/) to calibrate fit
clearances for your printer and filament.
