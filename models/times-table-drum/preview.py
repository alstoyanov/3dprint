"""Put the exported parts together, check them and draw them. Run model.py first.

Run:  python models/times-table-drum/preview.py
Checks collisions while the rollers turn, that exactly the right cell is open for all 100
sums, and writes out/top.png (3 x 7 dialled, from above) and out/slices.png.
"""

from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import manifold3d
import matplotlib.pyplot as plt
import numpy as np
import shapely
import trimesh
from shapely import affinity

import model as M

OUT = Path(__file__).resolve().parent / "out"
BLACK, WHITE, ORANGE = "#262626", "#f4f4f0", "#ff6a13"


def load(name):
    m = trimesh.load(OUT / f"{name}.stl")
    return manifold3d.Manifold(manifold3d.Mesh(np.asarray(m.vertices, np.float32), np.asarray(m.faces, np.uint32)))


def assembly(a=1.0, b=1.0, names=None):
    """(name, copy number, manifold) of every part with a x b dialled."""
    return [(n, i, load(n).transform(t[:3])) for n, ts in M.places(a, b).items() if names is None or n in names
            for i, t in enumerate(ts)]


def overlaps(state):
    """Pairs of parts that run into each other in this position."""
    a, b = state
    parts = assembly(a, b)
    bad = []
    for i, (n, k, p) in enumerate(parts):
        for m, j, q in parts[i + 1:]:
            v = (p ^ q).volume()
            if v > 0.02:
                bad.append((n, k, m, j, round(v, 2)))
    return state, bad


def answers(_=None):
    """The number area of every cell must be fully open for its own sum and closed for others."""
    sleeve, lid = load("sleeve"), load("lid").transform(M.places()["lid"][0][:3])
    wrong = []
    for b in range(1, 11):
        now = sleeve.transform(M.places(1, b)["sleeve"][0][:3])
        for column in range(1, 11):
            # what the eye sees of a cell: its number, straight up through sleeve and lid
            sight = manifold3d.Manifold.cube((M.DIGIT_MAX_W, M.DIGIT_H, 20), True).translate(
                (M.cell_x(column), 0, M.DRUM_FACE + 10.1))
            hit = (sight ^ now).volume()
            full = M.DIGIT_MAX_W * M.DIGIT_H * 1.9
            good = hit < 0.01 if column == b else hit > full
            if not good or (sight ^ lid).volume() > 0.01:
                wrong.append((b, column, round(hit, 1)))
    top = []
    for a in range(1, 11):     # which table is at the top of the drum, and which tiles
        p = M.places(a, a)
        for name, index in (("table", 0), ("tile", 0), ("tile", 1)):
            heights = {n: (p[f"{name}-{n}"][index] @ [5, 0, 1, 1])[2] for n in range(1, 11)}
            if max(heights, key=heights.get) != a:
                top.append((name, index, a))
    return wrong, top


def gears(_=None):
    """Drum and roller gear turned together: they must never overlap, and must stay in mesh."""
    g, h = M.drum_gear(), M.roller_gear()
    gap, play = [], []
    for phi in np.linspace(0, 36, 73):
        d, r = M.turned(g, phi), affinity.translate(M.turned(h, -phi), M.ROLLER_DY, M.ROLLER_DZ)
        gap.append(d.distance(r))
        lo = 0.0
        while not M.turned(d, lo).intersects(r) and lo < 3:
            lo += 0.05
        play.append(lo)
    return min(gap), max(play)


def polygons(manifold, z):
    rings = [shapely.Polygon(p).buffer(0) for p in manifold.slice(z).to_polygons() if len(p) > 2]
    shape = shapely.Polygon()
    for r in rings:
        shape = shape.symmetric_difference(r)
    return shape


def fill(ax, shape, **kw):
    for p in shapely.get_parts(shape):
        if isinstance(p, shapely.Polygon) and not p.is_empty:
            path = matplotlib.path.Path.make_compound_path(
                *[matplotlib.path.Path(np.asarray(g.coords)) for g in (p.exterior, *p.interiors)])
            ax.add_patch(matplotlib.patches.PathPatch(path, **kw))


