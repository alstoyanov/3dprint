"""Times-table drum: dial A x B and read the answer in the window (1-10 x 1-10).

Run:  python models/times-table-drum/model.py [--slice | --slice-only [names]]
Then: python models/times-table-drum/preview.py     checks the assembly and all 100 answers

How it works
  drum     ten number strips (one per table) round a core; roller A turns it 1:1
  sleeve   a tube round the drum with ten holes in a spiral; roller B turns it 1:1.
           Only the hole of column B is at the window, so only A x B shows.
  springs  two flat springs press a round nose into a ten-wave ring on drum and sleeve

Assembly coordinates: X to the right, Y away from the user, Z up; x = 0 is the inside of
the left wall, y = z = 0 the drum's axis. Angles (phi) are measured from straight up,
positive away from the user, with both dials showing 1.
Every part is a stack of 0.2 mm layers with its own outline, in print orientation.
"""

from __future__ import annotations

import contextlib
import io
import math
import sys
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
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

LAYER = p2s.LAYER_HEIGHT
CHAMFER = 0.4
N = 10
STEP = 360 / N

# --- Gears (all four are the same) ----------------------------------------------
TEETH, MODULE = 20, 2.1
PRESSURE = math.radians(20)
PITCH_R = TEETH * MODULE / 2
TIP_R = PITCH_R + MODULE
BACKLASH = 0.3
AXIS_DIST = 2 * PITCH_R
GEAR_W = 8.0

# --- Number strips ----------------------------------------------------------------
STRIP_T = 1.8                # black up to STRIP_T - ENGRAVE, then the strip's colour
ENGRAVE = 0.6
LIP = 0.4                    # the strip's sides lean in, so it can't fall out
CELL = 12.5                  # one answer, along the drum
DIGIT_H, DIGIT_MAX_W = 6.8, 10.9
STRIP_GAP = 0.1

# --- Drum and sleeve -----------------------------------------------------------------
DRUM_R, DRUM_FACE = 17.6, 17.0     # tips of the ribs; distance of the numbers from the axis
SLEEVE_IN, SLEEVE_OUT = 18.0, 20.0
HOLE_X, HOLE_Y = 12.0, 8.6         # hole in the sleeve at the drum; wider outside
WAVE_R, WAVE = 18.75, 0.85         # click ring: mean radius and half depth
STAR_W = 6.0
CAP_W = 5.0
INSIDE = 164.0                     # between the side walls
END_GAP = 0.5
CORE_L = INSIDE - 20.0 - END_GAP
FIRST_CELL = 17.5                  # x of the left edge of column 1
SLEEVE_L = INSIDE - END_GAP - 15.0
STRIP_X0 = END_GAP + GEAR_W + STAR_W + 0.1
STRIP_L = INSIDE - 20.0 - 0.1 - STRIP_X0

# --- Rollers (the dials) -----------------------------------------------------------------
ROLLER_R = 20.8
ROLLER_FACE = 20.1
ROLLER_END = 76.5                  # x of the inner end of roller A
TILE_L = 15.0
TILE_DIGIT_H, TILE_MAX_W = 8.5, 13.2
ROLLER_DZ = 9.0                    # the rollers' axis is higher than the drum's
ROLLER_DY = -math.sqrt(AXIS_DIST ** 2 - ROLLER_DZ ** 2)

# --- Pins ------------------------------------------------------------------------------------
PIN_R = 4.0
BORE_R = PIN_R + p2s.CLEARANCE_SLIDE
BORE_L = 14.0
HEAD_R, HEAD_T = 6.0, 1.6
PIN_IN = 12.0                      # length inside the part that turns

