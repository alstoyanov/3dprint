"""Check that every wheel rolls in every ring and that the case fits together; draw it all.

Run:  python models/spirograph/preview.py
Run model.py first. Writes out/preview.png (rings with wheels in them), out/parts.png (the
exported STLs from above), out/case.png (slices through the closed case) and out/patterns.png (one pattern per ring and wheel, drawn with
the real hole positions).
"""

import math
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import shapely
import trimesh
from shapely import affinity
from shapely.geometry import Point

import case as C
import model as M

OUT = Path(__file__).resolve().parent / "out"
COLOURS = ("#d1495b", "#00798c", "#edae49", "#30638e", "#8f2d56")


def laps(ring, wheel):
    return math.lcm(ring, wheel) // ring


def points(ring, wheel):
    return math.lcm(ring, wheel) // wheel


def placed(name, teeth, s, out=0.0):
    """Wheel outline after rolling a distance s, pushed `out` mm towards the ring."""
    t = M.track(name)
    c, turn = t.roll(teeth, s)
    _, d = t.at(s)
    c = c + out * np.array([math.sin(d), -math.cos(d)])
    return affinity.translate(affinity.rotate(M.wheel_outline(teeth), turn, origin=(0, 0), use_radians=True), *c)


def check(job):
    """Smallest gap over the whole track, and how far the wheel can be pushed outwards."""
    name, teeth, opening = job
    t = M.track(name)
    solid = Point(0, 0).buffer(t.a + 40).difference(opening)
    shapely.prepare(solid)
    # Steps that don't line up with the ones the teeth were cut with. A round ring
    # repeats every tooth; the oval is rolled all the way round.
    count = 41 if t.ratio == 1 else 7 * t.teeth
    span = M.PITCH if t.ratio == 1 else t.length
    gap = min(solid.distance(placed(name, teeth, s)) for s in np.linspace(0, span, count) + 0.013)
    push = []
    for s in np.linspace(0, span, 9 if t.ratio == 1 else 61) + 0.4:
        lo, hi = 0.0, 3.0
        while hi - lo > 0.01:
            mid = (lo + hi) / 2
            lo, hi = (lo, mid) if solid.intersects(placed(name, teeth, s, mid)) else (mid, hi)
        push.append(lo)
    return name, teeth, gap, min(push), max(push)


def tooth_tip(name, opening):
    """Thinnest ring tooth 0.4 mm below its tip."""
    t = M.track(name)
    line = t.line().buffer(-(M.RING_ADD - 0.4)).exterior
    solid = Point(0, 0).buffer(t.a + 40).difference(opening)
    cut = shapely.line_merge(line.intersection(solid))
    parts = [g.length for g in shapely.get_parts(cut)]
    return len(parts), min(parts), max(parts)


def curve(name, teeth, hole):
    t = M.track(name)
    n = laps(t.teeth, teeth)
    s = np.linspace(0, n * t.length, n * 900 + 1)
    c, turn = t.roll(teeth, s)
    _, x, y = hole
    return np.stack([c[:, 0] + x * np.cos(turn) - y * np.sin(turn),
                     c[:, 1] + x * np.sin(turn) + y * np.cos(turn)], -1)


def fill(ax, shape, **kw):
    for p in shapely.get_parts(shape):
        path = matplotlib.path.Path.make_compound_path(
            *[matplotlib.path.Path(np.asarray(g.coords)) for g in (p.exterior, *p.interiors)])
        ax.add_patch(matplotlib.patches.PathPatch(path, **kw))


def draw_rings(openings):
    fig, axes = plt.subplots(1, 3, figsize=(21, 7))
    shown = {"round-96": ("pencil", 40), "round-72": ("chunky", 36), "oval-100": ("chunky", 48)}
    for ax, (name, (kind, teeth)) in zip(axes, shown.items()):
        t = M.track(name)
        rim = affinity.rotate(shapely.box(*[-M.PLATE / 2] * 2, *[M.PLATE / 2] * 2), -M.RING_ANGLE, origin=(0, 0))
        rim = rim.difference(openings[name])
        fill(ax, rim, fc="#30638e", ec="none")
        s = 5.5 * M.PITCH
        c, turn = t.roll(teeth, s)
        holes = M.wheel_holes(kind, teeth)
        wheel = M.wheel_outline(teeth).difference(
            shapely.union_all([M.circle(M.hole_d(d), x, y) for d, x, y in holes]))
        ax.plot(*curve(name, teeth, holes[0]).T, color="#d1495b", lw=1)
        fill(ax, affinity.translate(affinity.rotate(wheel, turn, origin=(0, 0), use_radians=True), *c),
             fc="#edae49", ec="none", alpha=0.9)
        ax.set_title(f"{name}, {kind} wheel {teeth}")
        ax.set_aspect("equal"), ax.autoscale_view(), ax.axis("off")
    fig.tight_layout()
    fig.savefig(OUT / "preview.png", dpi=80, bbox_inches="tight")


