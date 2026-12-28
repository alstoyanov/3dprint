"""Add-on for the mini spirograph: wheels and rings that aren't round, and a second box for them.

    wheels  oval, rounded triangle, rounded square, egg; 30 and 40 teeth, 3 mm pencil holes
    rings   rounded square, rounded triangle, peanut; the same plate as the first three
    box     its foot is shaped like a ring plate, so it clicks onto the first box's board.
            Four pockets for the wheels, three ring plates on top. A second case-board is
            its lid and holds a fourth plate: the one the foot took the place of.

Run:  python models/spirograph-mini/irregular.py [--slice]        writes out/irregular/
Then: python models/spirograph-mini/irregular_preview.py          checks and draws everything

A wheel must bulge everywhere, and less flat than the tightest bend of any ring, or it
touches in two places. So: wheel sides have a radius below, ring corners above ~45 mm.
Units are millimetres, Z up, parts on Z=0 in print orientation.
"""

from __future__ import annotations

import contextlib
import io
import math
import sys
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from functools import lru_cache
from pathlib import Path

import numpy as np
import trimesh
from shapely import affinity
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import unary_union

import case as C
import model as M
from printkit.build import export

SUBDIR = "irregular"

# --- Wheels ----------------------------------------------------------------------
WHEEL_SHAPES = {"oval": 2, "triangle": 3, "square": 4, "egg": 2}   # name: corners (egg: ends)
WHEEL_TEETH = (30, 40)       # as the round pencil wheels, to compare the patterns
WHEEL_CORNER = 10.5          # radius of the pitch line at the corners
WHEEL_SIDE = 42.0            # ... and along the sides; the tightest ring is 46
EGG_BLUNT = 0.8              # radius of the egg's blunt end, of a round wheel's with as many teeth

HOLE_ROW = 6.6               # between holes, leaves room for their numbers

# --- Rings -----------------------------------------------------------------------
RING_TEETH = {"square": 96, "triangle": 90, "peanut": 96}  # chosen for symmetrical patterns
RING_CORNER = 46.0
PEANUT_WAIST = 80.0          # width in the middle; the ends are 92
MAX_WHEEL = {"square": 60, "triangle": 60, "peanut": 52}   # 60 doesn't pass the waist

# --- Box ---------------------------------------------------------------------------
FOOT_H = M.RING_H + 0.2      # above the board's walls the box may get wider
BOX_RINGS = 3
SHELF_Z = C.TRAY_Z + BOX_RINGS * M.RING_H + 0.4
POCKETS = {"oval": (-36.0, 38.0, 45.0), "triangle": (36.0, 38.0, 0.0),    # x, y, turn
           "square": (-36.0, -38.0, 0.0), "egg": (35.5, -38.0, 0.0)}


# --- Pitch lines --------------------------------------------------------------------
class Curve:
    """Closed pitch line from (length, radius) pieces; negative radius bends inwards.

    Starts on the +X axis going up. Tooth (wheel) or gap (ring) 0 is at the start."""

    def __init__(self, teeth, pieces):
        self.teeth, self.length = teeth, teeth * M.PITCH
        ends = np.cumsum([0] + [n for n, _ in pieces])
        assert abs(ends[-1] - self.length) < 1e-6, (ends[-1], self.length)
        bend = np.concatenate([[0], np.cumsum([n / r for n, r in pieces])])
        self.radii = [r for _, r in pieces]
        self.s = np.linspace(0, self.length, 40001)
        self.d = math.pi / 2 + np.interp(self.s, ends, bend)
        step = self.s[1]

        def integral(v):
            return np.concatenate([[0], np.cumsum((v[1:] + v[:-1]) / 2 * step)])

        x, y = integral(np.cos(self.d)), integral(np.sin(self.d))
        assert math.hypot(x[-1], y[-1]) < 0.01 and abs(bend[-1] - 2 * math.pi) < 1e-9
        self.x, self.y = x - x[:-1].mean(), y - y[:-1].mean()

    def at(self, s):
        """Points and the direction of travel; the direction keeps counting up."""
        lap, u = np.divmod(s, self.length)
        x, y, d = (np.interp(u, self.s, v) for v in (self.x, self.y, self.d))
        return np.stack([x, y], -1), d + 2 * math.pi * lap

    def polygon(self):
        return Polygon(np.stack([self.x, self.y], -1)[:-1:10])


