"""Spirograph mini, for A5 paper: outer rings with inside teeth, and wheels with pen holes that roll in them.

The box and the drawing board that hold it all are in case.py. This is models/spirograph
(A4) at 70 % with the same tooth counts; the pen holes keep their real size.

Run:  python models/spirograph-mini/model.py            all parts
      python models/spirograph-mini/model.py --slice    also the print-ready plates
Then: python models/spirograph-mini/preview.py          checks every wheel in every ring, draws patterns

Every wheel fits every ring: the ring's teeth are cut by rolling all the wheels (made a
little bigger, for clearance) round the inside, which also works for the oval.

All parts are flat, so each one is a stack of 0.2 mm layers with its own 2D outline;
chamfers and countersinks are steps of one layer, exactly what the printer makes of them.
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

import manifold3d
import numpy as np
import shapely
import trimesh
from matplotlib.font_manager import FontProperties
from matplotlib.textpath import TextPath
from shapely import affinity
from shapely.geometry import Point, Polygon, box
from shapely.geometry.polygon import orient
from shapely.ops import unary_union

from printkit import p2s
from printkit.build import export

# --- Teeth ---------------------------------------------------------------------
MODULE = 1.4                 # tooth size: pitch diameter = MODULE x teeth
PRESSURE = math.radians(20)
PITCH = math.pi * MODULE     # one tooth along the pitch line
WHEEL_ADD = 1.0 * MODULE     # wheel tooth above the pitch line
WHEEL_DED = 1.25 * MODULE    # ... and below it
RING_ADD = 0.85 * MODULE     # ring tooth, inwards from the pitch line
TIP_GAP = 0.6                # wheel tooth tip to the bottom of the ring's gap
BACKLASH = 0.4               # free play along the pitch line (0.2 per tooth side)

# --- Rings ---------------------------------------------------------------------
RINGS = {"round-96": 96, "round-72": 72, "oval-100": 100}  # name: teeth
OVAL_RATIO = 1.3             # length / width of the oval's pitch line
RING_H = 4.0                 # higher than the wheels, so they don't hop over
RING_ANGLE = 45.0            # START arrow and the oval's long axis point into the corners
# All rings are the same square plate, so they stack in the case and clip into the board.
PLATE = 154.5
PLATE_CORNER = 3.0
RIB_AT = (-65.0, 0.0, 65.0)  # ribs on the board guide the paper; the plate has notches there
RIB_W, RIB_DEPTH = 12.0, 2.9
RIB_GAP = 0.3
CLIP_AT = (-35.0, 35.0)      # the board's spring clips snap into grooves in the plate's sides
CLIP_W = 10.0
GROOVE_Z, GROOVE_DEPTH = 2.25, 1.0

# --- Wheels --------------------------------------------------------------------
WHEEL_H = 3.0
PENCIL_WHEELS = (24, 30, 36, 40, 45, 52)
CHUNKY_WHEELS = (24, 36, 48, 60)
ALL_TEETH = tuple(sorted({*PENCIL_WHEELS, *CHUNKY_WHEELS}))
EDGE_WALL = 2.0              # hole to the bottom of the teeth
HOLE_WALL = 2.4              # between holes

# --- Pen holes (what goes in; try them with the pen gauge first) -----------------
PENCIL_D = 3.0               # sharpened pencil, ballpoint, gel pen
PEN_D = 4.0                  # thicker pens that don't fit the pencil holes
MARKER_D = 7.0               # nose of a washable marker
CRAYON_D = 9.0               # normal crayon, 8 mm
PENCIL_STEP = 3.0            # each pencil hole is this much nearer the centre
GAUGE = (3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14)

# --- Finish ----------------------------------------------------------------------
LAYER = p2s.LAYER_HEIGHT
CHAMFER = 0.4                # top and bottom edges
ENGRAVE = 0.6
FONT = FontProperties(family="DejaVu Sans", weight="bold")


# --- Pitch lines and rolling --------------------------------------------------------
class Track:
    """The ring's pitch line, by distance s along it. A gap between teeth is at s = 0."""

    def __init__(self, teeth, ratio=1.0):
        self.teeth, self.length, self.ratio = teeth, teeth * PITCH, ratio
        t = np.linspace(0, 2 * math.pi, 40001)
        x, y = ratio * np.cos(t), np.sin(t)
        s = np.concatenate([[0], np.cumsum(np.hypot(np.diff(x), np.diff(y)))])
        self.b = self.length / s[-1]
        self.a = self.b * ratio
        self._s, self._t = s * self.b, t

    def at(self, s):
        """Points on the line and the direction of travel (counter-clockwise)."""
        t = np.interp(np.mod(s, self.length), self._s, self._t)
        point = np.stack([self.a * np.cos(t), self.b * np.sin(t)], -1)
        return point, np.arctan2(self.b * np.cos(t), -self.a * np.sin(t))

    def roll(self, teeth, s):
        """Centre and turn of a wheel that has rolled a distance s."""
        r = MODULE * teeth / 2
        p, d = self.at(s)
        centre = p + r * np.stack([-np.sin(d), np.cos(d)], -1)
        # d jumps by a full turn once per lap, which doesn't matter for a rotation.
        return centre, d - math.pi / 2 - np.asarray(s) / r

    def line(self, n=2880):
        return Polygon(self.at(np.linspace(0, self.length, n, endpoint=False))[0])