# --- Case --------------------------------------------------------------------------------------
FLOOR = 2.0
AXIS_H = 26.0                      # drum axis above the floor
SIDE, WALL = 5.0, 3.0
LID_T = 2.4
UNDER = SLEEVE_OUT + 0.8           # underside of the lid above the drum's axis
BACK = TIP_R + 0.9
FRONT = ROLLER_DY - TIP_R - 0.9
MID = INSIDE / 2
POST_W = 10.0                      # post between the rollers
Z0 = -AXIS_H - FLOOR               # bottom of the case
WINDOW_Y = 5.0                     # half height of the answer window
SKIRT_T, SKIRT_H, SKIRT_X = 1.8, 6.0, (12.0, INSIDE - 12.0)
SNAP, SNAP_X = 0.5, (30.0, INSIDE - 30.0)
KEY_X, KEY_W = (21.0, INSIDE - 21.0), 4.0
# --- Springs ------------------------------------------------------------------------------------
SPRING_W = 5.2
SPRING_T = 2.2
SPRING_L = 32.0
PRELOAD = 0.5                      # more = a harder click
NOSE_R = 2.5
FOOT_T = 1.6
FOOT_Y = (-42.0, 7.0)

FONT = FontProperties(family="DejaVu Sans", weight="bold")


# --- 2D helpers --------------------------------------------------------------------------------
def circle(r, x=0.0, y=0.0):
    return Point(x, y).buffer(r, 32)


def turned(shape, phi):
    """Turn a (y, z) shape by phi: from up towards +y."""
    return affinity.rotate(shape, -phi, origin=(0, 0))


def text(s, height, max_w=None):
    path = TextPath((0, 0), s, size=10, prop=FONT)
    shape = Polygon()
    for p in path.to_polygons():
        if len(p) > 3:
            shape = shape.symmetric_difference(Polygon(p).buffer(0))
    x0, y0, x1, y1 = shape.bounds
    k = height / TextPath((0, 0), "0", size=10, prop=FONT).get_extents().height
    kx = min(k, max_w / (x1 - x0)) if max_w else k
    return affinity.scale(affinity.translate(shape, -(x0 + x1) / 2, -(y0 + y1) / 2), kx, k, origin=(0, 0))


def stack(height, at):
    """Mesh of 0.2 mm layers; at(z) is the outline at the middle of a layer."""
    n = round(height / LAYER)
    solid, previous, start = [], None, 0
    for i in range(n + 1):
        shape = at((i + 0.5) * LAYER) if i < n else None
        if previous is not None and (shape is None or not shape.equals(previous)):
            rings = [np.asarray(g.coords)[:-1] for p in map(orient, shapely.get_parts(previous))
                     if isinstance(p, Polygon) for g in (p.exterior, *p.interiors)]
            section = manifold3d.CrossSection(rings)
            solid.append(manifold3d.Manifold.extrude(section, (i - start) * LAYER).translate((0, 0, start * LAYER)))
            start = i
        previous = shape
    m = manifold3d.Manifold.batch_boolean(solid, manifold3d.OpType.Add).to_mesh()
    return trimesh.Trimesh(np.asarray(m.vert_properties)[:, :3], np.asarray(m.tri_verts))


def edge(z, height):
    """Chamfer on both ends of a part."""
    return max(CHAMFER - z, CHAMFER - (height - z), 0)


# --- Outlines in the (y, z) plane ----------------------------------------------------------------
def gear_outline(tooth_phi):
    """Involute gear with a tooth centred at tooth_phi."""
    r, base = PITCH_R, PITCH_R * math.cos(PRESSURE)
    root = r - 1.25 * MODULE
    inv = lambda q: math.tan(math.acos(min(1, base / q))) - math.acos(min(1, base / q))
    half = (math.pi * MODULE / 2 - BACKLASH / 2) / (2 * r)
    radii = np.linspace(max(base, root), TIP_R, 12)
    flank = [(root, half + inv(r))] * (root < base) + [(q, half + inv(r) - inv(q)) for q in radii]
    pts = []
    for k in range(TEETH):
        a = math.pi / 2 + 2 * math.pi * k / TEETH
        pts += [(q * math.cos(a - w), q * math.sin(a - w)) for q, w in flank]
        pts += [(q * math.cos(a + w), q * math.sin(a + w)) for q, w in reversed(flank)]
    return turned(Polygon(pts), tooth_phi)


