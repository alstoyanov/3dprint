"""Gear calculator: a 3-digit adding machine with rotary dials and a real carry.

Each column (hundreds, tens, ones) has a dial with ten finger holes, like an old
phone. Put a finger in the hole showing a number and turn until the finger hits
the stop: that number is added. When the ones dial goes from 9 to 0, a pin under it
kicks a ten-notch star under the tens dial on by one digit (the carry), and the
tens dial does the same for the hundreds. Turning backwards subtracts and borrows.

Neighbouring wheels drive each other directly, so they turn opposite ways: ones and
hundreds add clockwise, tens adds anticlockwise. Every dial has its own stop and
numbers, so "turn until it stops" always works.

Parts (all print without supports, in the orientation they are exported):
  base              floor, walls, axle posts
  deck              fixed plate with the engraved hole numbers (flat, printed face down)
  dial-<col>        finger dial with the result digits, ten scallops in its rim, and a
                    keyed tube underneath
  gear-<col>        carry wheel under the deck, keyed onto the dial's tube
  stop-<col>        finger stop: pressed onto the post, with a leg into the deck and a
                    blade spring whose nose clicks into the dial's scallops (the detent)
  assembly-preview  everything assembled showing 123 (for looking at, not printing)

Run:  python models/gear-calculator/model.py [--no-slice] [--no-check]
Writes out/<part>.stl + .png, and one .gcode.3mf per plate, grouped by colour so no
plate needs a filament swap: base, deck, hands (the three stops), gears, dials.
Units are millimetres. The assembly is modelled with Z up, base on Z=0, the tens
axle at X=Y=0 and the ones column at +X; parts are moved to their print orientation
when exported.
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

import manifold3d
import numpy as np
import shapely
import shapely.geometry.polygon
import trimesh
from matplotlib.font_manager import FontProperties
from matplotlib.textpath import TextPath
from shapely import affinity
from shapely.geometry import Point, Polygon, box
from shapely.ops import unary_union

from printkit import p2s
from printkit.build import export

# --- Columns -------------------------------------------------------------------
PITCH = 78.0                       # axle to axle
COLUMNS = ("hundreds", "tens", "ones")
COL_X = {"hundreds": -PITCH, "tens": 0.0, "ones": PITCH}
# Direction that adds: -1 clockwise, +1 anticlockwise (seen from above). A pin
# driving a star turns it the other way, so neighbours alternate.
TURN = {"hundreds": -1, "tens": +1, "ones": -1}
# World angle (deg, 0 = +X, anticlockwise) where a dialled hole comes to rest at the
# stop. Ones and hundreds have the stop at about 5 o'clock, tens mirrored at 7 o'clock.
LAND = {"hundreds": -60.0, "tens": -120.0, "ones": -60.0}
DRIVES = {"ones": "tens", "tens": "hundreds"}   # carry from -> to
CAPTION = {"hundreds": "100", "tens": "10", "ones": "1"}
STEP = 36.0                        # one digit, degrees

# --- Heights (assembly) ----------------------------------------------------------
FLOOR = 3.0
VGAP = 0.6                         # between moving layers
LAYER = 6.0                        # thickness of the carry layers
B0 = FLOOR + VGAP                  # layer B: tens pin disc, hundreds star
B1 = B0 + LAYER
A0 = B1 + VGAP                     # layer A: ones pin disc, tens star
A1 = A0 + LAYER
TONGUE_ROOM = 2.2                  # under the deck, for the detent springs to flex
D0 = A1 + TONGUE_ROOM              # deck
DECK_T = 3.0
D1 = D0 + DECK_T
LABEL_H = 0.6                      # raised hole numbers on the deck (v1); kept for the heights
DIAL_GAP = 0.8                     # labels to dial
W0 = D1 + LABEL_H + DIAL_GAP       # dial underside
DIAL_T = 6.0
W1 = W0 + DIAL_T                   # dial top
STOP_T = 7.0                       # finger stop, above the dial
STOP_TOP = W1 + STOP_T

# --- Axles ---------------------------------------------------------------------
POST_R = 5.0                       # fixed post in the base
BOSS_R = 12.0                      # thrust collar the carry wheel sits on
TUBE_R = 8.5                       # dial's keyed tube: round with one flat
TUBE_FLAT = 7.0                    # centre to flat
KEY_ANGLE = 90.0                   # wheel-frame direction of the flat
TUBE_END_GAP = 0.6                 # tube stops short of the collar: pressing the dial bottoms here
BORE_R = POST_R + p2s.CLEARANCE_SLIDE
STOP_HOLE_R = POST_R + p2s.CLEARANCE_PRESS
STOP_HOLE_TOP = STOP_TOP - 1.2     # blind hole: closed top
POST_TOP = STOP_HOLE_TOP - 0.2

# --- Dial ----------------------------------------------------------------------
DIAL_R = 37.0
HOLE_AT, HOLE_D = 28.0, 13.0       # ten finger holes
DIGIT_AT, DIGIT_H, ENGRAVE = 15.5, 7.0, 0.8   # result digits on top
GROOVE_DEPTH, FLANK = 0.7, 40.0    # detent V-grooves underneath (flank angle from horizontal)
GROOVE_FROM, GROOVE_TO = 12.0, 19.5
FOOT = 0.4                         # elephant-foot step on every bed-side edge
# Recess under the dial over the raised deck numbers. First print (2026-12): with only
# DIAL_GAP the dials tilted on the post and dragged on the numbers.
RELIEF_FROM, RELIEF_TO, RELIEF_DEPTH = 20.5, 35.5, 0.8

# --- Carry (checked by carry_check(); see README) --------------------------------
PIN_AT, PIN_R = 46.0, 4.0          # pin on the driving wheel
STAR_R = 32.0                      # star tip radius
NOTCH_AT, NOTCH_R = 32.0, 4.8      # ten round notches
STAR_TIP_ROUND = 1.0
ROOT_GAP = 1.5                     # pin disc to star tips
PIN_DISC_R = PITCH - STAR_R - ROOT_GAP
HUNDREDS_HUB_R = 14.0              # keeps the hundreds star down at layer B
MARK_SIZE, MARK_DEPTH = 6.0, 0.6   # column value engraved on top of each carry wheel
# The ones gear overhangs the outer ring of the tens pin disc (in plan, from r 33.5 out).
# A step down on top of that ring keeps them from rubbing: VGAP + GEAR_RELIEF_DEPTH apart.
GEAR_RELIEF_FROM, GEAR_RELIEF_DEPTH = 33.0, 1.2
DOTS = {"ones": 1, "tens": 2, "hundreds": 3}   # dimples under each dial, to tell them apart
DOT_AT, DOT_R, DOT_SPACING = 10.3, 1.0, 20.0     # between the tube and the detent grooves

# --- Deck and detent springs -----------------------------------------------------
# DETENT = True: v1 deck with three spring tongues that click the dials onto each digit,
# raised hole numbers, printed face up. DETENT = False (v2): no springs, engraved
# numbers, printed face down so a filament change can colour them. Without the springs
# a carried wheel stops about 4 deg short of its digit (carry_check reports it). The dial
# grooves for the deck springs are only cut when DETENT is on.
# v2 (no springs, 2026-12-25) failed: without the detent, carried wheels drifted, jammed
# when the next carry came, overshot a digit, and were dragged along by the ones gear.
# v3 (springs back, 2026-12-25) stuck a lot: the V-ridge and grooves are 40 deg slopes,
# printed as layer staircases that catch on each other, and the spring tilted the dial up
# against the stop. v4 keeps the flat v2 deck and moves the detent to the stops (RIM_DETENT).
DETENT = False
LABEL_DEPTH = 1.0                  # engraved hole numbers (DETENT = False)
# v3 spring deck: its top surface is this much below D1, so the raised numbers end at D1
# and dials without the recess still clear them by DIAL_GAP + LABEL_H. D1 stays the
# reference for every other height (dials, stops, posts are unchanged).
DECK_TOP_DROP = 0.6
# Spring deck numbers: engraved LABEL_DEPTH into the top (True) or raised on the lowered
# surface (False). Engraved, the deck still prints face up; with an AMS the last
# NUMBER_LAYERS layers under the numbers' floor print black, the face above white.
ENGRAVED = True
LABEL_NUDGE = 3.0                  # deg: numbers next to a spring slot move this far away
# The deck prints face down; with an AMS the floor of every engraved number is printed
# black: white up to LABEL_DEPTH, black for NUMBER_LAYERS layers, then white again.
DECK_COLOURS = ["#FFFFFF", "#000000"]
NUMBER_LAYERS = 3
DECK_SOLID_LAYERS = 5              # solid white face over the black layers, no infill grid showing
WALL = 2.5
CORNER_R = 6.0
EDGE_GAP = 1.0                     # sweep of moving parts to walls
TONGUE_W, TONGUE_T = 9.0, 2.0      # spring cut into the deck, thinner than the deck
TONGUE_TIP, TONGUE_ROOT = 11.5, 40.0
TONGUE_SLOT = 0.6
BUMP_FROM, BUMP_TO = 12.5, 18.5    # radial extent of the V-ridge on the spring
PRELOAD = 0.25                     # spring pushes the ridge this far into a groove
RIDGE_TOP = W0 + GROOVE_DEPTH + PRELOAD   # ridge apex with the spring relaxed
RIDGE_H = 1.8                      # V part of the ridge; must exceed GROOVE_DEPTH
RIDGE_W = 2 * RIDGE_H / math.tan(math.radians(FLANK))
TUBE_HOLE_R = TUBE_R + 0.6
LABEL_SIZE = 8.0                   # hole numbers
CAPTION_SIZE = 6.0
CAPTION_Y = 46.0
PEG_R, PEG_H = 2.0, 2.4            # deck locating pegs (base) and stop legs

# --- Finger stop ----------------------------------------------------------------
STOP_HUB_R = 9.5
ARM_W = 8.0                        # inside the hole ring; trimmed around the holes
ARM_END = 36.5
LEG_FROM, LEG_TO, LEG_W = 38.0, 43.0, 6.0
STOP_LIFT = 0.6                    # arm clears the dial top; only the hub touches
FORK_TO, FORK_GAP, FORK_W = 21.0, 10.0, 2.0   # frame around the result digit (north)
READ_AT = 90.0                     # result is read at the north side of each dial

# --- Rim detent (v4) ----------------------------------------------------------------
# A blade spring on each stop presses a round nose into ten scallops in the dial's rim,
# beyond the stop where fingers don't go. The blade bends sideways and the nose slides
# along the layer lines of vertical walls, so nothing scrapes across layer steps, and it
# pushes the dial sideways instead of clamping it against the stop. rim_check() works out
# the force: it must pull a carried dial home from where the pin leaves it (4 deg short).
RIM_DETENT = True
SCALLOP_DEPTH, SCALLOP_HALF = 2.0, 9.0   # raised-cosine scallop: depth, half-width (deg)
NOSE_R = 2.0
NOSE_PRELOAD = 0.3                 # nose presses this far into a scallop
BLADE_IN, BLADE_T = 38.2, 0.9      # blade inner radius and thickness (2 lines)
BLADE_GAP = 0.6                    # blade bottom above the deck
NOSE_CHAMFER = 0.8                 # lead-in at the nose bottom, for pressing the stop on
PLA_E, PLA_MU = 3000.0, 0.25       # MPa along the printed lines; PLA on PLA friction
MIN_RIM_WALL = 1.5                 # dial rim between a scallop and a finger hole

# --- Derived layout --------------------------------------------------------------
SWEEP = PIN_AT + PIN_R             # outer radius of a pin disc's sweep
X_MAX = COL_X["ones"] + SWEEP + EDGE_GAP + WALL
X_MIN = COL_X["hundreds"] - DIAL_R - 1.5
Y_MAX = SWEEP + EDGE_GAP + WALL
Y_MIN = -Y_MAX
PEGS = [(-PITCH / 2, Y_MAX - 4.5), (PITCH / 2, Y_MAX - 4.5),
        (-PITCH / 2, Y_MIN + 4.5), (PITCH / 2, Y_MIN + 4.5),
        (X_MIN + 6.5, Y_MAX - 6.5), (X_MAX - 6.5, Y_MAX - 6.5),
        (X_MIN + 6.5, Y_MIN + 6.5), (X_MAX - 6.5, Y_MIN + 6.5)]

_FONT = FontProperties(family="DejaVu Sans", weight="bold")


def arm_angle(col):
    return LAND[col] + TURN[col] * STEP / 2


def tongue_angle(col):
    return arm_angle(col) + 180.0


def pin_angle(col):
    """Wheel-frame angle of the pin: it points at the next column (west) at digit 9.5."""
    return (180.0 - TURN[col] * 9.5 * STEP) % 360


def digit_angle(col, d):
    """World rotation of a column's wheel at digit d (wheel frame = world at 0)."""
    return TURN[col] * STEP * d


