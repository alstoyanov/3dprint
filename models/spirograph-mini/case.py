"""The mini spirograph's flat case: a box, and a drawing board that is also its sliding lid.

    box     all ten wheels in pairs in five pockets, two ring plates on top of them
    board   holds one ring plate with four spring clips. An A5 sheet goes in from the
            front, between the ribs and under the ring; pushing the ring down until it
            clicks clamps the sheet. The board slides into the box from the front.

Built by model.py. Units are millimetres, Z up, both parts in print orientation.
"""

from __future__ import annotations

import math

import manifold3d
import numpy as np
import trimesh
from shapely import affinity
from shapely.geometry import Point, Polygon, box
from shapely.ops import unary_union

import model as M
from printkit import p2s

LAYER = M.LAYER
IN = M.PLATE / 2 + 0.25      # half the inside width of box and board

# --- Board ---------------------------------------------------------------------
FLOOR = 2.0
BOARD_H = FLOOR + M.RING_H   # ring flush with the side walls
SIDE = 3.0                   # side walls
BOARD_X = IN + SIDE
BOARD_Y = IN + 4.0             # half depth
BLADE = 1.26                 # spring clip: part of the wall, cut free from the floor
BLADE_SPAN = 44.0
SLIT = 0.8
BUMP = 0.8                   # sticks in 0.55 mm past the ring plate's edge
BUMP_UNDER = 1.0             # slope of its under side: mm out per mm up (2 = flatter, holds harder)
BUMP_Z = FLOOR + 1.6         # ring grooves sit a little higher, so the clips press down
TONGUE = 3.0                 # 45 degree tongue along both sides, for the box's rails
GRIP_W, GRIP_D = 40.0, 13.0  # notch to push the ring up from below

# --- Box -----------------------------------------------------------------------
BOX_FLOOR = 1.6
POCKET_H = 6.4               # two wheels
TRAY_Z = BOX_FLOOR + POCKET_H
STEP_Z = BOX_FLOOR + M.WHEEL_H + 0.2     # ledge under the upper wheel
SHELF_Z = TRAY_Z + 2 * M.RING_H + 0.4   # the board slides on this
RAIL_GAP = 0.3
RAIL_X = IN + 9.5              # outside of the rails
BODY_X = IN + 4.0              # outside of the box lower down
BOX_FRONT, BOX_BACK = -BOARD_Y, BOARD_Y + 3.0
STOP_H = 1.8                 # below the board's floor, so paper can pass over it
RIDGE_H = 0.8                # the board clicks over this when it is all the way in
RIDGE_Y, RIDGE_X = -BOARD_Y + 2.5, (27.0, 47.0)
NOTCH_W = 50.0               # in the front, to get the rings out
POCKET_GAP = 0.8             # round the wheels
# (lower, upper wheel, x, y), from a search for the roomiest arrangement
POCKETS = [((52, 60), 29.7, -32.6), ((45, 48), -41.2, 22.2), ((36, 40), -46.4, -46.4),
           ((30, 36), 49.2, 39.7), ((24, 24), 4.1, 57.8)]
SCOOP_D = 18.0


def tip_d(teeth):
    return M.MODULE * teeth + 2 * M.WHEEL_ADD


def rounded(x0, y0, x1, y1, r):
    return box(x0, y0, x1, y1).buffer(-r).buffer(r, 16)


def both_sides(shape):
    return shape.union(affinity.scale(shape, -1, 1, origin=(0, 0)))


def build(height, at):
    return M.stack(round(height / LAYER), lambda i: at((i + 0.5) * LAYER))


def make_board(bump_z=BUMP_Z, under=BUMP_UNDER, label=None):
    """label: a letter engraved beside a clip, for test pieces."""
    letter = affinity.translate(M.text(label, 8.0), IN - 10, M.CLIP_AT[1]) if label else None
    clips = [(y - BLADE_SPAN / 2, y + BLADE_SPAN / 2) for y in M.CLIP_AT]
    beside = unary_union([box(IN + BLADE, a, BOARD_X + TONGUE + 1, b) for a, b in clips])
    slits = unary_union([box(IN - SLIT, a, IN, b) for a, b in clips])
    ribs = unary_union([M.rib(IN, y, 1) for y in M.RIB_AT])
    wall = box(IN, -BOARD_Y, BOARD_X, BOARD_Y)
    grips = unary_union([affinity.scale(Point(0, y).buffer(1, 48), GRIP_W / 2, GRIP_D + 5, origin=(0, y))
                         for y in (-BOARD_Y - 5, BOARD_Y + 5)])
    ridge_slots = both_sides(box(RIDGE_X[0] - 1, RIDGE_Y - 1.3, RIDGE_X[1] + 1, RIDGE_Y + 1.3))

    def at(z):
        edge = max(M.CHAMFER - z, 0)
        side = wall
        if z < TONGUE:
            side = side.union(box(IN, -BOARD_Y, BOARD_X + TONGUE - max(z, 2 * M.CHAMFER - z), BOARD_Y))
        bump = BUMP - ((bump_z - z) * under if z < bump_z else z - bump_z)
        if bump > 0:
            side = side.union(unary_union([box(IN - bump, y - M.CLIP_W / 2, IN + 0.1, y + M.CLIP_W / 2)
                                           for y in M.CLIP_AT]))
        side = side.union(ribs).difference(beside)
        if z < FLOOR:
            shape = both_sides(side.union(box(0, -BOARD_Y, IN + 0.1, BOARD_Y)).difference(slits)).difference(grips)
        else:
            shape = both_sides(side)
        frame = rounded(-BOARD_X - TONGUE, -BOARD_Y + edge, BOARD_X + TONGUE, BOARD_Y - edge, 1.5)
        shape = shape.intersection(frame)
        if letter is not None and FLOOR - M.ENGRAVE < z < FLOOR:
            shape = shape.difference(letter)
        return shape.difference(ridge_slots) if z < RIDGE_H + 0.2 else shape

    return build(BOARD_H, at)