MESH_PHI = math.degrees(math.atan2(ROLLER_DY, ROLLER_DZ))    # from the drum towards the rollers


def drum_gear():
    return gear_outline(MESH_PHI)


def roller_gear():
    return gear_outline(MESH_PHI + 180 + 180 / TEETH)


def star(grow=0.0):
    a = np.linspace(0, 2 * math.pi, 720, endpoint=False)
    r = WAVE_R - WAVE * np.cos(N * a) + grow     # a valley at every number
    return Polygon(np.stack([r * np.sin(a), r * np.cos(a)], -1))


def strip_widths(face):
    """(bottom, top) width of the strips on a drum whose numbers are `face` from the axis."""
    bottom = 2 * ((face - STRIP_T) * math.tan(math.pi / N) - 0.6 - STRIP_GAP)
    return bottom, bottom - 2 * LIP


def ribbed(r, face):
    """Round body with ten grooves for number strips."""
    b, t = strip_widths(face)
    g, z0 = STRIP_GAP, face - STRIP_T - STRIP_GAP
    slope = (t - b) / 2 / STRIP_T
    top = b / 2 + g + slope * (r + 1 - z0)
    slot = Polygon([(-b / 2 - g, z0), (b / 2 + g, z0), (top, r + 1), (-top, r + 1)])
    return circle(r).difference(unary_union([turned(slot, STEP * k) for k in range(N)]))


def on_right(shape):
    """Parts of the right-hand side are printed with x pointing down: mirrored outline."""
    return affinity.scale(shape, -1, 1, origin=(0, 0))


# --- Turning parts, each printed standing on its gear ------------------------------------------------
def make_drum():
    gear, body, bore = drum_gear(), ribbed(DRUM_R, DRUM_FACE), circle(BORE_R)

    def at(z):
        if z < GEAR_W:
            shape = gear.buffer(-max(CHAMFER - z, 0), join_style="mitre")
            if GEAR_W - z < 1.2:       # carries the click ring over the gaps between the teeth
                shape = shape.union(star(-0.8 - (GEAR_W - z)))
        elif z < GEAR_W + STAR_W:
            shape = star()
        else:
            shape = body.buffer(-max(CHAMFER - (CORE_L - z), 0))
        return shape if BORE_L < z < CORE_L - BORE_L else shape.difference(bore)

    return stack(CORE_L, at)


def sleeve_hole(b):
    """Hole of column b, leaning outwards so the number is easy to see."""
    h, w = HOLE_Y / 2, SLEEVE_OUT - SLEEVE_IN
    hole = Polygon([(-h, 10), (h, 10), (h, SLEEVE_IN), (h + w, SLEEVE_OUT + 0.5), (-h - w, SLEEVE_OUT + 0.5),
                    (-h, SLEEVE_IN)])
    return turned(hole, -STEP * (b - 1))


def make_sleeve():
    gear, bore = drum_gear(), circle(BORE_R)
    solid, tube = circle(SLEEVE_OUT), circle(SLEEVE_OUT).difference(circle(SLEEVE_IN))
    holes = {b: sleeve_hole(b) for b in range(1, N + 1)}

    def at(z):
        x = INSIDE - END_GAP - z
        if z < GEAR_W:
            shape = gear.buffer(-max(CHAMFER - z, 0), join_style="mitre")
            if GEAR_W - z < 1.2:
                shape = shape.union(star(-0.8 - (GEAR_W - z)))
        elif z < GEAR_W + STAR_W:
            shape = star()
        elif z < GEAR_W + STAR_W + CAP_W:
            shape = star(z - GEAR_W - STAR_W).intersection(solid)
        else:
            shape = tube
            b = math.floor((x - FIRST_CELL) / CELL) + 1
            if 1 <= b <= N and abs(x - cell_x(b)) < HOLE_X / 2:
                shape = shape.difference(holes[b])
        return on_right(shape.difference(bore))

    return stack(SLEEVE_L, at)


