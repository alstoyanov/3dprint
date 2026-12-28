"""Check the irregular wheels and rings, together with the round ones, and the second box.

Run:  python models/spirograph-mini/irregular_preview.py      (irregular.py first)
Writes out/irregular/preview.png (exported parts from above), patterns.png and case.png.
"""

import math
from concurrent.futures import ProcessPoolExecutor

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import shapely
import trimesh
from shapely import affinity
from shapely.geometry import Point

import case as C
import irregular as I
import model as M
import preview as P

OUT = P.OUT / I.SUBDIR
NEW_RINGS = [("new", s) for s in I.RING_TEETH]
OLD_RINGS = [("old", n) for n in M.RINGS]
NEW_WHEELS = [(s, n) for s in I.WHEEL_SHAPES for n in I.WHEEL_TEETH]
ROUND = [("round", n) for n in M.ALL_TEETH]


def track_of(key):
    kind, name = key
    return I.ring_curve(name) if kind == "new" else M.track(name)


def curve(wheel):
    shape, n = wheel
    return I.Curve(n, [(n * M.PITCH, n * M.MODULE / 2)]) if shape == "round" else I.wheel_curve(shape, n)


def outline(wheel):
    return M.wheel_outline(wheel[1]) if wheel[0] == "round" else I.wheel_outline(*wheel)


def roll(track, w, s, start=0):
    """Centre and turn of a wheel after rolling a distance s, from `start` teeth after the arrow."""
    p, d = track.at(s + start * M.PITCH)
    q, e = w.at(s)
    f = d - e
    c, n = np.cos(f), np.sin(f)
    return p - np.stack([c * q[..., 0] - n * q[..., 1], n * q[..., 0] + c * q[..., 1]], -1), f


def period(key, wheel):
    """After how many teeth every meeting of a wheel tooth and a ring gap has been seen."""
    ring_same, wheel_same = key[1].startswith("round"), wheel[0] == "round"
    n = track_of(key).teeth
    return wheel[1] if ring_same else n if wheel_same else math.lcm(n, wheel[1])


def check(job):
    """Smallest gap over a whole period, and how far the wheel can be pushed outwards."""
    key, wheel, opening = job
    track, w, shape = track_of(key), curve(wheel), outline(wheel)
    solid = shapely.box(-120, -120, 120, 120).difference(opening)
    shapely.prepare(solid)
    span = period(key, wheel) * M.PITCH

    def put(s, out=0.0):
        c, f = roll(track, w, s)
        d = track.at(s)[1]
        return I.place(shape, f, c[0] + out * math.sin(d), c[1] - out * math.cos(d))

    gaps = [solid.distance(put(s)) for s in np.linspace(0, span, 7 * period(key, wheel), endpoint=False) + 0.013]
    push = []
    for s in np.linspace(0, span, 61) + 0.4:
        lo, hi = 0.0, 3.0
        while hi - lo > 0.02:
            mid = (lo + hi) / 2
            lo, hi = (lo, mid) if solid.intersects(put(s, mid)) else (mid, hi)
        push.append(lo)
    return key, wheel, min(gaps), min(push), max(push)


def tip(name):
    """Number of ring teeth and the thinnest one, 0.4 mm below its tip."""
    t, opening = I.ring_curve(name), I.ring_teeth(name)
    line = t.polygon().buffer(-(M.RING_ADD - 0.4)).exterior
    parts = [g.length for g in shapely.get_parts(shapely.line_merge(
        line.intersection(shapely.box(-120, -120, 120, 120).difference(opening))))]
    return len(parts), min(parts), max(parts)


def pattern(key, wheel, hole, start=0):
    t, w = track_of(key), curve(wheel)
    total = math.lcm(t.teeth, w.teeth)
    c, f = roll(t, w, np.linspace(0, total * M.PITCH, total * 24 + 1), start)
    _, x, y = hole
    line = np.stack([c[:, 0] + x * np.cos(f) - y * np.sin(f), c[:, 1] + x * np.sin(f) + y * np.cos(f)], -1)
    assert np.linalg.norm(line[0] - line[-1]) < 0.05, "pattern does not close"
    return line