def scoops():
    """A finger hole at the edge of each pocket, where it is furthest from the others."""
    discs = [Point(x, y).buffer(tip_d(big) / 2 + POCKET_GAP, 48) for (_, big), x, y in POCKETS]
    room = box(-IN + 1, -IN + 1, IN - 1, IN - 1)
    found = []
    for i, ((_, big), x, y) in enumerate(POCKETS):
        others = unary_union([d for j, d in enumerate(discs) if j != i] + found)
        r = tip_d(big) / 2 + 2
        spots = [Point(x + r * math.cos(a), y + r * math.sin(a)).buffer(SCOOP_D / 2, 24)
                 for a in np.arange(0, 2 * math.pi, math.pi / 36)]
        spots = [s for s in spots if room.contains(s)]
        found.append(max(spots, key=lambda s: s.distance(others) - 0.1 * s.intersection(others).area))
    return found


def rails(h):
    """What holds the board, at height h above the shelf it slides on: rails, stop, ridge."""
    rail = box(BOARD_X + TONGUE - h + RAIL_GAP * math.sqrt(2), BOX_FRONT, RAIL_X, BOX_BACK)
    shape = both_sides(rail)
    if h < STOP_H:
        shape = shape.union(box(-RAIL_X, BOARD_Y + 0.3, RAIL_X, BOX_BACK))
    if h < RIDGE_H:
        w = 0.3 + RIDGE_H - h
        shape = shape.union(both_sides(box(RIDGE_X[0], RIDGE_Y - w, RIDGE_X[1], RIDGE_Y + w)))
    return shape


def make_box():
    fingers = scoops()
    upper, lower, labels = [], [], []
    for ((small, big), x, y), finger in zip(POCKETS, fingers):
        upper.append(Point(x, y).buffer(tip_d(big) / 2 + POCKET_GAP, 64))
        lower.append(Point(x, y).buffer(tip_d(small) / 2 + POCKET_GAP, 64))
        labels += [affinity.translate(M.text(str(big), 7.0), x, y + 6),
                   affinity.translate(M.text(str(small), 7.0), x, y - 6)]
    fingers, upper, lower, labels = map(unary_union, (fingers, upper, lower, labels))
    inside = rounded(-IN, -IN, IN, IN, 3.0)
    notch = box(-NOTCH_W / 2, BOX_FRONT - 1, NOTCH_W / 2, -IN + 1)

    def at(z):
        # Straight up, then flaring out at 45 degrees to the rails: an edge to hold it by.
        x = min(RAIL_X, max(BODY_X, RAIL_X - (SHELF_Z - z)))
        edge = max(M.CHAMFER - z, 0)
        body = rounded(-x + edge, BOX_FRONT + edge, x - edge, BOX_BACK - edge, 4.0)
        if z < BOX_FLOOR:
            return body.difference(labels) if z > BOX_FLOOR - M.ENGRAVE else body
        if z < TRAY_Z:
            return body.difference((lower if z < STEP_Z else upper).union(fingers))
        if z < SHELF_Z:
            return body.difference(inside.union(notch))
        return rails(z - SHELF_Z).intersection(body)

    return build(SHELF_Z + TONGUE, at)


PARTS = {"case-box": make_box, "case-board": make_board}


# --- Fit test --------------------------------------------------------------------
def piece(mesh, lo, hi):
    """The part of a mesh inside a box."""
    m = as_manifold(mesh)
    lo, hi = np.array(lo, float), np.array(hi, float)
    out = (m ^ manifold3d.Manifold.cube(hi - lo).translate(lo)).to_mesh()
    return trimesh.Trimesh(np.asarray(out.vert_properties)[:, :3], np.asarray(out.tri_verts))


def as_manifold(mesh):
    return manifold3d.Manifold(manifold3d.Mesh(np.asarray(mesh.vertices, np.float32),
                                               np.asarray(mesh.faces, np.uint32)))


def make_test(parts):
    """One clip, one corner of a ring plate and one end of a rail, cut out of the real parts."""
    pieces = [piece(parts["case-board"], (57, 6, -1), (130, 120, 50)),
              piece(parts["ring-round-72"], (57, 6, -1), (130, 120, 50)),
              piece(parts["case-box"], (IN - 8, 40, SHELF_Z - 5.6), (130, 120, 50))]
    x = 0.0
    for p in pieces:
        p.apply_translation(-p.bounds[0] + (x, 0, 0))
        x = p.bounds[1][0] + 6
    return trimesh.util.concatenate(pieces)


# Clips to try. A is the board's own clip. B sits 0.2 mm higher, so it relaxes completely
# once the ring is down instead of still pushing on it. C is B with a flatter under side.
CLIP_TESTS = {"B": (BUMP_Z + 0.2, 1.0), "C": (BUMP_Z + 0.2, 2.0)}


def make_clip_test():
    """Edges of the board with other clips, for the ring corner of an earlier case test."""
    pieces, x = [], 0.0
    for label, (bump_z, under) in CLIP_TESTS.items():
        p = piece(make_board(bump_z, under, label), (57, 6, -1), (130, 120, 50))
        p.apply_translation(-p.bounds[0] + (x, 0, 0))
        x = p.bounds[1][0] + 6
        pieces.append(p)
    return trimesh.util.concatenate(pieces)