def cell_x(b):
    return FIRST_CELL + (b - 0.5) * CELL


def make_roller(right=False):
    """Dial: gear, fluted roller to turn it by, grooves for ten number tiles, axle stub."""
    x0 = 1.0
    gear, body, bore = roller_gear(), ribbed(ROLLER_R, ROLLER_FACE), circle(BORE_R)
    flutes = unary_union([turned(circle(2.0, 0, ROLLER_R + 1.1), 12 * k) for k in range(30)])
    grip = circle(ROLLER_R).difference(flutes)
    tiles_from = ROLLER_END - TILE_L - 0.2
    length = ROLLER_END - x0
    stub = 5.2

    def at(z):
        x = z + x0
        if x < GEAR_W:
            shape = gear.buffer(-max(CHAMFER - z, 0), join_style="mitre")
        elif x < tiles_from:
            shape = circle(min(ROLLER_R, 18.4 + x - GEAR_W))
            if x < tiles_from - 2:
                shape = shape.intersection(grip)
        elif x < ROLLER_END:
            shape = body.buffer(-max(CHAMFER - (ROLLER_END - x), 0))
        else:
            shape = circle(PIN_R - max(CHAMFER - (length + stub - z), 0))
        if z < BORE_L:
            shape = shape.difference(bore)
        return on_right(shape) if right else shape

    return stack(length + stub, at)


# --- Number strips ---------------------------------------------------------------------------------
def make_strip(numbers, length, face, first, pitch, height, max_w):
    b, t = strip_widths(face)
    marks = unary_union([affinity.translate(text(str(n), height, max_w), first + i * pitch, 0)
                         for i, n in enumerate(numbers)])

    def at(z):
        w = b / 2 - LIP * z / STRIP_T - max(0.2 - z, 0)
        shape = box(0, -w, length, w)
        return shape.difference(marks) if z > STRIP_T - ENGRAVE else shape

    return stack(STRIP_T, at)


def make_table(a):
    return make_strip([a * b for b in range(1, N + 1)], STRIP_L, DRUM_FACE, cell_x(1) - STRIP_X0, CELL,
                      DIGIT_H, DIGIT_MAX_W)


def make_tile(n):
    return make_strip([n], TILE_L, ROLLER_FACE, TILE_L / 2, 1, TILE_DIGIT_H, TILE_MAX_W)


# --- Small parts --------------------------------------------------------------------------------------
def make_pin(length):
    """Pressed in from outside; length is measured from the inside of the wall."""
    total = SIDE + length

    def at(z):
        return circle(HEAD_R - max(CHAMFER - z, 0)) if z < HEAD_T else circle(PIN_R - max(0.6 - (total - z), 0))

    return stack(total, at)


SHORT_PIN = END_GAP + PIN_IN
LONG_PIN = 20.0 + PIN_IN


def spring_outline(bent=0.0):
    """Side view (y, height above the floor); bent: how far the nose is pushed down."""
    seat = AXIS_H - (WAVE_R - WAVE)              # height of the nose when it sits in a valley
    tip = seat + PRELOAD - bent
    z_arm = seat - 2.0 - SPRING_T / 2
    root = -SPRING_L
    ys = np.linspace(0, 1, 20)
    curve = ys ** 2 * (3 - ys) / 2                # shape of a loaded cantilever
    line = [(root - 3, z_arm)] + [(root + SPRING_L * u, z_arm + (tip - seat) * c) for u, c in zip(ys, curve)]
    arm = shapely.LineString(line).buffer(SPRING_T / 2, 12)
    nose = circle(NOSE_R, 0, tip - NOSE_R)
    block = box(FOOT_Y[0], 0, root, z_arm + SPRING_T / 2)
    foot = box(FOOT_Y[0], 0, FOOT_Y[1], FOOT_T)
    shape = unary_union([arm, nose, block, foot])
    return shape.buffer(0.8).buffer(-1.6).buffer(0.8).union(shape)  # rounds the inner corners