def draw_parts():
    """The exported STLs from above: the body in blue, engravings and countersinks in yellow."""
    names = [f"ring-{n}" for n in M.RINGS] + ["case-board", "case-box", "plate-pencil-wheels", "plate-chunky-wheels",
                                              "case-test"]
    fig, axes = plt.subplots(2, 4, figsize=(28, 14))
    for ax, name in zip(axes.flat, names):
        mesh = trimesh.load(OUT / f"{name}.stl")
        top = mesh.bounds[1][2]
        body, face = (section(mesh, z) for z in
                      ((3.0, C.TRAY_Z - 0.5) if name == "case-box" else (1.3, top - 0.5)))
        fill(ax, body, fc="#edae49", ec="none")
        fill(ax, face, fc="#30638e", ec="none")
        ax.set_title(name), ax.set_aspect("equal"), ax.autoscale_view(), ax.axis("off")
    fig.tight_layout()
    fig.savefig(OUT / "parts.png", dpi=80)


def load(name):
    return C.as_manifold(trimesh.load(OUT / f"{name}.stl"))


def check_case():
    """Put the exported parts together and look for collisions. Returns (report, ok)."""
    board, box = load("case-board"), load("case-box")
    rings = {n: load(f"ring-{n}") for n in M.RINGS}
    paper = lambda z, h: M.manifold3d.Manifold.cube((210, 297, h), True).translate((0, 0, z + h / 2))
    lines, ok = [], True

    def note(text, good):
        nonlocal ok
        ok &= bool(good)
        lines.append(f"{'ok ' if good else 'BAD'} {text}")

    clips = M.manifold3d.Manifold.batch_boolean(
        [M.manifold3d.Manifold.cube((8, M.CLIP_W + 2, 9), True).translate((sx * C.IN, y, 4))
         for sx in (1, -1) for y in M.CLIP_AT], M.manifold3d.OpType.Add)
    for name, ring in rings.items():
        hit = ring.translate((0, 0, C.FLOOR + 0.01)) ^ board
        note(f"{name} clicked in: touches the clips {(hit ^ clips).volume():.1f} mm3, elsewhere "
             f"{(hit - clips).volume():.2f} mm3", 1 < (hit ^ clips).volume() < 40 and (hit - clips).volume() < 0.01)
        rest = next(g for g in np.arange(0.5, 6, 0.1)
                    if (ring.translate((0, 0, C.FLOOR + g)) ^ board).volume() < 0.01)
        note(f"{name} not clicked in: rests {rest:.1f} mm above the floor", rest >= 1.5)
        for level in (0, 1):
            v = (ring.translate((0, 0, C.TRAY_Z + 0.01 + level * M.RING_H)) ^ box).volume()
            note(f"{name} in the box, layer {level + 1}: overlap {v:.2f} mm3", v < 0.01)
    v = (paper(C.FLOOR + 0.02, 1.0) ^ board).volume()
    note(f"A4 sheet between the ribs: overlap {v:.2f} mm3", v < 0.01)

    lid = board.translate((0, 0, C.SHELF_Z + 0.05))
    ridge = M.manifold3d.Manifold.cube((130, 4, 2), True).translate((0, C.RIDGE_Y, C.SHELF_Z + 1))
    v = (lid ^ box).volume()
    note(f"board closed: overlap {v:.2f} mm3", v < 0.01)
    for back in (3, 20, 60, 110, 160):
        hit = lid.translate((0, -back, 0)) ^ box
        note(f"board {back} mm out: ridge {(hit ^ ridge).volume():.0f} mm3, elsewhere {(hit - ridge).volume():.2f} mm3",
             (hit - ridge).volume() < 0.01)
    v = (paper(C.SHELF_Z + C.FLOOR + 0.1, 0.3) ^ box).volume()
    note(f"A4 sheet with the board in the box: overlap {v:.2f} mm3", v < 0.01)
    up = (lid.translate((0, 0, 2)) ^ box).volume()
    note(f"board can't be lifted out: overlap {up:.0f} mm3", up > 100)

    used = []
    for (small, big), x, y in C.POCKETS:
        for teeth, z in ((small, C.BOX_FLOOR), (big, C.STEP_Z)):
            kinds = ["pencil"] if teeth in M.PENCIL_WHEELS else []
            kinds += ["chunky"] if teeth in M.CHUNKY_WHEELS else []
            kind = next(k for k in kinds if (k, teeth) not in used)
            used.append((kind, teeth))
            v = (load(f"wheel-{kind}-{teeth}").translate((x, y, z + 0.01)) ^ box).volume()
            note(f"wheel {kind} {teeth} in its pocket: overlap {v:.2f} mm3", v < 0.01)
    note(f"{len(used)} wheels stored, {C.TRAY_Z - C.STEP_Z - M.WHEEL_H:.1f} mm below the rings", len(used) == len(M.PENCIL_WHEELS) + len(M.CHUNKY_WHEELS))
    draw_case(board, box, rings)
    return lines, ok