# --- Rim detent geometry ------------------------------------------------------------
def nose_angle(col):
    """World angle of the stop's detent nose: one digit beyond the stop arm. Like the arm
    it sits half way between two finger holes, so it meets the scallops between holes."""
    return arm_angle(col) + TURN[col] * STEP


def rim_r(deg):
    """Dial rim radius `deg` from a scallop centre (scallops every STEP)."""
    d = (np.asarray(deg, float) + STEP / 2) % STEP - STEP / 2
    dip = np.where(abs(d) < SCALLOP_HALF, (1 + np.cos(np.pi * d / SCALLOP_HALF)) / 2, 0.0)
    return DIAL_R - SCALLOP_DEPTH * dip


def dial_rim(col):
    """Dial outline (wheel frame) with the scallops half way between the finger holes."""
    th = np.arange(0.0, 360.0, 0.25)
    r = rim_r(th - (LAND[col] + STEP / 2))
    t = np.radians(th)
    return Polygon(np.column_stack([r * np.cos(t), r * np.sin(t)]))


def nose_seat(phi):
    """Radius of the nose centre resting on the rim, with the dial phi deg off a digit."""
    t = np.radians(np.arange(-25.0, 25.0, 0.02))
    r = rim_r(np.degrees(t) - phi)
    x, y = r * np.cos(t), r * np.sin(t)
    m = abs(y) < NOSE_R
    return float(np.max(x[m] + np.sqrt(NOSE_R ** 2 - y[m] ** 2)))