def make_spring():
    shape = spring_outline()
    return stack(SPRING_W, lambda z: shape.buffer(-0.2) if z < 0.2 else shape)


# --- Case --------------------------------------------------------------------------------------------------
def bore_chord(r, dz):
    """Half width of a horizontal round hole at dz from its middle, with a 45 degree roof."""
    if dz < -r + 0.01:
        return 0.0
    if dz > r / math.sqrt(2):
        return max(r * math.sqrt(2) - dz, 0.0)
    return math.sqrt(r * r - dz * dz)


def make_base():
    outer = box(-SIDE, FRONT - WALL, INSIDE + SIDE, BACK + WALL).buffer(-4).buffer(4, 16)
    inner = box(0, FRONT, INSIDE, BACK)
    snaps = unary_union([box(x - 8, y, x + 8, y2) for x in SNAP_X
                         for y, y2 in ((FRONT - SNAP - 0.2, FRONT + 1), (BACK - 1, BACK + SNAP + 0.2))])

    def at(z):
        h, a = z + Z0, z - FLOOR                 # above the drum's axis; above the floor
        shape = outer.buffer(-max(0.6 - z, 0))
        if a > 0:
            shape = shape.difference(inner)
            for right in (False, True):
                x = INSIDE - (END_GAP + GEAR_W + STAR_W / 2) if right else END_GAP + GEAR_W + STAR_W / 2
                g = SPRING_W / 2 + 0.2
                low = box(x - g - 1.4, FOOT_Y[0] - 2, x + g + 1.4, FOOT_Y[1] + 2)
                pocket = box(x - g, FOOT_Y[0] - 0.2, x + g, FOOT_Y[1] + 0.2)
                if a < 2.4:
                    shape = shape.union(low.difference(pocket))
                elif a < 8:
                    shape = shape.union(low.difference(pocket).intersection(box(-1e3, -1e3, 1e3, -SPRING_L)))
            post_top = UNDER - 2.0
            if h < post_top:
                post = box(MID - POST_W / 2, ROLLER_DY - 10, MID + POST_W / 2, ROLLER_DY + 10)
                dz = h - ROLLER_DZ
                w = BORE_R if dz > 0 else bore_chord(BORE_R, dz)
                if w > 0:
                    post = post.difference(box(0, ROLLER_DY - w, INSIDE, ROLLER_DY + w))
                shape = shape.union(post)
            # Keys that keep the lid from shifting sideways, growing out of the wall at 45 degrees.
            k = min(1.5, h - (UNDER - SKIRT_H - 2.5))
            if k > 0:
                shape = shape.union(unary_union([box(x - KEY_W / 2, FRONT - 1, x + KEY_W / 2, FRONT + k)
                                                 for x in KEY_X]
                                                + [box(x - KEY_W / 2, BACK - k, x + KEY_W / 2, BACK + 1)
                                                   for x in KEY_X]))
            if abs(h - (UNDER - 3.6)) < SNAP + 0.2:
                d = SNAP + 0.2 - abs(h - (UNDER - 3.6))
                shape = shape.difference(snaps.intersection(box(-9, FRONT - d, 200, BACK + d)))
        cuts = []
        for y, zc in ((0, 0), (ROLLER_DY, ROLLER_DZ)):
            w = bore_chord(PIN_R + p2s.CLEARANCE_PRESS, h - zc)
            if w > 0:
                cuts += [box(-SIDE - 1, y - w, 0.01, y + w), box(INSIDE - 0.01, y - w, INSIDE + SIDE + 1, y + w)]
            w = bore_chord(HEAD_R + 0.2, h - zc)
            if w > 0:
                cuts += [box(-SIDE - 1, y - w, -SIDE + HEAD_T, y + w),
                         box(INSIDE + SIDE - HEAD_T, y - w, INSIDE + SIDE + 1, y + w)]
        return shape.difference(unary_union(cuts)) if cuts else shape

    return stack(UNDER - Z0, at)