@lru_cache
def track(name):
    return Track(RINGS[name], OVAL_RATIO if name.startswith("oval") else 1.0)


def gear(teeth, add, extra):
    """Involute gear outline, a tooth centred on angle 0. extra: added tooth thickness."""
    r = MODULE * teeth / 2
    base, tip, root = r * math.cos(PRESSURE), r + add, r - WHEEL_DED

    def inv(radius):
        c = min(1.0, base / radius)
        return math.tan(math.acos(c)) - math.acos(c)

    half = (PITCH / 2 + extra) / (2 * r)          # half the tooth's angle at the pitch line
    radii = np.linspace(max(base, root), tip, 14)
    angles = np.array([half + inv(r) - inv(q) for q in radii])
    if angles[-1] <= 0:
        raise ValueError(f"{teeth} teeth: pointed tooth")
    flank = [(root, angles[0])] if root < base else []
    flank += list(zip(radii, angles))
    points = []
    for k in range(teeth):
        a = 2 * math.pi * k / teeth
        points += [(q * math.cos(a - w), q * math.sin(a - w)) for q, w in flank]
        points += [(q * math.cos(a + w), q * math.sin(a + w)) for q, w in reversed(flank)]
    return Polygon(points)


@lru_cache
def wheel_outline(teeth):
    return gear(teeth, WHEEL_ADD, -BACKLASH / 2).simplify(0.005)


@lru_cache
def ring_teeth(name, steps=36):
    """The open middle of a ring: everything any of the wheels sweeps through."""
    t = track(name)
    round_ring = t.ratio == 1.0
    # Round: every gap is the same. Oval: one quarter, mirrored below.
    todo = 1 if round_ring else t.teeth // 4 + 1
    cuts = []
    for teeth in ALL_TEETH:
        r = MODULE * teeth / 2
        cutter = gear(teeth, WHEEL_ADD + TIP_GAP, BACKLASH / 2)
        # Only the few teeth near the contact point reach the ring: one tooth's whole pass.
        s = np.arange(-3 * steps, 3 * steps + 1) * PITCH / steps
        w = 1.6 * math.pi / teeth
        tooth = cutter.intersection(Polygon([(0, 0), (2 * r, -2 * r * math.tan(w)), (2 * r, 2 * r * math.tan(w))]))
        for k in range(todo):
            # Tooth 0 meets the ring at s = 0; at gap k it is tooth k, the same shape.
            c, turn = t.roll(teeth, k * PITCH + s)
            turn = turn + 2 * math.pi * k / teeth
            cuts.append(unary_union([
                affinity.affine_transform(tooth, (math.cos(a), -math.sin(a), math.sin(a), math.cos(a), x, y))
                for (x, y), a in zip(c, turn)]))
    cut = unary_union(cuts)
    if round_ring:
        cut = unary_union([affinity.rotate(cut, 360 * k / t.teeth, origin=(0, 0)) for k in range(t.teeth)])
    else:
        cut = unary_union([affinity.scale(cut, i, j, origin=(0, 0)) for i in (1, -1) for j in (1, -1)])
    opening = unary_union([t.line().buffer(-RING_ADD), cut])
    return Polygon(opening.exterior).simplify(0.01)


# --- 2D helpers -----------------------------------------------------------------------
def circle(d, x=0.0, y=0.0):
    return Point(x, y).buffer(d / 2, 16)