def nose_at():
    """Radius of the nose centre with the blade relaxed."""
    return nose_seat(0.0) - NOSE_PRELOAD


def blade_spring():
    """Blade stiffness (N/mm) at the nose, as a straight cantilever of the arc's length."""
    r_mid = BLADE_IN + BLADE_T / 2
    root = math.degrees((LEG_W / 2) / r_mid)
    length = math.radians(STEP - root) * r_mid
    height = STOP_TOP - (D1 + BLADE_GAP)
    k = 3 * PLA_E * (height * BLADE_T ** 3 / 12) / length ** 3
    return k, length, height


# --- 2D helpers ------------------------------------------------------------------
def circle(r, x=0.0, y=0.0, res=64):
    return Point(x, y).buffer(r, res)


def polar(r, deg, origin=(0.0, 0.0)):
    a = math.radians(deg)
    return origin[0] + r * math.cos(a), origin[1] + r * math.sin(a)


def radial_rect(r0, r1, width, deg, origin=(0.0, 0.0)):
    """Rectangle from radius r0 to r1 along direction deg, centred on that line."""
    shape = box(r0, -width / 2, r1, width / 2)
    shape = affinity.rotate(shape, deg, origin=(0, 0))
    return affinity.translate(shape, *origin)


def d_shape(r, flat, deg, grow=0.0, origin=(0.0, 0.0)):
    """Circle with one flat (a 'D'), the flat facing direction deg."""
    shape = circle(r + grow, res=64).intersection(box(-r - 5, -r - 5, flat + grow, r + 5))
    shape = affinity.rotate(shape, deg, origin=(0, 0))
    return affinity.translate(shape, *origin)


def rounded_rect(x0, y0, x1, y1, r):
    return box(x0 + r, y0 + r, x1 - r, y1 - r).buffer(r, 16)


def text_shape(s, height):
    """Bold text as a shapely shape; `height` is the height of a digit."""
    tp = TextPath((0, 0), s, size=10, prop=_FONT)
    shape = Polygon()
    for ring in tp.to_polygons():
        if len(ring) >= 3:
            shape = shape.symmetric_difference(Polygon(ring).buffer(0))
    k = height / TextPath((0, 0), "0", size=10, prop=_FONT).get_extents().height
    shape = affinity.scale(shape, k, k, origin=(0, 0))
    x0, y0, x1, y1 = shape.bounds
    return affinity.translate(shape, -(x0 + x1) / 2, -(y0 + y1) / 2)


def place(shape, x, y, deg=0.0):
    return affinity.translate(affinity.rotate(shape, deg, origin=(0, 0)), x, y)


# --- Carry shapes (wheel frame, centred on the axle) ------------------------------
def pin_disc(pin_deg):
    pin = circle(PIN_R, *polar(PIN_AT, pin_deg))
    neck = radial_rect(PIN_DISC_R - 4, PIN_AT, 2 * PIN_R, pin_deg)
    return unary_union([circle(PIN_DISC_R, res=128), pin, neck])


def star():
    s = circle(STAR_R, res=128)
    notches = [circle(NOTCH_R, *polar(NOTCH_AT, 18 + STEP * j), res=32) for j in range(10)]
    s = s.difference(unary_union(notches))
    return s.buffer(-STAR_TIP_ROUND, 32).buffer(STAR_TIP_ROUND, 32)


# --- 3D helpers -------------------------------------------------------------------
def prism(shape, z0, z1):
    shape = shape.buffer(0)
    geoms = list(shape.geoms) if hasattr(shape, "geoms") else [shape]
    meshes = [trimesh.creation.extrude_polygon(g, z1 - z0) for g in geoms if g.area > 1e-6]
    m = trimesh.util.concatenate(meshes)
    m.apply_translation([0, 0, z0])
    return m