def lid_openings(d):
    """Openings in the lid, d below its face."""
    def chord(r, axis_z):
        return math.sqrt(r * r - (UNDER - axis_z) ** 2) + 0.8

    g, r, s = chord(TIP_R, ROLLER_DZ), chord(ROLLER_R, ROLLER_DZ), chord(TIP_R, 0)
    left = [box(0.4, ROLLER_DY - g, GEAR_W + 0.9, ROLLER_DY + g), box(0.4, ROLLER_DY - r, ROLLER_END + 0.5, ROLLER_DY + r),
            box(0.2, -s, GEAR_W + END_GAP + 0.4, s)]
    left = unary_union(left)
    return unary_union([left, affinity.scale(left, -1, 1, origin=(MID, 0))]), window(d)


def window(d):
    grow = LID_T - d
    return box(FIRST_CELL, -WINDOW_Y, FIRST_CELL + N * CELL, WINDOW_Y).buffer(grow, join_style="mitre")


def lid_marks():
    marks = [affinity.translate(text(str(b), 5.0), cell_x(b), -13.0) for b in range(1, N + 1)]
    marks.append(affinity.translate(text("×", 9.0), MID, ROLLER_DY))
    marks.append(affinity.translate(text("=", 7.0), MID, -20.0))
    marks.append(affinity.translate(text("3 × 7 = 7 × 3", 6.5), MID, 17.0))
    return unary_union(marks)


def make_lid():
    """Printed face down: print x = assembly x, print y = -y, print z = depth below the face."""
    outer = box(-SIDE, FRONT - WALL, INSIDE + SIDE, BACK + WALL).buffer(-4).buffer(4, 16)
    marks = lid_marks()
    x0, x1 = SKIRT_X
    g = 0.15
    skirts = unary_union([box(x0, FRONT + g, x1, FRONT + g + SKIRT_T), box(x0, BACK - g - SKIRT_T, x1, BACK - g)])
    skirts = skirts.difference(unary_union([box(x - KEY_W / 2 - 0.2, FRONT, x + KEY_W / 2 + 0.2, BACK) for x in KEY_X]))
    post = box(MID - 4, ROLLER_DY - BORE_R + 0.3, MID + 4, ROLLER_DY + BORE_R - 0.3)
    total = LID_T + UNDER - ROLLER_DZ - PIN_R - 0.4

    def at(d):
        if d < LID_T:
            fixed, win = lid_openings(d)
            shape = outer.buffer(-max(0.6 - d, 0)).difference(unary_union([fixed, win]))
            if d < ENGRAVE:
                shape = shape.difference(marks)
        else:
            u = d - LID_T
            shape = post
            if u < SKIRT_H:
                shape = shape.union(skirts)
                s = SNAP + g - abs(u - 3.6)
                if s > 0:
                    shape = shape.union(unary_union(
                        [box(x - 7, FRONT + g - s, x + 7, FRONT + 1) for x in SNAP_X]
                        + [box(x - 7, BACK - 1, x + 7, BACK - g + s) for x in SNAP_X]))
        return affinity.scale(shape, 1, -1, origin=(0, 0))

    return stack(round(total / LAYER) * LAYER, at)


def make_quiz_cover():
    """Loose bar that drops into the answer window; printed narrow side down."""
    knob = affinity.scale(Point(MID, 0).buffer(1, 48), 14, 4)

    def at(z):
        if z < LID_T:
            return window(LID_T - z).buffer(-0.35, join_style="mitre")
        return knob.buffer(-max(CHAMFER - (LID_T + 8 - z), 0))

    return stack(LID_T + 8, at)