def draw_case(board, box, rings):
    """Slices through the closed case, at a clip and at the side."""
    def cut(m, y):
        turned = m.translate((0, -y, 0)).rotate((-90, 0, 0)).slice(0.0)
        shape = shapely.Polygon()
        for p in turned.to_polygons():
            shape = shape.symmetric_difference(shapely.Polygon(p).buffer(0))
        return shape

    names = list(rings)
    parts = [(box, "#30638e"), (board.translate((0, 0, C.SHELF_Z)), "#edae49")]
    for name, z, colour in zip(names, (C.TRAY_Z, C.TRAY_Z + M.RING_H, C.SHELF_Z + C.FLOOR),
                               ("#d1495b", "#8f2d56", "#00798c")):
        parts.append((rings[name].translate((0, 0, z)), colour))
    fig, axes = plt.subplots(2, 2, figsize=(20, 11))
    for row, y in zip(axes, (M.CLIP_AT[1], 0.0)):
        for ax, x0 in zip(row, (-122, 92)):
            for m, colour in parts:
                fill(ax, cut(m, y), fc=colour, ec="k", lw=0.4, alpha=0.85)
            ax.set_xlim(x0, 122), ax.set_ylim(-1, 30), ax.set_aspect("equal")
            ax.set_title(f"closed case, slice at y = {y:g}")
    fig.tight_layout()
    fig.savefig(OUT / "case.png", dpi=80)


def section(mesh, z):
    cut, to_3d = mesh.section(plane_origin=(0, 0, z), plane_normal=(0, 0, 1)).to_2D(
        to_2D=trimesh.transformations.translation_matrix((0, 0, -z)))
    shape = shapely.Polygon()
    for p in cut.polygons_closed:
        shape = shape.symmetric_difference(p)
    return shape


def draw_patterns():
    cols = len(M.ALL_TEETH)
    fig, axes = plt.subplots(len(M.RINGS), cols, figsize=(3 * cols, 3.4 * len(M.RINGS)))
    for row, name in zip(axes, M.RINGS):
        for ax, teeth in zip(row, M.ALL_TEETH):
            holes = M.wheel_holes("pencil" if teeth in M.PENCIL_WHEELS else "chunky", teeth)
            picks = holes[:3] if teeth in M.PENCIL_WHEELS else [h for h in holes if h[0] == M.MARKER_D][:3]
            for h, colour in zip(picks, COLOURS):
                line = curve(name, teeth, h)
                assert np.linalg.norm(line[0] - line[-1]) < 0.05, "pattern does not close"
                ax.plot(*line.T, color=colour, lw=0.8)
            ring = M.RINGS[name]
            ax.set_title(f"{name.split('-')[0]} {ring} + wheel {teeth}\n"
                         f"{points(ring, teeth)} points, {laps(ring, teeth)} lap{'s' * (laps(ring, teeth) > 1)}", fontsize=10)
            ax.set_aspect("equal"), ax.axis("off")
    fig.tight_layout()
    fig.savefig(OUT / "patterns.png", dpi=75)


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    bad = False
    with ProcessPoolExecutor(4) as pool:
        drawings = [pool.submit(draw_patterns), pool.submit(draw_parts)]
        case = pool.submit(check_case)
        openings = dict(zip(M.RINGS, pool.map(M.ring_teeth, M.RINGS)))
        jobs = [(name, teeth, openings[name]) for name in M.RINGS for teeth in M.ALL_TEETH]
        for name, teeth, gap, lo, hi in pool.map(check, jobs):
            print(f"{name:9} wheel {teeth}: gap {gap:.2f} mm, moves outwards {lo:.2f}-{hi:.2f} mm")
            bad |= gap < 0.1 or hi > 1.2
        lines, ok = case.result()
        print("\n".join(lines))
        bad |= not ok
        for d in drawings:
            d.result()
    for name in M.RINGS:
        n, thin, thick = tooth_tip(name, openings[name])
        print(f"{name}: {n} teeth, {thin:.2f}-{thick:.2f} mm wide near the tip")
        bad |= n != M.RINGS[name] or thin < M.p2s.MIN_WALL
    draw_rings(openings)
    print("PROBLEMS, see above" if bad else "All wheels roll in all rings; all patterns close.")
    raise SystemExit(bad)