def chamfered(shape, z0, z1, bottom=0.0, top=0.0):
    """Prism with a 45 deg chamfer of `bottom` / `top` mm on its lower / upper edges,
    outside edges and holes alike. Used on the bed-side face of every part."""
    meshes = []
    shape = shape.buffer(0).simplify(0.005)            # no duplicate or collinear points
    for poly in (shape.geoms if hasattr(shape, "geoms") else [shape]):
        poly = shapely.geometry.polygon.orient(poly, 1.0)  # exterior CCW, holes CW
        rings = [np.asarray(poly.exterior.coords)[:-1]] + [np.asarray(r.coords)[:-1] for r in poly.interiors]
        levels = ([(z0, bottom)] if bottom else []) + [(z0 + bottom, 0.0), (z1 - top, 0.0)] \
            + ([(z1, top)] if top else [])
        rings_at = [[_inset(r, c) for r in rings] for _, c in levels]
        for rs in rings_at:
            assert Polygon(rs[0], rs[1:]).is_valid, "chamfer too big for this outline"
        sizes = [len(r) for r in rings]
        per = sum(sizes)
        starts = np.cumsum([0] + sizes[:-1])
        verts = np.vstack([np.column_stack([np.vstack(rs), np.full(per, z)])
                           for rs, (z, _) in zip(rings_at, levels)])
        faces = []
        for k in range(len(levels) - 1):
            for s0, n in zip(starts, sizes):
                i = np.arange(n)
                a, b = k * per + s0 + i, k * per + s0 + (i + 1) % n
                faces += [np.column_stack([a, b, b + per]), np.column_stack([a, b + per, a + per])]
        faces.append(manifold3d.triangulate(rings_at[0])[:, ::-1])
        faces.append(manifold3d.triangulate(rings_at[-1]) + (len(levels) - 1) * per)
        m = trimesh.Trimesh(verts, np.vstack(faces), process=False)
        assert m.is_watertight and m.volume > 0, "chamfered prism is not a closed solid"
        meshes.append(m)
    return union(meshes)


def _inset(ring, c):
    """Move every vertex of a ring c mm into the material (mitred), for a chamfer."""
    if c == 0:
        return ring
    e1 = ring - np.roll(ring, 1, axis=0)
    e2 = np.roll(ring, -1, axis=0) - ring
    e1 /= np.linalg.norm(e1, axis=1)[:, None]
    e2 /= np.linalg.norm(e2, axis=1)[:, None]
    n1 = np.column_stack([-e1[:, 1], e1[:, 0]])   # left normal = into the material
    n2 = np.column_stack([-e2[:, 1], e2[:, 0]])
    return ring + c * (n1 + n2) / (1 + (n1 * n2).sum(axis=1))[:, None]


def union(meshes):
    meshes = [m for m in meshes if m is not None]
    return meshes[0] if len(meshes) == 1 else trimesh.boolean.union(meshes, engine="manifold")


def cut(mesh, tools):
    tools = [t for t in tools if t is not None]
    return trimesh.boolean.difference([mesh, *tools], engine="manifold") if tools else mesh


def v_prism(r0, r1, deg, z_base, depth, extra=0.5, top_flat=0.0, origin=(0.0, 0.0)):
    """Radial V-ridge from r0 to r1 at angle deg: apex `depth` above z_base, flanks at
    FLANK deg, extended `extra` below z_base so it overlaps the body it sits on/cuts."""
    t = math.tan(math.radians(FLANK))
    half = (depth + extra) / t
    tri = Polygon([(-half, -extra), (half, -extra), (top_flat / 2, depth), (-top_flat / 2, depth)])
    m = trimesh.creation.extrude_polygon(tri.buffer(0), r1 - r0)
    a = math.radians(deg)
    radial = np.array([math.cos(a), math.sin(a), 0.0])
    tangent = np.array([-math.sin(a), math.cos(a), 0.0])
    M = np.eye(4)
    M[:3, 0], M[:3, 1], M[:3, 2] = tangent, [0, 0, 1], radial
    M[:3, 3] = radial * r0 + [origin[0], origin[1], z_base]
    m.apply_transform(M)
    return m


def rotated(mesh, deg, origin):
    m = mesh.copy()
    m.apply_transform(trimesh.transformations.rotation_matrix(math.radians(deg), [0, 0, 1],
                                                              [origin[0], origin[1], 0]))
    return m


# --- Parts (assembly position, wheels at digit 0) -----------------------------------
def outline():
    return rounded_rect(X_MIN, Y_MIN, X_MAX, Y_MAX, CORNER_R)


def make_base():
    out = outline()
    ring = out.difference(out.buffer(-WALL, 16))
    # Front stays open so the gears can be watched: keep corner pieces and two pillars.
    ring = ring.difference(box(X_MIN + WALL + 8, Y_MIN - 1, X_MAX - WALL - 8, Y_MIN + WALL + 0.01))
    pads = [circle(4.5, x, y, 24) for x, y in PEGS]
    pillars = [rounded_rect(x - 4.5, Y_MIN, x + 4.5, Y_MIN + 9, 2) for x in (-PITCH / 2, PITCH / 2)]
    walls = unary_union([ring, *pads, *pillars]).intersection(out)
    parts = [chamfered(out, 0, FLOOR, bottom=FOOT), prism(walls, FLOOR - 0.01, D0)]
    parts += [prism(circle(PEG_R, x, y, 16), D0 - 0.01, D0 + PEG_H) for x, y in PEGS]
    for col in COLUMNS:
        x = COL_X[col]
        collar_top = A0 if col == "ones" else B0
        parts.append(prism(circle(BOSS_R, x), FLOOR - 0.01, collar_top))
        parts.append(prism(circle(POST_R, x), FLOOR - 0.01, POST_TOP))
    return union(parts)


def tongue_shape(col):
    return radial_rect(TONGUE_TIP, TONGUE_ROOT, TONGUE_W, tongue_angle(col), (COL_X[col], 0))