def lobed(teeth, k, corner, side):
    """k equal corners joined by k equal sides (side = inf: straight)."""
    length, turn = teeth * M.PITCH / k, 2 * math.pi / k
    if math.isinf(side):
        c, s = turn * corner, length - turn * corner
    else:
        bent = (length - turn * corner) / (side - corner)    # angle the side turns through
        c, s = (turn - bent) * corner, bent * side
    return Curve(teeth, [(c / 2, corner), *([(s, side), (c, corner)] * k)[:-1], (c / 2, corner)])


def egg(teeth):
    """Pointed end at the start, blunt end opposite, the same arc along both sides."""
    half, tip, side, blunt = teeth * M.PITCH / 2, WHEEL_CORNER, WHEEL_SIDE, EGG_BLUNT * teeth * M.MODULE / 2

    def angles(a):                       # a: half the angle the tip turns through
        b = (half - tip * a - blunt * (math.pi - a)) / (side - blunt)
        return a, b, math.pi - a - b

    def miss(a):                         # how far half the outline ends from the X axis
        a, b, _ = angles(a)
        return tip * math.sin(a) + side * (math.sin(a + b) - math.sin(a)) - blunt * math.sin(a + b)

    grid = [a for a in np.linspace(0.02, 3.1, 800) if min(angles(a)) > 0]
    lo, hi = next((p, q) for p, q in zip(grid, grid[1:]) if miss(p) * miss(q) < 0)
    for _ in range(60):
        mid = (lo + hi) / 2
        lo, hi = (lo, mid) if miss(lo) * miss(mid) <= 0 else (mid, hi)
    a, b, c = angles(lo)
    return Curve(teeth, [(a * tip, tip), (b * side, side), (2 * c * blunt, blunt), (b * side, side), (a * tip, tip)])


def peanut(teeth):
    """Two round ends with a waist between them, all arcs."""
    half, c, w = teeth * M.PITCH / 2, RING_CORNER, PEANUT_WAIST / 2

    def pieces(q):                       # q: radius of the waist
        d = math.sqrt((c + q) ** 2 - (w + q) ** 2)
        g = math.asin(d / (c + q))       # half the angle the waist turns back
        return (math.pi + 2 * g) * c, 2 * g * q, g

    lo, hi = 10.0, 5000.0
    for _ in range(100):
        q = (lo + hi) / 2
        end, waist, _ = pieces(q)
        lo, hi = (q, hi) if end + waist < half else (lo, q)
    end, waist, _ = pieces(q)
    end = half - waist
    end_r = end / (math.pi + waist / q)  # = c, up to rounding
    return Curve(teeth, [(end / 2, end_r), (waist, -q), (end, end_r), (waist, -q), (end / 2, end_r)])


@lru_cache
def wheel_curve(shape, teeth):
    return egg(teeth) if shape == "egg" else lobed(teeth, WHEEL_SHAPES[shape], WHEEL_CORNER, WHEEL_SIDE)


@lru_cache
def ring_curve(shape):
    n = RING_TEETH[shape]
    return peanut(n) if shape == "peanut" else lobed(n, {"square": 4, "triangle": 3}[shape], RING_CORNER, math.inf)


# --- Teeth ------------------------------------------------------------------------------
def place(shape, turn, x, y):
    c, s = math.cos(turn), math.sin(turn)
    return affinity.affine_transform(shape, (c, -s, s, c, x, y))