def draw_patterns():
    wheels = [*NEW_WHEELS, ("round", 30), ("round", 40)]
    rows = [*NEW_RINGS, *OLD_RINGS]
    fig, axes = plt.subplots(len(rows), len(wheels), figsize=(3 * len(wheels), 3.3 * len(rows)))
    for row, key in zip(axes, rows):
        for ax, wheel in zip(row, wheels):
            holes = M.pencil_holes(wheel[1]) if wheel[0] == "round" else I.wheel_holes(*wheel)
            for h, colour in zip((holes[0], holes[len(holes) // 2], holes[-1]), P.COLOURS):
                ax.plot(*pattern(key, wheel, h).T, color=colour, lw=0.8)
            n = I.RING_TEETH[key[1]] if key[0] == "new" else M.RINGS[key[1]]
            name = f"{key[1]} {n}" if key[0] == "new" else key[1].replace("-", " ")
            laps = P.laps(n, wheel[1])
            ax.set_title(f"{name} + {wheel[0]} {wheel[1]}\n{P.points(n, wheel[1])} points, {laps} lap{'s' * (laps > 1)}", fontsize=10)
            ax.set_aspect("equal"), ax.axis("off")
    fig.tight_layout()
    fig.savefig(OUT / "patterns.png", dpi=65)


def load(name):
    return trimesh.load(OUT / f"{name}.stl")


def draw_parts():
    names = [n for n in I.JOBS if n.startswith("ring")] + ["case-box-2", "plate-wheels"]
    fig, axes = plt.subplots(1, 5, figsize=(35, 7.5))
    for ax, name in zip(axes, names):
        mesh = load(name)
        top = mesh.bounds[1][2]
        for z, colour in zip((3.0, C.TRAY_Z - 0.5) if name == "case-box-2" else (1.3, top - 0.5), ("#edae49", "#30638e")):
            P.fill(ax, P.section(mesh, z), fc=colour, ec="none")
        ax.set_title(name), ax.set_aspect("equal"), ax.autoscale_view(), ax.axis("off")
    fig.tight_layout()
    fig.savefig(OUT / "preview.png", dpi=70)


def check_case():
    """Put the exported parts together and look for collisions. Returns (report, ok)."""
    cube = M.manifold3d.Manifold.cube
    board, box1 = P.load("case-board"), P.load("case-box")
    box2, lid = C.as_manifold(load("case-box-2")), C.as_manifold(load("case-board"))
    plates = {n: C.as_manifold(load(n)) for n in I.JOBS if n.startswith("ring")}
    plates |= {f"ring-{n}": P.load(f"ring-{n}") for n in M.RINGS}
    lines, ok = [], True

    def note(text, good):
        nonlocal ok
        ok &= bool(good)
        lines.append(f"{'ok ' if good else 'BAD'} {text}")

    clips = M.manifold3d.Manifold.batch_boolean(
        [cube((8, M.CLIP_W + 2, 9), True).translate((sx * C.IN, y, 4)) for sx in (1, -1) for y in M.CLIP_AT],
        M.manifold3d.OpType.Add)
    touch = {}
    for name, part in {**plates, "case-box-2": box2}.items():
        hit = part.translate((0, 0, C.FLOOR + 0.01)) ^ board
        touch[name] = (hit ^ clips).volume()
        other = (hit - clips).volume()
        note(f"{name} clicked into the first board: clips {touch[name]:.1f} mm3, elsewhere {other:.2f} mm3",
             other < 0.01 and abs(touch[name] - touch["ring-square-96"]) < 1)
        rest = next(g for g in np.arange(0.5, 6, 0.1)
                    if (part.translate((0, 0, C.FLOOR + g)) ^ board).volume() < 0.01)
        note(f"{name} before the click: rests {rest:.1f} mm up", rest >= 1.5)
    foot = C.SHELF_Z + C.FLOOR
    on_top = box2.translate((0, 0, foot + 0.06))
    note(f"second box on the closed first box: overlap {(on_top ^ box1).volume():.2f} mm3", (on_top ^ box1).volume() < 0.01)
    for back in (10, 60, 140):
        v = (on_top.translate((0, -back, 0)) ^ box1).volume()
        note(f"... pulled {back} mm out with the board: overlap {v:.2f} mm3", v < 0.01)
    for name, part in plates.items():
        for level in range(I.BOX_RINGS):
            v = (part.translate((0, 0, C.TRAY_Z + 0.01 + level * M.RING_H)) ^ box2).volume()
            note(f"{name} in the second box, layer {level + 1}: overlap {v:.2f} mm3", v < 0.01)
    closed = lid.translate((0, 0, I.SHELF_Z + 0.05))
    top = plates["ring-square-96"].translate((0, 0, C.TRAY_Z + 0.01 + (I.BOX_RINGS - 1) * M.RING_H))
    v = (closed ^ box2).volume() + (closed ^ top).volume()
    note(f"second board closed over three rings: overlap {v:.2f} mm3", v < 0.01)
    ridge = cube((130, 4, 2), True).translate((0, C.RIDGE_Y, I.SHELF_Z + 1))
    for back in (3, 45, 120):
        v = ((closed.translate((0, -back, 0)) ^ box2) - ridge).volume()
        note(f"second board {back} mm out: overlap {v:.2f} mm3 besides the ridge", v < 0.01)
    v = (closed.translate((0, 0, 2)) ^ box2).volume()
    note(f"second board can't be lifted out: overlap {v:.0f} mm3", v > 100)
    for shape, n in NEW_WHEELS:
        x, y, turn = I.POCKETS[shape]
        z = C.BOX_FLOOR if n == min(I.WHEEL_TEETH) else C.STEP_Z
        w = C.as_manifold(load(f"wheel-{shape}-{n}")).rotate((0, 0, turn)).translate((x, y, z + 0.01))
        v, sinks = (w ^ box2).volume(), (w.translate((0, 0, -0.5)) ^ box2).volume()
        note(f"wheel {shape} {n} in its pocket: overlap {v:.2f} mm3, stands on {sinks / 0.5:.0f} mm2", v < 0.01 and sinks > 100)
    draw_case(board, box1, box2, plates)
    return lines, ok


def draw_case(board, box1, box2, plates):
    """Slices through both boxes, stacked and closed."""
    foot, r = C.SHELF_Z + C.FLOOR, list(plates.values())
    parts = [(box1, 0, "#30638e"), (r[3], C.TRAY_Z, "#dddddd"), (r[4], C.TRAY_Z + M.RING_H, "#bbbbbb"),
             (board, C.SHELF_Z, "#edae49"), (box2, foot, "#00798c"),
             *[(q, foot + C.TRAY_Z + i * M.RING_H, c) for i, (q, c) in enumerate(zip(r, ("#d1495b", "#8f2d56", "#d1495b")))],
             (board, foot + I.SHELF_Z, "#edae49"), (r[5], foot + I.SHELF_Z + C.FLOOR, "#dddddd")]
    fig, axes = plt.subplots(2, 2, figsize=(20, 13))
    for row, y in zip(axes, (M.CLIP_AT[1], 0.0)):
        for ax, x0 in zip(row, (-90, 52)):
            for m, z, colour in parts:
                cut = shapely.Polygon()
                for p in m.translate((0, -y, z)).rotate((-90, 0, 0)).slice(0.0).to_polygons():
                    cut = cut.symmetric_difference(shapely.Polygon(p).buffer(0))
                P.fill(ax, cut, fc=colour, ec="k", lw=0.4, alpha=0.85)
            ax.set_xlim(x0, 92), ax.set_ylim(-1, 49), ax.set_aspect("equal")
            ax.set_title(f"both boxes closed and stacked, slice at y = {y:g}")
    fig.tight_layout()
    fig.savefig(OUT / "case.png", dpi=75)


if __name__ == "__main__":
    bad = False
    with ProcessPoolExecutor(5) as pool:
        case = pool.submit(check_case)
        drawings = [pool.submit(draw_patterns), pool.submit(draw_parts)]
        keys = [*NEW_RINGS, *OLD_RINGS]
        tips = {n: pool.submit(tip, n) for n in I.RING_TEETH}
        openings = dict(zip(keys, pool.map(I.ring_teeth, I.RING_TEETH)))
        openings |= zip(OLD_RINGS, pool.map(M.ring_teeth, M.RINGS))
        jobs = [(k, w, openings[k]) for k in keys for w in NEW_WHEELS]
        jobs += [(k, w, openings[k]) for k in NEW_RINGS for w in ROUND if w[1] <= I.MAX_WHEEL[k[1]]]
        for key, wheel, gap, lo, hi in pool.map(check, jobs):
            wrong = gap < 0.1 or hi > 1.2
            print(f"{'BAD' if wrong else 'ok '} {key[1]:9} {wheel[0]:8} {wheel[1]}: gap {gap:.2f} mm, moves outwards {lo:.2f}-{hi:.2f} mm")
            bad |= wrong
        for name, job in tips.items():
            n, thin, thick = job.result()
            print(f"{name}: {n} teeth, {thin:.2f}-{thick:.2f} mm wide near the tip")
            bad |= n != I.RING_TEETH[name] or thin < M.p2s.MIN_WALL
        lines, ok = case.result()
        print("\n".join(lines))
        bad |= not ok
        for d in drawings:
            d.result()
    print("PROBLEMS, see above" if bad else "Everything rolls, closes and fits.")
    raise SystemExit(bad)