def make_deck():
    shape = outline()
    holes = []
    for col in COLUMNS:
        c = (COL_X[col], 0.0)
        holes.append(circle(TUBE_HOLE_R, *c))
        holes.append(circle(PEG_R + p2s.CLEARANCE_SLIDE, *polar((LEG_FROM + LEG_TO) / 2, arm_angle(col), c), 24))
        if not DETENT:
            continue
        slot = radial_rect(TONGUE_TIP - TONGUE_SLOT, TONGUE_ROOT, TONGUE_W + 2 * TONGUE_SLOT,
                           tongue_angle(col), c)
        holes.append(slot.difference(radial_rect(TONGUE_TIP, TONGUE_ROOT + 1, TONGUE_W,
                                                 tongue_angle(col), c)))
    holes += [circle(PEG_R + p2s.CLEARANCE_SNUG, x, y, 24) for x, y in PEGS]
    face_down = not DETENT
    top = D1 if face_down or ENGRAVED else D1 - DECK_TOP_DROP
    plate = chamfered(shape.difference(unary_union(holes)), D0, top,
                      bottom=0.0 if face_down else FOOT, top=FOOT if face_down else 0.0)
    if not DETENT:
        return cut(plate, [prism(deck_labels(col), D1 - LABEL_DEPTH, D1 + 1) for col in COLUMNS])
    # Springs are thinner than the deck (cut from the top), with a V-ridge on top.
    plate = cut(plate, [prism(tongue_shape(col), D0 + TONGUE_T, D1 + 1) for col in COLUMNS])
    raised = []
    for col in COLUMNS:
        c = (COL_X[col], 0.0)
        # Detent: a pedestal on the spring with a V-ridge on top, as wide as the pedestal.
        ped_top = RIDGE_TOP - RIDGE_H
        raised.append(prism(radial_rect(BUMP_FROM, BUMP_TO, RIDGE_W, tongue_angle(col), c),
                            D0 + TONGUE_T - 0.01, ped_top))
        raised.append(v_prism(BUMP_FROM, BUMP_TO, tongue_angle(col), ped_top, RIDGE_H,
                              extra=0.02, origin=c))
        if not ENGRAVED:
            raised.append(prism(deck_labels(col), top - 0.01, top + LABEL_H))
    deck = union([plate, *raised])
    if ENGRAVED:
        deck = cut(deck, [prism(deck_labels(col), D1 - LABEL_DEPTH, D1 + 1) for col in COLUMNS])
    return deck


def deck_labels(col):
    """Hole numbers 1-9 seen through the dial holes, and the column caption."""
    c = (COL_X[col], 0.0)
    labels = []
    for n in range(1, 10):
        a = LAND[col] - TURN[col] * STEP * n
        if DETENT:      # the two numbers either side of the spring move away from its slot
            off = (a - tongue_angle(col) + 180) % 360 - 180
            if abs(off) < STEP * 0.75:
                a += LABEL_NUDGE if off > 0 else -LABEL_NUDGE
        x, y = polar(HOLE_AT, a, c)
        labels.append(place(text_shape(str(n), LABEL_SIZE), x, y))
    labels.append(place(text_shape(CAPTION[col], CAPTION_SIZE), c[0], CAPTION_Y))
    return unary_union(labels)


def make_dial(col):
    """Dial in its wheel frame (digit 0), centred on X=Y=0."""
    holes = [circle(HOLE_D / 2, *polar(HOLE_AT, LAND[col] + STEP * j), 48) for j in range(10)]
    rim = dial_rim(col) if RIM_DETENT else circle(DIAL_R, res=128)
    face = rim.difference(unary_union(holes + [circle(BORE_R)]))
    dial = chamfered(face, W0, W1, top=FOOT)          # printed face down
    tube_bottom = (A0 if col == "ones" else B0) + TUBE_END_GAP
    tube = d_shape(TUBE_R, TUBE_FLAT, KEY_ANGLE).difference(circle(BORE_R))
    dial = union([dial, prism(tube, tube_bottom, W0 + 0.01)])
    digits = []
    for d in range(10):
        a = READ_AT - TURN[col] * STEP * d
        digits.append(place(text_shape(str(d), DIGIT_H), *polar(DIGIT_AT, a), a - 90))
    grooves = [v_prism(GROOVE_FROM, GROOVE_TO, tongue_angle(col) + STEP * j, W0, GROOVE_DEPTH)
               for j in range(10)] if DETENT else []      # for the deck springs (v1, v3)
    dots = [circle(DOT_R, *polar(DOT_AT, 270 + DOT_SPACING * (i - (DOTS[col] - 1) / 2)), 24)
            for i in range(DOTS[col])]
    relief = circle(RELIEF_TO, res=128).difference(circle(RELIEF_FROM, res=96))
    raised_numbers = DETENT and not ENGRAVED
    return cut(dial, [prism(unary_union(digits), W1 - ENGRAVE, W1 + 1), *grooves,
                      prism(unary_union(dots), W0 - 1, W0 + MARK_DEPTH),
                      prism(relief, W0 - 1, W0 + RELIEF_DEPTH) if raised_numbers else None])


def make_gear(col):
    """Carry wheel in its wheel frame, centred on X=Y=0. The top is engraved with the
    column's value, so it goes on the right post and the right way up (upside down the
    D-key still fits but the pin would be in the wrong place)."""
    bore = d_shape(TUBE_R, TUBE_FLAT, KEY_ANGLE, grow=p2s.CLEARANCE_SNUG)
    if col == "ones":
        gear = chamfered(pin_disc(pin_angle(col)).difference(bore), A0, A1, bottom=FOOT)
        mark_z, mark_r, mark_a = A1, 27.0, pin_angle(col) + 180
    elif col == "tens":
        disc = chamfered(pin_disc(pin_angle(col)).difference(bore), B0, B1, bottom=FOOT)
        gear = union([disc, prism(star().difference(bore), B1 - 0.01, A1)])
        ring = circle(PIN_AT + PIN_R + 2, res=128).difference(circle(GEAR_RELIEF_FROM, res=128))
        gear = cut(gear, [prism(ring, B1 - GEAR_RELIEF_DEPTH, B1 + 0.005)])
        mark_z, mark_r, mark_a = A1, 18.0, pin_angle(col) + 180
    else:
        st = chamfered(star().difference(bore), B0, B1, bottom=FOOT)
        gear = union([st, prism(circle(HUNDREDS_HUB_R).difference(bore), B1 - 0.01, A1)])
        mark_z, mark_r, mark_a = B1, 21.0, KEY_ANGLE + 180
    mark = place(text_shape(CAPTION[col], MARK_SIZE), *polar(mark_r, mark_a), mark_a - 90)
    return cut(gear, [prism(mark, mark_z - MARK_DEPTH, mark_z + 1)])