@lru_cache
def wheel_outline(shape, teeth, steps=36):
    """Teeth cut by rolling a straight rack round the pitch line. Whatever is cut by the
    same rack meshes, round or not."""
    w = wheel_curve(shape, teeth)
    slope, top = math.tan(M.PRESSURE), M.WHEEL_ADD + 1.0
    half = M.PITCH / 4 + M.BACKLASH / 4           # wheel teeth get thinner by the play
    # Rack tooth pointing into the wheel (+Y is inwards, X along the line).
    rack = Polygon([(-half - top * slope, -top), (half + top * slope, -top),
                    (half - M.WHEEL_DED * slope, M.WHEEL_DED), (-half + M.WHEEL_DED * slope, M.WHEEL_DED)])
    cuts = []
    for k in range(teeth):
        middle = (k + 0.5) * M.PITCH
        tooth = [affinity.translate(rack, middle - s, 0) for s in middle + np.arange(-2 * steps, 2 * steps + 1) * M.PITCH / steps]
        for i, r in enumerate(tooth):
            s = middle + (i - 2 * steps) * M.PITCH / steps
            (x, y), d = w.at(s)
            cuts.append(place(r, d, x, y))
    solid = w.polygon().buffer(M.WHEEL_ADD).difference(unary_union(cuts))
    return max(getattr(solid, "geoms", [solid]), key=lambda g: g.area).simplify(0.005)


