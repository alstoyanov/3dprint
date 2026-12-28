"""Check the Huffman wheel and draw it. Run after model.py.

Coding is read from the printed shapes, not from the code table: at every fork it looks which
colour of the turned key disc lies under each side of the window. Draws out/wheels.png and
out/section.png.
"""

import random
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import manifold3d
import numpy as np
import shapely
import trimesh
from shapely.geometry import LineString, Point
from shapely.ops import unary_union

sys.path.insert(0, str(Path(__file__).resolve().parent))
import model as m  # noqa: E402

OUT = Path(__file__).resolve().parent / "out"
# From the web page with the same tree and pattern: message, key word, secret bits.
PAGE = ("HELLO WORLD", "OAK", "0100 001 01100 11000 1000 111 111000 1000 0000 11000 11001".replace(" ", ""))


def solid(name, phi=0.0, z=0.0, flip=False):
    mesh = trimesh.load(OUT / f"{name}.stl")
    s = manifold3d.Manifold(manifold3d.Mesh(np.asarray(mesh.vertices, np.float32), np.asarray(mesh.faces, np.uint32)))
    s = s.rotate((0, 0, -phi)).translate((0, 0, z))
    return s.rotate((0, 180, 0)) if flip else s


def read_table(code):
    """bits[key][fork] = (bit on the left, bit on the right), looked up in the printed pattern."""
    black, holes, table = m.black_cells(code), m.windows(code), []
    shapely.prepare(black)
    for k in range(code.n):
        row = {}
        for path in code.forks:
            hole = holes[path]
            sides = []
            for s in (-1, 1):
                # Middle of the half window, in key disc coordinates (the disc is turned back by k steps).
                r = m.RING_0 + (len(path) + 0.5) * m.RING_W
                phi = code.phi(path) + s * m.WINDOW_HALF * code.step / 2
                assert hole.contains(Point(m.at(r, phi)))
                sides.append(int(black.contains(Point(m.at(r, phi + k * code.step)))))
            assert sum(sides) == 1, "a window must show both colours"
            row[path] = tuple(sides)
        table.append(row)
    return table


def encode(code, table, text, keys):
    out = ""
    for i, c in enumerate(text):
        row, p = table[code.alphabet.index(keys[i % len(keys)])], code.path[c]
        out += "".join(str(row[p[:d]][int(p[d])]) for d in range(len(p)))
    return out


def decode(code, table, bits, keys):
    out, here, letters = "", "", {p: c for c, p in code.leaves}
    for b in bits:
        row = table[code.alphabet.index(keys[len(out) % len(keys)])]
        here += str(row[here].index(int(b)))
        if here in letters:
            out, here = out + letters[here], ""
    assert here == ""
    return out


def check(lang):
    code, rng, ok = m.Code(lang), random.Random(1), True
    table = read_table(code)
    for _ in range(300):
        text = [rng.choice(code.alphabet) for _ in range(30)]
        keys = [rng.choice(code.alphabet) for _ in range(rng.randint(1, 6))]
        bits = encode(code, table, text, keys)
        assert decode(code, table, bits, keys) == "".join(text)
        assert len(bits) == sum(len(code.path[c]) for c in text)
    assert len({str(row) for row in table}) == code.n, "two key letters give the same code"
    if lang == "en":
        assert encode(code, table, PAGE[0], PAGE[1]) == PAGE[2], "differs from the web page"
    out = [f"{lang}: {code.n} letters, {len(code.forks)} forks, coding ok"]

    # Can you follow the lines? Each connects one window side to the next window or letter only.
    lines, holes = m.tree_lines(code), m.windows(code)
    parts = [p for p in shapely.get_parts(lines) if p.area > 0.05]
    expected = 2 * len(code.forks) + 1
    out.append(f"  separate lines {len(parts)}, expected {expected}")
    ok &= len(parts) == expected
    letters, base = m.tree_letters(code), m.tree_outline(code)
    clear = letters.distance(unary_union(list(holes.values()))), letters.difference(base).area
    out.append(f"  letters: {clear[0]:.2f} mm from the windows, {clear[1]:.2f} mm2 over the spring slits, "
               f"{letters.distance(lines):.2f} mm from the lines")
    ok &= clear[1] < 0.01 and letters.distance(lines) > 0.2
    small = min(holes.values(), key=lambda h: h.area)
    a, b = small.minimum_rotated_rectangle.exterior.coords[0:2], small.minimum_rotated_rectangle.exterior.coords[1:3]
    out.append(f"  smallest window {max(LineString(a).length, LineString(b).length):.1f} x "
               f"{min(LineString(a).length, LineString(b).length):.1f} mm")

    # Fits: on a click and between two clicks only the springs may touch the fence.
    key, tree = solid(f"key-{lang}"), None
    pin = solid("pin")
    for k in (0, 3, 3.5):
        tree = solid(f"tree-{lang}", k * code.step, m.TREE_Z)
        v = (key ^ tree).volume()
        out.append(f"  turned {k} letters: springs pressed into the ring by {v:.2f} mm3")
        ok &= v < (1.5 if k % 1 == 0 else 8)
        ok &= (tree ^ solid("pin", k * code.step)).volume() < 25       # the ribs of the pin
    v = (key ^ pin).volume()
    out.append(f"  pin against key disc {v:.3f} mm3")
    ok &= v < 0.01
    nose = m.tree_outline(code).difference(m.circle(m.FENCE_R)).area
    loose = key ^ solid(f"tree-{lang}", 0, m.TREE_Z)
    box = loose.bounding_box()
    out.append(f"  noses reach {nose:.2f} mm2 past the ring; contact from z {box[2]:.1f} to {box[5]:.1f}")
    return ok, "\n".join(out)