def make_stop(col, nose_back=0.0):
    """Finger stop in world position (it does not turn). Printed upside down.
    With RIM_DETENT it carries the blade spring; nose_back pulls the nose out that far
    (for the interference check, where it would otherwise press into the scallop)."""
    c = (COL_X[col], 0.0)
    arm = arm_angle(col)
    landing = unary_union([circle(HOLE_D / 2 + 0.2, *polar(HOLE_AT, a, c), 48)
                           for a in (LAND[col], LAND[col] + TURN[col] * STEP)])
    body = unary_union([radial_rect(0, HOLE_AT - HOLE_D / 2 - 0.5, ARM_W, arm, c),
                        radial_rect(0, ARM_END, 6.0, arm, c),
                        radial_rect(HOLE_AT + 2, LEG_TO, LEG_W, arm, c)]).difference(landing)
    rails = unary_union([radial_rect(POST_R, FORK_TO, FORK_W, READ_AT, (c[0] + dx, 0))
                         for dx in (-(FORK_GAP + FORK_W) / 2, (FORK_GAP + FORK_W) / 2)])
    hub = circle(STOP_HUB_R, *c)
    leg = radial_rect(LEG_FROM, LEG_TO, LEG_W, arm, c)
    peg = circle(PEG_R, *polar((LEG_FROM + LEG_TO) / 2, arm, c), 24)
    slab_bottom = W1 + STOP_LIFT       # everything above here is one slab; its top is the bed side
    stop = union([
        chamfered(unary_union([hub, body, rails, leg]), slab_bottom, STOP_TOP, top=FOOT),
        prism(hub, W1, slab_bottom + 0.01),
        prism(leg, D1, slab_bottom + 0.01),
        prism(peg, D1 - PEG_H, D1 + 0.01),
    ])
    if RIM_DETENT:
        stop = union([stop, blade(col, nose_back)])
    return cut(stop, [prism(circle(STOP_HOLE_R, *c, 48), W1 - 1, STOP_HOLE_TOP)])


def blade(col, nose_back=0.0):
    """Blade spring from the stop's leg round to the nose, full height from just above the
    deck to the stop's top (the bed side when printed), so every layer is anchored to the
    leg and nothing overhangs. The nose is a round lug with a lead-in at the bottom."""
    c = (COL_X[col], 0.0)
    arm, a1 = arm_angle(col), nose_angle(col)
    leg = radial_rect(LEG_FROM, LEG_TO, LEG_W, arm, c)
    lo, hi = sorted((arm, a1))
    t = np.radians(np.linspace(lo, hi, 96))
    r0, r1 = BLADE_IN, BLADE_IN + BLADE_T
    ring = np.vstack([np.column_stack([r0 * np.cos(t), r0 * np.sin(t)]),
                      np.column_stack([r1 * np.cos(t[::-1]), r1 * np.sin(t[::-1])])])
    strip = affinity.translate(Polygon(ring), *c)
    root = unary_union([leg, strip]).buffer(1.0, 16).buffer(-1.0, 16)    # filleted root
    strip = root.difference(leg.buffer(-0.01, join_style=2))
    z0 = D1 + BLADE_GAP
    r_nose = nose_at() + nose_back
    nose = unary_union([circle(NOSE_R, *polar(r_nose, a1, c), 48),
                        radial_rect(r_nose, r1, 2 * NOSE_R, a1, c)])
    return union([prism(strip, z0, STOP_TOP),
                  chamfered(nose, z0, STOP_TOP, bottom=NOSE_CHAMFER)])


# --- Checks -----------------------------------------------------------------------
def rim_check(verbose=True):
    """Rim detent forces, the dial phi deg off a digit (nose, blade and scallop as built).

    Torque from the blade's energy; sliding friction at the nose and at the post resists
    every motion. Returns (dead, capture): from dead to capture deg off a digit the blade
    turns the dial home on its own. Also returns the peak torque to click past a digit."""
    k, length, height = blade_spring()
    rest = nose_at()
    phis = np.arange(0.0, STEP / 2 + 1e-6, 0.1)
    push = np.array([nose_seat(p) for p in phis]) - rest              # blade deflection
    force = k * push
    torque = np.gradient(0.5 * k * push ** 2, np.radians(phis))     # N mm, back towards the digit
    normal = np.hypot(force, torque / DIAL_R)
    friction = PLA_MU * normal * DIAL_R + PLA_MU * force * POST_R
    home = torque - friction
    climb = float((abs(torque) + friction).max())
    assert (home > 0).any(), "rim detent never pulls the dial home"
    i = int(np.argmax(home > 0))
    j = i
    while j + 1 < len(phis) and home[j + 1] > 0:
        j += 1
    dead, capture = float(phis[i]), float(phis[j])
    stress = 3 * PLA_E * BLADE_T * push.max() / (2 * length ** 2)
    if verbose:
        print(f"rim detent: blade {BLADE_T} x {height:.1f} x {length:.1f} mm, {k:.2f} N/mm, "
              f"{force.min():.2f}-{force.max():.2f} N on the rim, {stress:.0f} MPa at full bend; "
              f"pulls the dial home from {dead:.1f} to {capture:.1f} deg off a digit; "
              f"{climb:.0f} N mm to click past (v3 deck springs about 65)")
    assert dead <= 1.5, "dial can rest too far off a digit"
    assert climb <= 40, "rim detent too stiff"
    assert stress <= 25, "blade bent too hard for PLA"
    return dead, capture