def text(s, height):
    """Text centred on the origin."""
    path = TextPath((0, 0), s, size=10, prop=FONT)
    shape = Polygon()
    for p in path.to_polygons():
        if len(p) > 3:
            shape = shape.symmetric_difference(Polygon(p).buffer(0))
    x0, y0, x1, y1 = shape.bounds
    k = height / (TextPath((0, 0), "0", size=10, prop=FONT).get_extents().height)
    return affinity.scale(affinity.translate(shape, -(x0 + x1) / 2, -(y0 + y1) / 2), k, k, origin=(0, 0))


def arrow(size=3.0):
    """START mark: a triangle pointing along +X, its tip at the origin."""
    return Polygon([(0, 0), (-size, size * 0.55), (-size, -size * 0.55)])


def hole_d(d):
    return d + 2 * p2s.HOLE_COMPENSATION


def countersink(d):
    """Marker noses are short, so those holes open up wide to let the tip reach the paper."""
    return 1.6 if 5 <= d < 8 else 0.6


def layers(height, outline, holes=(), engraving=None, side_cut=None):
    """Flat part -> mesh. holes: (d, x, y). side_cut(z): shape to remove at height z."""
    n = round(height / LAYER)
    steps = round(CHAMFER / LAYER)

    def at(i):
        inset = max(steps - i, steps - (n - 1 - i), 0) * LAYER
        shape = outline.buffer(-inset, join_style="mitre") if inset else outline
        from_top = n - 1 - i
        cut = []
        for d, x, y in holes:
            grow = max(countersink(d) - from_top * LAYER, 0) + max(steps - i, 0) * LAYER
            cut.append(circle(hole_d(d) + 2 * grow, x, y))
        if engraving is not None and from_top < round(ENGRAVE / LAYER):
            cut.append(engraving)
        if side_cut is not None:
            cut.append(side_cut((i + 0.5) * LAYER))
        return shape.difference(unary_union(cut)) if cut else shape

    return stack(n, at)


def stack(n, at):
    """Mesh of n layers, at(i) being the outline of layer i."""
    solid, previous, start = [], None, 0
    for i in range(n + 1):
        shape = at(i) if i < n else None
        if previous is not None and (shape is None or not shape.equals(previous)):
            rings = [np.asarray(g.coords)[:-1] for p in map(orient, shapely.get_parts(previous))
                     for g in (p.exterior, *p.interiors)]
            section = manifold3d.CrossSection(rings)  # outlines anticlockwise, holes clockwise
            solid.append(manifold3d.Manifold.extrude(section, (i - start) * LAYER).translate((0, 0, start * LAYER)))
            start = i
        previous = shape
    m = manifold3d.Manifold.batch_boolean(solid, manifold3d.OpType.Add).to_mesh()
    return trimesh.Trimesh(np.asarray(m.vert_properties)[:, :3], np.asarray(m.tri_verts))


# --- Parts --------------------------------------------------------------------------------
def rib(x_wall, y, side, grow=0.0):
    """Guide rib on the board's side wall, tapered so the paper finds its way in."""
    w = RIB_W / 2
    shape = Polygon([(x_wall + 1, y - w), (x_wall, y - w), (x_wall - RIB_DEPTH, y - w + 2),
                     (x_wall - RIB_DEPTH, y + w - 2), (x_wall, y + w), (x_wall + 1, y + w)])
    return affinity.scale(shape.buffer(grow, join_style="mitre"), side, 1, origin=(0, 0))


def ring_plate(opening, engraving):
    """The square plate every ring is made of. opening: the toothed hole."""
    half = PLATE / 2
    outline = box(-half, -half, half, half).buffer(-PLATE_CORNER).buffer(PLATE_CORNER, 16)
    notches = [rib(half + 0.25, y, side, RIB_GAP) for y in RIB_AT for side in (1, -1)]
    outline = outline.difference(unary_union([opening, *notches]))
    return layers(RING_H, outline, engraving=engraving, side_cut=grooves)


def grooves(z):
    """What the board's clips snap into, at height z."""
    half = PLATE / 2
    depth = GROOVE_DEPTH - abs(z - GROOVE_Z)
    if depth <= 0:
        return Polygon()
    w = CLIP_W / 2 + 1.0
    return unary_union([box(half - depth, y - w, half + 1, y + w) for y in CLIP_AT]
                       + [box(-half - 1, y - w, -half + depth, y + w) for y in CLIP_AT])