@lru_cache
def ring_teeth(shape, steps=24):
    """The open middle of a ring: what the round wheels sweep through, as in model.py.

    Each tooth is followed for longer than there: a big wheel lies so snugly in a corner
    that teeth 11 places from the contact point still reach into the ring."""
    t = ring_curve(shape)
    k_fold = {"square": 4, "triangle": 3, "peanut": 2}[shape]
    cuts = []
    for teeth in M.ALL_TEETH:
        r = M.MODULE * teeth / 2
        cutter = M.gear(teeth, M.WHEEL_ADD + M.TIP_GAP, M.BACKLASH / 2)
        w = 1.6 * math.pi / teeth
        tooth = cutter.intersection(Polygon([(0, 0), (2 * r, -2 * r * math.tan(w)), (2 * r, 2 * r * math.tan(w))]))
        reach = (16 if teeth > 50 else 5) * steps
        roll = np.arange(-reach, reach + 1) * M.PITCH / steps
        for k in range(t.teeth // k_fold // 2 + 1):   # half a corner; the rest is mirrored
            p, d = t.at(k * M.PITCH + roll)
            centre = p + r * np.stack([-np.sin(d), np.cos(d)], -1)
            cuts.append(unary_union([place(tooth, a, x, y) for (x, y), a in zip(centre, d - math.pi / 2 - roll / r)]))
    cut = unary_union(cuts)
    cut = cut.union(affinity.scale(cut, 1, -1, origin=(0, 0)))
    cuts = [affinity.rotate(cut, 360 * k / k_fold, origin=(0, 0)) for k in range(k_fold)]
    opening = unary_union([t.polygon().buffer(-M.RING_ADD), *cuts])
    return Polygon(opening.exterior).simplify(0.01)


# --- Parts --------------------------------------------------------------------------------
def ring_shift(shape):
    """Moves the opening to the middle of the plate, after turning it."""
    x0, y0, x1, y1 = affinity.rotate(ring_curve(shape).polygon(), M.RING_ANGLE, origin=(0, 0)).bounds
    return -(x0 + x1) / 2, -(y0 + y1) / 2


def make_ring(shape):
    """START points into a corner of the plate, as on the other rings."""
    t = ring_curve(shape)
    edge = M.WHEEL_ADD + M.TIP_GAP
    marks = affinity.translate(affinity.scale(M.arrow(5.0), -1, 1, origin=(0, 0)), t.x[0] + edge + 1.2, 0)
    dx, dy = ring_shift(shape)
    opening, marks = (affinity.translate(affinity.rotate(s, M.RING_ANGLE, origin=(0, 0)), dx, dy)
                      for s in (ring_teeth(shape), marks))
    # The number of teeth in the opposite corner, read from outside the ring.
    limit = MAX_WHEEL[shape]
    words = [(M.text(str(t.teeth), 7.0), -135)]
    if limit < max(M.ALL_TEETH):
        words.append((M.text(f"max {limit}", 4.5), -45))
    half = M.PLATE / 2
    free = box(-half + 2, -half + 2, half - 2, half - 2).difference(opening.buffer(1.5))
    for word, corner in words:
        a = math.radians(corner)
        turned = affinity.rotate(word, corner + 90, origin=(0, 0))
        spots = [affinity.translate(turned, q * math.cos(a), q * math.sin(a)) for q in np.arange(60, 108, 0.5)]
        spots = [s for s in spots if free.contains(s)]
        if not spots:
            raise ValueError(f"no room for a label on the {shape} ring")
        marks = marks.union(spots[len(spots) // 2])
    return M.ring_plate(opening, marks)


def wheel_holes(shape, teeth):
    """Rows of holes towards corners and sides, no. 1 furthest out, the last in the centre.

    Unlike in a round wheel the direction matters too, and even the centre draws a pattern."""
    d, k = M.PENCIL_D, WHEEL_SHAPES[shape]
    area = wheel_curve(shape, teeth).polygon().buffer(-(M.WHEEL_DED + M.EDGE_WALL + M.hole_d(d) / 2))
    corner, side = 360 / k, 180 / k
    # (direction, distance from the edge); the START arrow is in the corner at 0.
    rows = [(corner, 0.0), (-side, 0.0), (-corner if k > 2 else 0, M.PENCIL_STEP if k > 2 else 5.5)]
    if k == 4:
        rows.append((2 * corner, 1.5))
    holes = [(d, 0.0, 0.0)]
    for deg, r in ((g, r) for i in range(9) for g, start in rows for r in [start + i * HOLE_ROW]):
        a = math.radians(deg)
        r = LineString([(0, 0), (99 * math.cos(a), 99 * math.sin(a))]).intersection(area).length - r
        x, y = r * math.cos(a), r * math.sin(a)
        if r > 0 and all(math.dist((x, y), h[1:]) >= HOLE_ROW - 0.01 for h in holes):
            holes.append((d, x, y))
    return sorted(holes, key=lambda h: -math.hypot(*h[1:]))


def make_wheel(shape, teeth):
    w = wheel_curve(shape, teeth)
    inside = w.polygon().buffer(-M.WHEEL_DED - 1.2)
    start = affinity.translate(M.arrow(), w.x[0] - M.WHEEL_DED + 1.2, 0)
    return M.finish_wheel(wheel_outline(shape, teeth), wheel_holes(shape, teeth), inside, start, teeth, True)


def pocket(shape, teeth):
    x, y, turn = POCKETS[shape]
    outline = wheel_curve(shape, teeth).polygon().buffer(M.WHEEL_ADD + C.POCKET_GAP).simplify(0.02)
    return affinity.translate(affinity.rotate(outline, turn, origin=(0, 0)), x, y)


def scoops():
    """A finger hole at the edge of each pocket, where it is furthest from the others."""
    big = {s: pocket(s, max(WHEEL_TEETH)) for s in WHEEL_SHAPES}
    room = box(-C.IN + 5, -C.IN + 1, C.IN - 5, C.IN - 1)
    found = []
    for shape, p in big.items():
        others = unary_union([q for s, q in big.items() if s != shape] + found)
        edge = p.exterior
        spots = [edge.interpolate(f, normalized=True).buffer(C.SCOOP_D / 2, 24) for f in np.arange(0, 1, 1 / 72)]
        found.append(max((s for s in spots if room.contains(s)), key=lambda s: s.distance(others)))
    return found


def make_box():
    small, large = WHEEL_TEETH
    lower = unary_union([pocket(s, small) for s in WHEEL_SHAPES])
    upper = unary_union([pocket(s, large) for s in WHEEL_SHAPES])
    fingers = unary_union(scoops())
    labels = unary_union([affinity.translate(M.text(str(n), 7.0), x, y + dy)
                          for x, y, _ in POCKETS.values() for n, dy in ((large, 6), (small, -6))])
    inside = C.rounded(-C.IN, -C.IN, C.IN, C.IN, 3.0)
    notch = box(-C.NOTCH_W / 2, C.BOX_FRONT - 1, C.NOTCH_W / 2, -C.IN + 1)
    half = M.PLATE / 2

    def at(z):
        edge = max(M.CHAMFER - z, 0)
        # The foot is as wide as a ring plate; above the board's walls it flares at 45 degrees.
        x = min(max(half, half + z - FOOT_H), C.BODY_X)
        x = min(C.RAIL_X, max(x, C.RAIL_X - (SHELF_Z - z)))
        body = C.rounded(-x + edge, C.BOX_FRONT + edge, x - edge, C.BOX_BACK - edge, M.PLATE_CORNER)
        if z < C.TRAY_Z:
            body = body.difference(M.grooves(z))
            closing = max(z - FOOT_H, 0)     # the rib notches close upwards at 45 degrees
            if closing < M.RIB_DEPTH + M.RIB_GAP:
                body = body.difference(unary_union(
                    [affinity.translate(M.rib(half + 0.25, y, 1, M.RIB_GAP), closing, 0) for y in M.RIB_AT]
                    + [affinity.translate(M.rib(half + 0.25, y, -1, M.RIB_GAP), -closing, 0) for y in M.RIB_AT]))
        if z < C.BOX_FLOOR:
            return body.difference(labels) if z > C.BOX_FLOOR - M.ENGRAVE else body
        if z < C.TRAY_Z:
            return body.difference((lower if z < C.STEP_Z else upper).union(fingers))
        if z < SHELF_Z:
            return body.difference(inside.union(notch))
        return C.rails(z - SHELF_Z).intersection(body)

    return C.build(SHELF_Z + C.TONGUE, at)


JOBS = {f"ring-{s}-{n}": (make_ring, s) for s, n in RING_TEETH.items()}
JOBS |= {f"wheel-{s}-{n}": (make_wheel, s, n) for s in WHEEL_SHAPES for n in WHEEL_TEETH}
JOBS |= {"case-box-2": (make_box,), "case-board": (C.make_board,)}   # the board is the same part again


def build_one(name):
    make, *args = JOBS[name]
    log = io.StringIO()
    with contextlib.redirect_stdout(log):
        part = make(*args)
        export({name: part}, __file__, subdir=SUBDIR)
    return part, log.getvalue()


def wheel_plate(meshes):
    out = [m.copy() for m in meshes]
    spots = M.pack([2 * np.hypot(*m.vertices[:, :2].T).max() for m in out])
    for m, (x, y) in zip(out, spots):
        m.apply_translation((x, y, 0))
    return trimesh.util.concatenate(out)


if __name__ == "__main__":
    parts = {}
    with ProcessPoolExecutor(4) as pool:
        for name, (part, log) in zip(JOBS, pool.map(build_one, JOBS)):
            parts[name] = part
            print(log.split("Open in")[0].rstrip() + "\n")
    export({"plate-wheels": wheel_plate([m for n, m in parts.items() if n.startswith("wheel-")]),
            "plate-eggs": wheel_plate([m for n, m in parts.items() if n.startswith("wheel-egg")])},
           __file__, render=False, subdir=SUBDIR)
    if "--slice" in sys.argv:
        from printkit.slice import slice_to_3mf

        out = Path(__file__).resolve().parent / "out" / SUBDIR
        names = [n for n in JOBS if not n.startswith("wheel-")] + ["plate-wheels", "plate-eggs"]
        with ThreadPoolExecutor(3) as pool:
            for result in pool.map(lambda n: slice_to_3mf([out / f"{n}.stl"], out / f"{n}.gcode.3mf"), names):
                print(result)