def carry_check(step=0.5, clearance=0.3, verbose=True, detent=None, capture=None):
    """Sweep the ones pin past the tens star in 2D (same shapes as the parts).

    The star is only pushed by the pin; once past half a digit the detent pulls it
    on to the next digit as far as the pin allows. Fails if it jams, if the star does
    not end exactly one digit on, or if the parked pin blocks the star (the tens dial
    must turn freely whenever the ones dial is at 9 or 0)."""
    drv_c, st_c = np.array([PITCH, 0.0]), np.array([0.0, 0.0])
    drv = pin_disc(180.0).intersection(circle(PIN_AT + PIN_R + 1).difference(circle(PIN_DISC_R - 6)))
    drv = affinity.translate(drv.intersection(box(-60, -20, -30, 20)), *drv_c)
    st = star()
    us = np.arange(STEP / 2, -STEP / 2 - 1e-6, -step)       # pin angle from the line of centres
    gs = np.arange(-6, STEP + 6 + 1e-6, step)
    drivers = [affinity.rotate(drv, u, origin=tuple(drv_c)) for u in us]
    stars = [affinity.rotate(st, g, origin=tuple(st_c)) for g in gs]
    drivers_a, stars_a = np.empty(len(drivers), object), np.empty(len(stars), object)
    drivers_a[:], stars_a[:] = drivers, stars
    dist = shapely.distance(drivers_a[:, None], stars_a[None, :])
    ok = dist >= clearance

    def sweep(detent):
        g, path = int(np.argmin(abs(gs))), []
        for i, u in enumerate(us):
            if not ok[i, g]:            # the pin pushes the star forward
                nxt = next((j for j in range(g, len(gs)) if ok[i, j]), None)
                if nxt is None:
                    raise AssertionError(f"carry jams with the pin {u:.1f} deg from the line of centres")
                g = nxt
            if detent:                  # past half a digit the detent pulls it on, as far as the pin allows
                target = STEP if gs[g] >= STEP / 2 else 0.0
                while gs[g] != target and ok[i, g + (1 if gs[g] < target else -1)]:
                    g += 1 if gs[g] < target else -1
            path.append((u, gs[g]))
        return path

    detent = (DETENT or RIM_DETENT) if detent is None else detent
    pushed = max(gg for _, gg in sweep(detent=False))
    if capture is not None:
        assert STEP - pushed <= capture - 1.5, "the rim detent can't pull a carried dial home"
    path = sweep(detent=detent)
    g = int(np.argmin(abs(gs - path[-1][1])))
    parked = ok[0].all() and ok[-1].all()
    contact = [u for u, gg in path if gg > 0]
    if not detent:
        # No spring: the carried wheel stays where the pin leaves it. In a double carry
        # (99 + 1) the tens only turns that far, so its pin stops early: the hundreds
        # star must still be pushed all the way by then, not left half a digit on.
        u_stop = STEP / 2 - pushed
        ripple = max(gg for u, gg in path if u >= u_stop)
        if verbose:
            print(f"carry (no detent): pin pushes the star {pushed:.1f} deg and leaves it there, "
                  f"{STEP - pushed:.1f} deg short of a full digit; double carry reaches {ripple:.1f} deg; "
                  f"free when parked: {'yes' if parked else 'NO'}")
        assert pushed >= STEP - 6, "without the detent the carry stops too far short"
        assert ripple >= pushed - 0.5, "a double carry would stop half way"
        assert parked, "the parked pin blocks the next dial"
        return path
    if verbose:
        print(f"carry: pin pushes the star {pushed:.1f} deg on its own (needs > {STEP / 2:.0f}), "
              f"ends at {gs[g]:.1f} deg; engaged from {contact[0]:+.1f} to "
              f"{next(u for u, gg in path if gg >= STEP):+.1f} deg of the ones dial's 36 deg step; "
              f"free when parked: {'yes' if parked else 'NO'}")
    assert gs[g] == STEP, "carry does not advance exactly one digit"
    assert pushed >= STEP / 2 + 6, "pin does not push the star clearly past half a digit"
    assert parked, "the parked pin blocks the next dial"
    return path


def interference_check(states):
    """Volumes where parts overlap, for several dial states (digits hundreds, tens, ones)."""
    static = {"base": BASE, "deck": DECK}
    problems = []
    for state in states:
        moving = {}
        for col, d in zip(COLUMNS, state):
            c = (COL_X[col], 0.0)
            moving[f"gear-{col}"] = rotated(GEARS[col], digit_angle(col, d), c)
            moving[f"dial-{col}"] = rotated(DIALS[col], digit_angle(col, d), c)
        parts = {**static, **moving, **{f"stop-{c}": CHECK_STOPS[c] for c in COLUMNS}}
        names = list(parts)
        for i, a in enumerate(names):
            for b in names[i + 1:]:
                if {a.split("-")[0], b.split("-")[0]} == {"dial", "deck"}:
                    continue  # detent ridge presses into the groove by design
                ma, mb = parts[a], parts[b]
                if not _boxes_overlap(ma.bounds, mb.bounds):
                    continue
                v = trimesh.boolean.intersection([ma, mb], engine="manifold").volume
                if v > 0.01:
                    problems.append(f"{state}: {a} and {b} overlap by {v:.2f} mm3")
    for p in problems:
        print("  INTERFERENCE", p)
    assert not problems, "parts collide"
    print(f"interference: none in {len(states)} dial states")


def _boxes_overlap(a, b):
    return bool(np.all(a[0] < b[1]) and np.all(b[0] < a[1]))


# --- Build ------------------------------------------------------------------------
def to_print(mesh, flip=False):
    m = mesh.copy()
    if flip:
        m.apply_transform(trimesh.transformations.rotation_matrix(math.pi, [1, 0, 0]))
    lo, hi = m.bounds
    m.apply_translation([-(lo[0] + hi[0]) / 2, -(lo[1] + hi[1]) / 2, -lo[2]])
    return m


BASE = DECK = None
DIALS, GEARS, STOPS, CHECK_STOPS = {}, {}, {}, {}

