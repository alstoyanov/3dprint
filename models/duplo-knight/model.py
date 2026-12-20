"""Norse knight chess piece on a 2x2 Duplo-compatible base.

Source: D:/assets/models/chess/legacy/knight/knight_white_norse.glb (from Blender).
The source mesh is many overlapping open shells, so it is rebuilt as one solid,
trimmed flat at the bottom, scaled, and fused onto the base.

Run:  python models/duplo-knight/model.py [path/to/other_knight.glb]
      python models/duplo-knight/model.py --slice-only   # reuse out/duplo-knight.stl
Writes out/duplo-knight.gcode.3mf, ready to print (Textured PEI, Bambu PLA Basic).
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
SOURCE = Path(r"D:/assets/models/chess/legacy/knight/knight_white_norse.glb")
HEIGHT = 60.0        # knight alone, without the Duplo base
FOOT_TRIM = 0.8      # cut off the uneven bottom of the original foot
OVERLAP = 0.6        # knight sinks this far into the base so they fuse
BASE = (2, 2)        # Duplo studs
CLUTCH = duplo.CLUTCH  # update from duplo-fit-test results
VOXEL = 0.1          # rebuild resolution, mm
SIMPLIFY = 0.02      # mm, max surface deviation when reducing triangles

# Supports. Bambu only supports surfaces flatter than 30 deg from horizontal; the
# nose and lips slope 35-55 deg, so they need an enforcer (like support painting).
# Boxes are (min corner, max corner) in model coordinates, base centred at X=Y=0.
SUPPORT_ENFORCERS = [
    ((12.0, -5.5, 42.5), (20.5, 5.5, 51.0)),  # nose and lips
]


def build(source: Path) -> trimesh.Trimesh:
    raw = load_any(source)
    print(f"source: {len(raw.faces):,} triangles, watertight={raw.is_watertight}")
    knight = scale_to_height(decimate(raw, 600_000), HEIGHT + FOOT_TRIM)
    knight = solidify(knight, pitch=VOXEL)
    knight = cut_below(knight, FOOT_TRIM)
    knight = simplify(knight, SIMPLIFY)

    # Centre the foot (not the head, which sticks out) on the base.
    foot = knight.vertices[knight.vertices[:, 2] < 1.0]
    lo, hi = foot.min(axis=0), foot.max(axis=0)
    base_size = np.array(BASE) * duplo.PITCH - 2 * duplo.OUTER_GAP
    print(f"foot: {hi[0] - lo[0]:.1f} x {hi[1] - lo[1]:.1f} mm on a {base_size[0]:.1f} mm base")
    knight.apply_translation([-(lo[0] + hi[0]) / 2, -(lo[1] + hi[1]) / 2, duplo.height() - OVERLAP])

    from build123d import export_stl

    tmp = Path(__file__).parent / "out" / "_base.stl"
    tmp.parent.mkdir(exist_ok=True)
    export_stl(duplo.base(*BASE, clutch=CLUTCH), str(tmp), tolerance=0.01, angular_tolerance=0.1)
    base = trimesh.load(tmp)
    tmp.unlink()
    return union(base, knight)


def slice_piece(stl: Path) -> None:
    inner = (duplo.base_cavity_half(*BASE, clutch=CLUTCH))
    blocker = trimesh.creation.box(bounds=[(-inner[0], -inner[1], -1.0), (inner[0], inner[1], duplo.CAVITY_H + 0.5)])
    enforcers = [trimesh.creation.box(bounds=b) for b in SUPPORT_ENFORCERS]
    result = slice_to_3mf([stl], stl.with_suffix(".gcode.3mf"), supports=True,
                          enforcers=enforcers, blockers=[blocker])
    print(result)
    inside = supports_inside_footprint(result.path, duplo.CAVITY_H)
    if inside:
        raise RuntimeError(f"{inside} support lines inside the Duplo cavity - don't print this file")
    print("  cavity      no supports inside the Duplo cavity")


if __name__ == "__main__":
    out_stl = Path(__file__).parent / "out" / "duplo-knight.stl"
    if "--slice-only" not in sys.argv:
        args = [a for a in sys.argv[1:] if not a.startswith("--")]
        source = Path(args[0]) if args else SOURCE
        (report,) = export({"duplo-knight": build(source)}, __file__)
        out_stl = report.path
    slice_piece(out_stl)