def make_ring(name):
    t = track(name)
    x_mark = t.a + WHEEL_ADD + TIP_GAP + 1.2
    marks = [affinity.translate(affinity.scale(arrow(5.0), -1, 1, origin=(0, 0)), x_mark, 0)]
    # The number of teeth in the opposite corner, read from outside the ring.
    label = affinity.rotate(text(str(t.teeth), 7.0), -90, origin=(0, 0))
    marks.append(affinity.translate(label, -(t.a + WHEEL_ADD + TIP_GAP + 7), 0))
    opening, engraving = (affinity.rotate(shape, RING_ANGLE, origin=(0, 0))
                          for shape in (ring_teeth(name), unary_union(marks)))
    return ring_plate(opening, engraving)


def pencil_holes(teeth):
    """A spiral of holes, no. 1 at the edge: (d, x, y)."""
    r = MODULE * teeth / 2 - WHEEL_DED - EDGE_WALL - hole_d(PENCIL_D) / 2
    a, holes = math.radians(35), []
    while r >= 4.5:
        holes.append((PENCIL_D, r * math.cos(a), r * math.sin(a)))
        a += 2 * math.asin(min(0.72, 5.5 / r))
        r -= PENCIL_STEP
    return holes


def chunky_holes(teeth):
    """Three rows from the edge to the middle: marker, crayon, thick pen."""
    edge = MODULE * teeth / 2 - WHEEL_DED - EDGE_WALL
    holes = []
    for d, deg in ((MARKER_D, 60), (CRAYON_D, 180), (PEN_D, 300)):
        a, r = math.radians(deg), edge - hole_d(d) / 2
        while r >= 8.0 and all(math.dist((r * math.cos(a), r * math.sin(a)), (x, y))
                                 >= (hole_d(d) + hole_d(e)) / 2 + HOLE_WALL + countersink(e) for e, x, y in holes if e != d):
            holes.append((d, r * math.cos(a), r * math.sin(a)))
            r -= hole_d(d) + max(HOLE_WALL, 2 * countersink(d) + p2s.MIN_WALL)
    return holes


def wheel_holes(kind, teeth):
    return pencil_holes(teeth) if kind == "pencil" else chunky_holes(teeth)


def most_open(shape, area, obstacles, step=1.0):
    """Shape moved to the roomiest place in area; returns (shape, room round it)."""
    x0, y0, x1, y1 = area.bounds
    best = (None, -1.0)
    edge = area.boundary
    for x in np.arange(x0, x1, step):
        for y in np.arange(y0, y1, step):
            if not area.contains(Point(x, y)):
                continue
            s = affinity.translate(shape, x, y)
            if area.contains(s):
                room = min(s.distance(edge), s.distance(obstacles))
                if room > best[1] + 1e-6:
                    best = (s, room)
    return best


def make_wheel(kind, teeth):
    outline = wheel_outline(teeth)
    r = MODULE * teeth / 2
    inside = Point(0, 0).buffer(r - WHEEL_DED - 1.2, 32)
    # START mark on the tooth at angle 0.
    start = affinity.translate(arrow(), r - WHEEL_DED + 1.2, 0)
    return finish_wheel(outline, wheel_holes(kind, teeth), inside, start, teeth, kind == "pencil")


def finish_wheel(outline, holes, inside, start, teeth, numbered):
    """Holes, hole numbers and the tooth count. inside: where engravings may go."""
    open_holes = [circle(hole_d(d) + 2 * countersink(d), x, y) for d, x, y in holes]
    marks = [start]
    if numbered:  # number the holes, each number on the side of the hole with most room
        for i, (d, x, y) in enumerate(holes, start=1):
            number = text(str(i), p2s.MIN_EMBOSS_TEXT)
            others = unary_union(open_holes + marks)
            spots = []
            for reach in (4.8, 5.4, 6.0):
                for a in np.arange(0, 2 * math.pi, math.pi / 18):
                    s = affinity.translate(number, x + reach * math.cos(a), y + reach * math.sin(a))
                    if inside.contains(s):
                        near = unary_union([o for j, o in enumerate(open_holes, 1) if j != i] + marks)
                        if s.distance(others) >= 0.7:
                            spots.append((min(s.distance(near), 2.5) - 0.8 * reach, s))
            if not spots:
                raise ValueError(f"no room for number {i} on the {teeth} wheel")
            marks.append(max(spots, key=lambda q: q[0])[1])
    for size in (9.0, 8.0, 7.0, 6.0, 5.0, 4.0):
        label, room = most_open(text(str(teeth), size), inside, unary_union(open_holes + marks))
        if label is not None and room >= 1.0:
            break
    else:
        raise ValueError(f"no room for the label on the {teeth} wheel")
    marks.append(label)
    return layers(WHEEL_H, outline, holes, unary_union(marks))