def draw():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import PathPatch
    from matplotlib.path import Path as MPath

    def fill(ax, shape, colour, z):
        for p in shapely.get_parts(shape):
            if p.geom_type == "Polygon":
                path = MPath.make_compound_path(*[MPath(np.asarray(r.coords), closed=True) for r in (p.exterior, *p.interiors)])
                ax.add_patch(PathPatch(path, fc=colour, ec="none", zorder=z))

    fig, axes = plt.subplots(2, 2, figsize=(17, 17))
    for row, (lang, key) in zip(axes, (("en", "K"), ("bg", "Д"))):
        code = m.Code(lang)
        back = lambda s: m.turned(s, -code.alphabet.index(key) * code.step)
        for ax, whole in zip(row, (True, False)):
            fill(ax, m.circle(m.KEY_R), "#f4f2ee", 0)
            for s in (m.black_cells(code), m.fence(code), m.key_letters(code)):
                fill(ax, back(s), "#111", 1)
            if whole:
                fill(ax, m.tree_outline(code).difference(unary_union(list(m.windows(code).values()))), "#ff6a13", 2)
                for s in (m.tree_lines(code), m.tree_letters(code), m.mark(), m.circle(m.HUB_R)):
                    fill(ax, s, "#111", 3)
            ax.set_xlim(-47, 47), ax.set_ylim(-47, 47), ax.set_aspect("equal"), ax.axis("off")
            ax.set_title(f"{lang}, key letter {key}" if whole else f"key disc {lang}", fontsize=15)
    fig.patch.set_facecolor("#bbb")
    fig.tight_layout()
    fig.savefig(OUT / "wheels.png", dpi=75)
    plt.close(fig)

    parts = []
    for lang, flip in (("en", False), ("bg", True)):
        parts += [("#eee", solid(f"key-{lang}", 0, 0, flip)), ("#ff6a13", solid(f"tree-{lang}", 0, m.TREE_Z, flip)),
                  ("#777", solid("pin", 0, 0, flip))]
    parts += [("#4a90d9", solid("peg", 0, -m.PEG_L / 2).translate((*m.at(m.PEG_AT, 0), 0)))]
    fig, ax = plt.subplots(figsize=(17, 4.5))
    for c, s in parts:
        for p in s.rotate((0, -90, 0)).slice(0).to_polygons():      # cut plane x = 0
            ax.fill(p[:, 1], p[:, 0], fc=c, ec="k", lw=0.5)
    ax.set_aspect("equal")
    ax.set_title("both wheels back to back, cut through the middle")
    fig.tight_layout()
    fig.savefig(OUT / "section.png", dpi=80)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    with ProcessPoolExecutor(3) as pool:
        drawing = pool.submit(draw)
        results = list(pool.map(check, m.FREQ))
        drawing.result()
    print("\n".join(r for _, r in results))
    good = all(ok for ok, _ in results)
    print("ALL GOOD" if good else "PROBLEMS")
    sys.exit(not good)