# --- Where every part goes -----------------------------------------------------------------------------------
LEFT = np.array([[0, 0, 1, 0], [1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 0, 1.0]])
RIGHT = np.array([[0, 0, -1, 0], [-1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 0, 1.0]])


def move(x=0.0, y=0.0, z=0.0):
    m = np.eye(4)
    m[:3, 3] = x, y, z
    return m


def spin(phi):
    a = -math.radians(phi)
    m = np.eye(4)
    m[1:3, 1:3] = [[math.cos(a), -math.sin(a)], [math.sin(a), math.cos(a)]]
    return m


def places(a=1.0, b=1.0):
    """Part name -> matrices from print to assembly, with a and b dialled (may be fractions)."""
    ta, tb = STEP * (a - 1), STEP * (b - 1)
    at_rollers = move(0, ROLLER_DY, ROLLER_DZ)
    flip = np.diag([1.0, -1, -1, 1])             # print of the lid -> face up
    spring = np.array([[0, 0, 1, 0], [1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 0, 1.0]])
    sx = END_GAP + GEAR_W + STAR_W / 2 - SPRING_W / 2
    out = {
        "base": [move(0, 0, Z0)], "lid": [move(0, 0, UNDER + LID_T) @ flip],
        "drum": [spin(ta) @ move(END_GAP) @ LEFT], "sleeve": [spin(tb) @ move(INSIDE - END_GAP) @ RIGHT],
        "roller-a": [at_rollers @ spin(-ta) @ move(1.0) @ LEFT],
        "roller-b": [at_rollers @ spin(-tb) @ move(INSIDE - 1.0) @ RIGHT],
        "spring": [move(sx, 0, -AXIS_H) @ spring, move(INSIDE - sx - SPRING_W, 0, -AXIS_H) @ spring],
        "pin-short": [move(-SIDE) @ LEFT, at_rollers @ move(-SIDE) @ LEFT, at_rollers @ move(INSIDE + SIDE) @ RIGHT],
        "pin-long": [move(INSIDE + SIDE) @ RIGHT],
    }
    for n in range(1, N + 1):
        out[f"table-{n}"] = [spin(ta - STEP * (n - 1)) @ move(STRIP_X0, 0, DRUM_FACE - STRIP_T)]
        on = STEP * (n - 1)
        out[f"tile-{n}"] = [
            at_rollers @ spin(on - ta) @ move(ROLLER_END - TILE_L - 0.1, 0, ROLLER_FACE - STRIP_T),
            at_rollers @ spin(on - tb) @ move(INSIDE - ROLLER_END + 0.1, 0, ROLLER_FACE - STRIP_T)]
    return out


# --- Build --------------------------------------------------------------------------------------------------------
JOBS = {"base": (make_base,), "lid": (make_lid,), "drum": (make_drum,), "sleeve": (make_sleeve,),
        "roller-a": (make_roller,), "roller-b": (make_roller, True), "spring": (make_spring,),
        "pin-short": (make_pin, SHORT_PIN), "pin-long": (make_pin, LONG_PIN), "quiz-cover": (make_quiz_cover,)}
JOBS |= {f"table-{n}": (make_table, n) for n in range(1, N + 1)}
JOBS |= {f"tile-{n}": (make_tile, n) for n in range(1, N + 1)}
ORANGE_TABLES = (2, 5, 10)


def build_one(name):
    make, *args = JOBS[name]
    log = io.StringIO()
    with contextlib.redirect_stdout(log):
        part = make(*args)
        export({name: part}, __file__, render=not name.startswith(("table", "tile")))
    return part, log.getvalue()