def make_gauge():
    """Strip with every hole size, as thick as a wheel: find the holes your pens like."""
    gap, half = 4.0, len(GAUGE) // 2
    holes, marks, width = [], [], 0.0
    for row, sizes in enumerate((GAUGE[:half], GAUGE[half:])):
        x = 6.0
        for d in sizes:
            x += d / 2 + 2
            holes.append((d, x, 13.0 + row * 25))
            marks.append(affinity.translate(text(str(d), 5.0), x, 4.5 + row * 23))
            x += d / 2 + 2 + gap
        width = max(width, x + 2)
    outline = box(4, 4, width - 4, 47 - 4).buffer(4, 16)
    return layers(WHEEL_H, outline, holes, unary_union(marks))


# --- Plates --------------------------------------------------------------------------------
def pack(diameters, size=p2s.BUILD_X - 2 * p2s.PLATE_MARGIN, gap=3.0, tries=4000):
    """Places for round wheels on one plate."""
    rng = np.random.default_rng(1)
    order = np.argsort(diameters)[::-1]
    for _ in range(tries):
        spots = {}
        for i in order:
            r = diameters[i] / 2
            for q in rng.uniform(r, size - r, (400, 2)):
                if all(math.dist(q, p) >= r + diameters[j] / 2 + gap for j, p in spots.items()):
                    spots[i] = q
                    break
            else:
                break
        if len(spots) == len(diameters):
            return [spots[i] for i in range(len(diameters))]
    raise ValueError("wheels don't fit on one plate")


def wheel_plate(wheels, meshes):
    spots = pack([MODULE * n + 2 * WHEEL_ADD for n in wheels])
    out = [m.copy() for m in meshes]
    for m, (x, y) in zip(out, spots):
        m.apply_translation((x, y, 0))
    return trimesh.util.concatenate(out)


JOBS = {f"ring-{name}": (make_ring, name) for name in RINGS}
JOBS |= {f"wheel-pencil-{n}": (make_wheel, "pencil", n) for n in PENCIL_WHEELS}
JOBS |= {f"wheel-chunky-{n}": (make_wheel, "chunky", n) for n in CHUNKY_WHEELS}
JOBS["pen-gauge"] = (make_gauge,)
JOBS |= {name: ("case", name) for name in ("case-box", "case-board")}  # made in case.py


def build_one(name):
    """Make, check and export one part; returns the mesh and the report text."""
    make, *args = JOBS[name]
    if make == "case":
        import case
        make, args = case.PARTS[name], []
    log = io.StringIO()
    with contextlib.redirect_stdout(log):
        part = make(*args)
        export({name: part}, __file__)
    return part, log.getvalue()


if __name__ == "__main__":
    parts = {}
    with ProcessPoolExecutor(4) as pool:
        for name, (part, log) in zip(JOBS, pool.map(build_one, JOBS)):
            parts[name] = part
            print(log.split("Open in")[0].rstrip() + "\n")
    plates = {"plate-wheels": wheel_plate(PENCIL_WHEELS + CHUNKY_WHEELS,
                                          [m for name, m in parts.items() if name.startswith("wheel-")])}
    import case
    plates["case-test"] = case.make_test(parts)
    plates["clip-test"] = case.make_clip_test()
    export(plates, __file__, render=False)
    if "--slice" in sys.argv:
        from printkit.slice import slice_to_3mf

        out = Path(__file__).resolve().parent / "out"
        names = ["pen-gauge", "case-box", "case-board", *(f"ring-{n}" for n in RINGS), *plates]
        with ThreadPoolExecutor(3) as pool:
            for result in pool.map(lambda n: slice_to_3mf([out / f"{n}.stl"], out / f"{n}.gcode.3mf"), names):
                print(result)