if __name__ == "__main__":
    assert TUBE_R + 0.6 <= DOT_AT - DOT_R and DOT_AT + DOT_R <= min(GROOVE_FROM, TONGUE_TIP) - 0.2, "dial dots hit the tube or the detent"
    assert RELIEF_FROM >= max(GROOVE_TO, BUMP_TO) + 1.0, "dial relief cuts into the detent"
    assert RELIEF_FROM + 1 < HOLE_AT - LABEL_SIZE / 2 and HOLE_AT + LABEL_SIZE / 2 < RELIEF_TO - 1, "relief misses the deck numbers"
    assert DIAL_R - RELIEF_TO >= p2s.MIN_WALL and DIAL_T - RELIEF_DEPTH - ENGRAVE >= 2.0, "dial too thin at the relief"
    assert DETENT or (round(LABEL_DEPTH / p2s.LAYER_HEIGHT, 6).is_integer() and DECK_SOLID_LAYERS * p2s.LAYER_HEIGHT >= LABEL_DEPTH), "deck numbers must end on a layer, under a solid face"
    assert STAR_R + 0.5 <= GEAR_RELIEF_FROM <= PITCH - PIN_DISC_R - 0.5, "gear relief must clear the star and cover the overlap"
    assert LAYER - GEAR_RELIEF_DEPTH >= 4.5, "tens pin too short for the hundreds star"
    assert not (DETENT and ENGRAVED) or not any(
        deck_labels(col).buffer(1.0).intersects(tongue_shape(col).buffer(TONGUE_SLOT)) for col in COLUMNS), \
        "an engraved number runs into a spring slot"
    assert not (DETENT and ENGRAVED) or DECK_SOLID_LAYERS * p2s.LAYER_HEIGHT >= LABEL_DEPTH, "white face too thin over the black layers"
    assert not DETENT or ENGRAVED or (DECK_T - DECK_TOP_DROP >= TONGUE_T + 0.4 and PEG_H - DECK_TOP_DROP >= 1.5), "lowered deck too thin for the springs or stop pegs"
    if RIM_DETENT:
        assert BLADE_T >= p2s.MIN_WALL, "blade too thin to print"
        assert BLADE_IN - DIAL_R >= 1.0, "blade rubs the dial rim"
        for col in COLUMNS:
            holes = unary_union([circle(HOLE_D / 2, *polar(HOLE_AT, LAND[col] + STEP * j), 48)
                                 for j in range(10)])
            assert dial_rim(col).exterior.distance(holes) >= MIN_RIM_WALL, "scallop too close to a finger hole"
            assert (nose_angle(col) - LAND[col] - STEP / 2) % STEP < 1e-9, "nose misses the scallops"
            (x0, y0, _), (x1, y1, _) = blade(col).bounds
            assert outline().buffer(-1.0).contains(box(x0, y0, x1, y1)), "blade sticks out past the deck"
    assert p2s.fits_on_plate(X_MAX - X_MIN, Y_MAX - Y_MIN, STOP_TOP), "base does not fit the plate"
    assert TUBE_FLAT - BORE_R >= p2s.MIN_WALL, "dial tube too thin at the flat"
    assert PIN_DISC_R + STAR_R + ROOT_GAP <= PITCH + 1e-9
    assert NOTCH_R - PIN_R >= 0.6, "pin needs play in the notches"
    for z in (B0, B1, A0, A1, D0, D1, W0, W1, STOP_TOP):
        assert abs(z / p2s.LAYER_HEIGHT - round(z / p2s.LAYER_HEIGHT)) < 1e-6, f"z={z} not on a layer"
    print(f"footprint {X_MAX - X_MIN:.1f} x {Y_MAX - Y_MIN:.1f} mm, height {STOP_TOP:.1f} mm")

    if "--no-check" not in sys.argv:
        capture = rim_check()[1] if RIM_DETENT else None
        carry_check(capture=capture)

    BASE, DECK = make_base(), make_deck()
    for col in COLUMNS:
        DIALS[col] = make_dial(col)
        DIALS[col].apply_translation([COL_X[col], 0, 0])
        GEARS[col] = make_gear(col)
        GEARS[col].apply_translation([COL_X[col], 0, 0])
        STOPS[col] = make_stop(col)
        # nose pulled clear of the scallop it presses into (by NOSE_PRELOAD) at every digit
        CHECK_STOPS[col] = make_stop(col, nose_back=NOSE_PRELOAD + 0.05) if RIM_DETENT else STOPS[col]

    if "--no-check" not in sys.argv:
        interference_check([(0, 0, 0), (9, 9, 9), (1, 2, 3), (5, 5, 5), (8, 7, 4), (6, 4, 6)])

    show = dict(zip(COLUMNS, (1, 2, 3)))
    preview = [BASE, DECK, *STOPS.values()]
    for col in COLUMNS:
        c = (COL_X[col], 0.0)
        preview += [rotated(GEARS[col], digit_angle(col, show[col]), c),
                    rotated(DIALS[col], digit_angle(col, show[col]), c)]

    parts = {"base": to_print(BASE), "deck": to_print(DECK, flip=not DETENT)}
    for col in COLUMNS:
        parts[f"dial-{col}"] = to_print(DIALS[col], flip=True)
        parts[f"gear-{col}"] = to_print(GEARS[col])
        parts[f"stop-{col}"] = to_print(STOPS[col], flip=True)
    reports = export(parts, __file__)
    export({"assembly-preview": trimesh.util.concatenate(preview)}, __file__)

    if "--no-slice" not in sys.argv:
        from printkit.slice import slice_to_3mf

        out = Path(__file__).resolve().parent / "out"
        # grouped by colour: box white, hands black, gears and dials orange. Dials get
        # their own plate so a colour change for the digits doesn't stripe the gears.
        plates = {"base": ["base"], "deck": ["deck"],
                  "hands": [f"stop-{col}" for col in COLUMNS],
                  "gears": [f"gear-{col}" for col in COLUMNS],
                  "gear-tens": ["gear-tens"],          # to replace just the tens gear (v3 relief)
                  "dials": [f"dial-{col}" for col in COLUMNS],
                  "dial-tens": ["dial-tens"], "stop-tens": ["stop-tens"]}   # v4 test pair
        for plate, names in plates.items():
            kw = {}
            if plate == "deck" and DETENT and ENGRAVED:   # face up: black floors under a white face
                z_floor = round(DECK_T - LABEL_DEPTH, 2)          # top of the layer the numbers stand on
                z_black = round(z_floor - (NUMBER_LAYERS - 1) * p2s.LAYER_HEIGHT, 2)
                kw = dict(colours=DECK_COLOURS,
                          colour_changes=[(z_black, 2), (round(z_floor + p2s.LAYER_HEIGHT, 2), 1)],
                          process_overrides={"top_shell_layers": str(DECK_SOLID_LAYERS)})
            elif plate == "deck" and DETENT:          # face up: black from the first layer above the deck
                kw = dict(colours=DECK_COLOURS,
                          colour_changes=[(round(DECK_T - DECK_TOP_DROP + p2s.LAYER_HEIGHT, 2), 2)])
            elif plate == "deck":
                z_black = round(LABEL_DEPTH + p2s.LAYER_HEIGHT, 2)      # first layer roofing the numbers
                z_white = round(z_black + NUMBER_LAYERS * p2s.LAYER_HEIGHT, 2)
                kw = dict(colours=DECK_COLOURS, colour_changes=[(z_black, 2), (z_white, 1)],
                          process_overrides={"bottom_shell_layers": str(DECK_SOLID_LAYERS)})
            print(slice_to_3mf([out / f"{n}.stl" for n in names], out / f"{plate}.gcode.3mf", **kw))