def colour(name, copy):
    if name.startswith("table"):
        return ORANGE if int(name.split("-")[1]) in M.ORANGE_TABLES else WHITE
    if name.startswith("tile"):
        return (ORANGE, WHITE)[copy]
    return {"lid": WHITE, "drum": ORANGE, "roller-a": ORANGE, "roller-b": WHITE}.get(name, BLACK)


def shade(c, f):
    return tuple(np.array(matplotlib.colors.to_rgb(c)) * f)


def draw_top(_=None):
    """Seen from above, painted slice by slice from the bottom up."""
    fig, ax = plt.subplots(figsize=(17, 10))
    parts = [p for p in assembly(3, 7) if p[2].bounding_box()[5] > 5]
    turns = M.places(3, 7)
    for z in np.arange(5.0, 33.0, 0.3):
        for name, i, m in parts:
            if not m.bounding_box()[2] < z < m.bounding_box()[5]:
                continue
            c = colour(name, i)
            if name == "lid" and z < M.UNDER + M.LID_T - M.ENGRAVE:
                c = BLACK
            fill(ax, polygons(m, z), fc=shade(c, 0.55 + 0.45 * (z - 5) / 28), ec="none")
        # the black of the number strips, up to the bottom of the engraving
        for name, ts in turns.items():
            if not name.startswith(("table", "tile")):
                continue
            for i, t in enumerate(ts):
                normal = t[:3, 2]
                if normal[2] > 0.97 and abs((t @ [0, 0, M.STRIP_T - M.ENGRAVE, 1])[2] - z) < 0.15:
                    m = next(p for n, k, p in parts if n == name and k == i)
                    fill(ax, polygons(m, z), fc=BLACK, ec="none")
    ax.set_aspect("equal"), ax.autoscale_view(), ax.axis("off")
    fig.tight_layout()
    fig.savefig(OUT / "top.png", dpi=75)


def draw_slices(_=None):
    parts = assembly(3, 7)
    fig, axes = plt.subplots(2, 2, figsize=(20, 14))
    spots = {"x = 4.5: gears": 4.5, "x = 11.6: click ring and spring": 11.6,
             "column 7, open": M.cell_x(7), "column 9, closed": M.cell_x(9)}
    for ax, (title, x) in zip(axes.flat, spots.items()):
        for name, i, m in parts:
            shape = polygons(m.translate((-x, 0, 0)).rotate((0, -90, 0)), 0.0)
            # after the turn: old z -> -x, old y -> y
            shape = affinity.affine_transform(shape, (0, 1, -1, 0, 0, 0))
            fill(ax, shape, fc=colour(name, i) if colour(name, i) != BLACK else "#7d8ea3", ec="k", lw=0.5)
        ax.set_title(title), ax.set_aspect("equal"), ax.autoscale_view()
    fig.tight_layout()
    fig.savefig(OUT / "slices.png", dpi=65)


if __name__ == "__main__":
    # Sums on the detents, and one roller half-way: the click ring then pushes the spring down.
    states = [(1, 1), (3, 7), (10, 10), (6.5, 2.3)]
    ok = True
    with ProcessPoolExecutor(4) as pool:
        jobs = [pool.submit(overlaps, s) for s in states]
        checks, mesh = pool.submit(answers), pool.submit(gears)
        drawings = [pool.submit(draw_top), pool.submit(draw_slices)]
        for j in jobs:
            state, bad = j.result()
            # The springs are drawn relaxed, so they reach into the click ring by the preload.
            other = [b for b in bad if "spring" not in (b[0], b[2])]
            ok &= not other
            print(f"{state}: springs press {[b[-1] for b in bad if b not in other]} mm3; other overlaps {other}")
        wrong, top = checks.result()
        ok &= not wrong and not top
        print(f"100 sums: wrong windows {wrong}, wrong numbers on top {top}")
        gap, play = mesh.result()
        ok &= gap > 0.05 and play < 1.5
        print(f"gears: gap at least {gap:.2f} mm, play up to {play:.2f} degrees")
        for d in drawings:
            d.result()
    print("OK" if ok else "PROBLEMS, see above")
    raise SystemExit(not ok)
