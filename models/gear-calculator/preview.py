"""Export the assembled gear calculator for the animated 3D preview page.

Run:  python models/gear-calculator/preview.py
Writes out/preview/: calculator.glb (every part, Y up as glTF expects), data.json
(layout and the carry curve from model.carry_check) and index.html (from preview.html).
Publish that folder as the page. Moving parts (dials, gears and their digit inlays) are
exported in their wheel frame, centred on their axle, so the page can turn them.
"""

import json
import math
import shutil
from pathlib import Path

import numpy as np
import trimesh
from shapely.ops import unary_union

import model as M

OUT = Path(__file__).resolve().parent / "out" / "preview"
Z_UP_TO_Y_UP = trimesh.transformations.rotation_matrix(-math.pi / 2, [1, 0, 0])


def deck_numbers():
    """The deck's raised numbers again, a hair bigger, so the page can colour them."""
    shapes = []
    for col in M.COLUMNS:
        c = (M.COL_X[col], 0.0)
        for n in range(1, 10):
            x, y = M.polar(M.HOLE_AT, M.LAND[col] - M.TURN[col] * M.STEP * n, c)
            shapes.append(M.place(M.text_shape(str(n), M.LABEL_SIZE), x, y))
        shapes.append(M.place(M.text_shape(M.CAPTION[col], M.CAPTION_SIZE), c[0], M.CAPTION_Y))
    return M.prism(unary_union(shapes).buffer(0.04), M.D1 + 0.02, M.D1 + M.LABEL_H + 0.03)


def dial_digits(col):
    """Thin inlays at the bottom of the engraved result digits (wheel frame)."""
    shapes = []
    for d in range(10):
        a = M.READ_AT - M.TURN[col] * M.STEP * d
        shapes.append(M.place(M.text_shape(str(d), M.DIGIT_H), *M.polar(M.DIGIT_AT, a), a - 90))
    z = M.W1 - M.ENGRAVE + 0.05
    return M.prism(unary_union(shapes).buffer(-0.05), z, z + 0.1)


def main():
    path = M.carry_check(verbose=False)
    parts = {"base": M.make_base(), "deck": M.make_deck(), "deck-numbers": deck_numbers()}
    for col in M.COLUMNS:
        parts[f"stop-{col}"] = M.make_stop(col)
        parts[f"dial-{col}"] = M.make_dial(col)
        parts[f"digits-{col}"] = dial_digits(col)
        parts[f"gear-{col}"] = M.make_gear(col)

    scene = trimesh.Scene()
    for name, mesh in parts.items():
        m = mesh.copy()
        m.merge_vertices()
        m.apply_transform(Z_UP_TO_Y_UP)
        scene.add_geometry(m, node_name=name, geom_name=name)
    OUT.mkdir(parents=True, exist_ok=True)
    glb = OUT / "calculator.glb"
    glb.write_bytes(scene.export(file_type="glb"))

    data = {
        "columns": list(M.COLUMNS),
        "x": M.COL_X, "turn": M.TURN, "land": M.LAND, "step": M.STEP,
        "holeAt": M.HOLE_AT, "holeD": M.HOLE_D, "dialTop": M.W1, "dialR": M.DIAL_R,
        "deckTop": M.D1, "stopTop": M.STOP_TOP,
        "size": [M.X_MAX - M.X_MIN, M.Y_MAX - M.Y_MIN, M.STOP_TOP],
        "center": [(M.X_MAX + M.X_MIN) / 2, (M.Y_MAX + M.Y_MIN) / 2],
        # Tens-star angle (deg) against the ones pin's angle from the line of centres (deg),
        # from +18 (ones shows 9) to -18 (ones shows 0), detent included.
        "carry": [[round(float(u), 2), round(float(g), 2)] for u, g in path],
    }
    (OUT / "data.json").write_text(json.dumps(data), encoding="utf-8")
    shutil.copy(Path(__file__).with_name("preview.html"), OUT / "index.html")
    tris = sum(len(m.faces) for m in parts.values())
    print(f"{glb}  {glb.stat().st_size / 1e6:.1f} MB, {tris:,} triangles, {len(parts)} parts")


if __name__ == "__main__":
    main()