def rows(meshes, width=235.0, gap=3.0):
    """Lay parts out in rows on one plate."""
    out, x, y, deep = [], 0.0, 0.0, 0.0
    for m in meshes:
        m = m.copy()
        w, d, _ = m.extents
        if x and x + w > width:
            x, y, deep = 0.0, y + deep + gap, 0.0
        m.apply_translation(-m.bounds[0] + (x, y, 0))
        x, deep = x + w + gap, max(deep, d)
        out.append(m)
    return trimesh.util.concatenate(out)


def plates(p):
    tiles = [p[f"tile-{n}"] for n in range(1, N + 1)]
    on_end = trimesh.transformations.rotation_matrix(math.pi / 2, [0, 0, 1])
    base = p["base"]
    small = [p["pin-short"]] * 3 + [p["pin-long"], p["spring"], p["spring"], p["quiz-cover"]]
    return {
        "plate-numbers-orange": rows([p[f"table-{n}"] for n in ORANGE_TABLES] + tiles),
        "plate-numbers-white": rows([p[f"table-{n}"] for n in range(1, N + 1) if n not in ORANGE_TABLES] + tiles),
        "plate-small-parts": rows(small),
        "plate-click-test": rows([p["spring"], *click_test(p)]),
    }


def click_test(p):
    """Spring pocket and pin hole of the base, and the click ring end of the drum."""
    def piece(mesh, lo, hi):
        m = manifold3d.Manifold(manifold3d.Mesh(np.asarray(mesh.vertices, np.float32), np.asarray(mesh.faces, np.uint32)))
        lo, hi = np.array(lo, float), np.array(hi, float)
        out = (m ^ manifold3d.Manifold.cube(hi - lo).translate(lo)).simplify(0.004).to_mesh()
        cut = trimesh.Trimesh(np.asarray(out.vert_properties)[:, :3], np.asarray(out.tri_verts))
        return max(cut.split(), key=lambda q: q.volume)      # without loose slivers

    corner = piece(p["base"], (-10, -46, -1), (24, BACK - 1, 38))
    drum = piece(p["drum"], (-40, -40, -1), (40, 40, 22))
    return [corner, drum, p["pin-short"], piece(p["table-2"], (-1, -20, -1), (16, 20, 5))]


def build_all():
    parts = {}
    with ProcessPoolExecutor(4) as pool:
        for name, (part, log) in zip(JOBS, pool.map(build_one, JOBS)):
            parts[name] = part
            print(log.split("Open in")[0].rstrip() + "\n")
    export(plates(parts), __file__)


def slice_all(only=()):
    from printkit.slice import slice_to_3mf

    out = Path(__file__).resolve().parent / "out"
    # Filament 1 first, then filament 2 from the layer whose top is at this height.
    numbers = round(STRIP_T - ENGRAVE + LAYER, 2)
    two = {"plate-numbers-orange": (["#000000", "#FF6A13"], [(numbers, 2)]),
           "plate-numbers-white": (["#000000", "#FFFFFF"], [(numbers, 2)]),
           "lid": (["#FFFFFF", "#000000"], [(round(ENGRAVE + LAYER, 2), 2)])}
    names = ["plate-click-test", "base", "lid", "drum", "sleeve", "roller-a", "roller-b",
             "plate-numbers-orange", "plate-numbers-white", "plate-small-parts"]

    def job(n):
        colours, changes = two.get(n, (None, None))
        return slice_to_3mf([out / f"{n}.stl"], out / f"{n}.gcode.3mf", colours=colours, colour_changes=changes)

    with ThreadPoolExecutor(3) as pool:
        for r in pool.map(job, [n for n in names if not only or n in only]):
            print(r)


if __name__ == "__main__":
    if "--slice-only" in sys.argv:       # optionally followed by the names to slice
        slice_all(sys.argv[sys.argv.index("--slice-only") + 1:])
    else:
        build_all()
        if "--slice" in sys.argv:
            slice_all()
