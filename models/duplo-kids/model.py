"""Figures of Dani and Lubcho on 2x2 Duplo-compatible bases.

Sources: D:/assets/models/3dprint/{dani,lubcho}.glb, one textured 5 M-triangle mesh
each, normalised to 1 unit tall and made of ~150-180 overlapping open shells. Each is
rebuilt as one solid, scaled to the children's real heights at SCALE, trimmed flat
at the soles, and fused onto a base (same pipeline as models/duplo-knight).

Run:  python models/duplo-kids/model.py [dani|lubcho ...]
      python models/duplo-kids/model.py --slice-only   # reuse the STLs in out/
Writes out/duplo-<kid>.gcode.3mf, ready to print (Textured PEI, Bambu PLA Basic).
"""

import sys
from pathlib import Path

import numpy as np
import trimesh

from printkit import duplo
from printkit.build import export
from printkit.repair import cut_below, decimate, load_any, scale_to_height, simplify, solidify, union
from printkit.slice import slice_to_3mf, supports_inside_footprint

# --- Parameters ----------------------------------------------------------------
SRC_DIR = Path(r"D:/assets/models/3dprint")
SCALE = 1 / 20       # both kids at the same scale, so they keep their real size difference
KIDS = {             # name: (source, real height in mm)
    "dani": (SRC_DIR / "dani.glb", 1020.0),
    "lubcho": (SRC_DIR / "lubcho.glb", 1220.0),
}
FOOT_TRIM = 0.3      # cut off the slightly uneven soles (they are flat to ~0.3 mm)
OVERLAP = 0.6        # figure sinks this far into the base so they fuse
BASE = (2, 2)        # Duplo studs
CLUTCH = duplo.CLUTCH  # update from duplo-fit-test results
DECIMATE = 600_000   # triangles kept before the voxel rebuild
VOXEL = 0.1          # rebuild resolution, mm
SIMPLIFY = 0.02      # mm, max surface deviation when reducing triangles

# Support enforcers per kid, like support painting. Tree (auto) skipped the chins
# (they reach 1.5-2.5 mm out at ~27 deg) and one of Lubcho's undone velcro straps.
# Hoodie hems and trouser folds (<= 1.7 mm ledges) are left unsupported on purpose:
# they droop a little underneath, where supports would scar the trousers.
# Boxes are (min corner, max corner) in model coordinates, base centred at X=Y=0.
SUPPORT_ENFORCERS: dict[str, list] = {
    "dani": [
        ((-1.2, -4.8, 46.8), (4.6, -0.4, 49.5)),    # chin
    ],
    "lubcho": [
        ((-2.0, -3.4, 56.4), (3.7, 1.1, 58.9)),     # chin
        ((5.4, -0.8, 8.2), (9.8, 3.4, 10.3)),       # right shoe strap
        ((-10.2, -2.6, 8.2), (-5.8, 1.6, 10.3)),    # left shoe strap
    ],
}


def figure_height(name: str) -> float:
    return KIDS[name][1] * SCALE


def build(name: str) -> trimesh.Trimesh:
    source, _ = KIDS[name]
    height = figure_height(name)
    raw = load_any(source)
    print(f"{name}: {len(raw.faces):,} triangles, watertight={raw.is_watertight}, {height:.1f} mm tall")
    kid = scale_to_height(decimate(raw, DECIMATE), height + FOOT_TRIM)
    kid = solidify(kid, pitch=VOXEL)
    kid = cut_below(kid, FOOT_TRIM)
    kid = simplify(kid, SIMPLIFY)

    # Centre the feet (not the arms or the velcro straps) on the base.
    feet = kid.vertices[kid.vertices[:, 2] < 1.0]
    lo, hi = feet.min(axis=0), feet.max(axis=0)
    base_size = np.array(BASE) * duplo.PITCH - 2 * duplo.OUTER_GAP
    print(f"  feet {hi[0] - lo[0]:.1f} x {hi[1] - lo[1]:.1f} mm on a {base_size[0]:.1f} mm base")
    kid.apply_translation([-(lo[0] + hi[0]) / 2, -(lo[1] + hi[1]) / 2, duplo.height() - OVERLAP])

    from build123d import export_stl

    tmp = Path(__file__).parent / "out" / f"_base_{name}.stl"
    tmp.parent.mkdir(exist_ok=True)
    export_stl(duplo.base(*BASE, clutch=CLUTCH), str(tmp), tolerance=0.01, angular_tolerance=0.1)
    base = trimesh.load(tmp)
    tmp.unlink()
    return union(base, kid)


def slice_piece(name: str, stl: Path) -> None:
    inner = duplo.base_cavity_half(*BASE, clutch=CLUTCH)
    blocker = trimesh.creation.box(bounds=[(-inner[0], -inner[1], -1.0), (inner[0], inner[1], duplo.CAVITY_H + 0.5)])
    enforcers = [trimesh.creation.box(bounds=b) for b in SUPPORT_ENFORCERS[name]]
    result = slice_to_3mf([stl], stl.with_suffix(".gcode.3mf"), supports=True,
                          enforcers=enforcers, blockers=[blocker])
    print(result)
    inside = supports_inside_footprint(result.path, duplo.CAVITY_H)
    if inside:
        raise RuntimeError(f"{inside} support lines inside the Duplo cavity - don't print this file")
    print("  cavity      no supports inside the Duplo cavity")


if __name__ == "__main__":
    names = [a for a in sys.argv[1:] if not a.startswith("--")] or list(KIDS)
    out_dir = Path(__file__).parent / "out"
    for name in names:
        out_stl = out_dir / f"duplo-{name}.stl"
        if "--slice-only" not in sys.argv:
            (report,) = export({f"duplo-{name}": build(name)}, __file__)
            out_stl = report.path
        slice_piece(name, out_stl)
