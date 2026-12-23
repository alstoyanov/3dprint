"""Phone dock in two parts: a back door for the projector box, and a phone bay that slides onto it.

  back-door   covers the box's back end, with the window for the flash. Clamps onto the box,
              so it also keeps stored plates in when the projector is put away. A shelf at
              its foot is the phone's floor; a rail along the shelf's back edge holds the bay.
  phone-bay   tall back wall and a left end, open at the top and on the right. Slides onto
              the rail from the right. A curved spring presses the phone (5 to 17 mm thick)
              flat against the window. Small enough to store inside the box, on the plates.

Both fit the existing box from model.py; the older phone-holder there still works too.

Run:  python models/shadow-projector/dock.py [--slice]
Axes (in use, and also the print orientation of both parts): Z up, +Y towards the box and
the wall, +X to the user's right when standing behind the projector. Y = 0 is where the
box's back end touches the door, X = 0 the box's axis. The bay is exported standing on its
own bottom, which in use sits on the shelf (Z = SHELF_T).
"""

import sys
from pathlib import Path

import numpy as np
import trimesh
from shapely.geometry import LineString, Polygon, box as rect
from shapely.ops import unary_union

import model as M
from printkit import p2s
from printkit.build import export

LW = p2s.LINE_WIDTH

# --- Door ------------------------------------------------------------------------------------
DOOR_T = M.PANEL_T        # same as the old holder, so the LED to plate distance stays 120 mm
SHELF_T = M.FLOOR_T       # phone's floor; same height as the old holder, same flash heights

# Grip on the box: each side wall is clamped between a plug side inside and a flange outside.
GRIP_Z = (25.0, 75.0)     # height range of the plug sides and flanges
PLUG_D = 10.0             # how far the plug goes into the box (stored plates need 99 of 112)
PLUG_T = 2.5
PLUG_GAP = p2s.CLEARANCE_SNUG
LEDGE_D = 6.0             # top ledge of the plug; short, so its sloped underside clears the window
FLANGE_L = 18.0           # outside the box, so it can be long and springy
FLANGE_T = 4 * LW         # 1.68
FLANGE_GAP = 0.2
BUMP = 0.5                # bump on each flange reaches this far inside the box's outer face
STEEP = 1.1               # undersides rise 1.1 per 1 (48 deg): no support needed

# Rail along the back of the shelf, a dovetail the bay slides onto sideways.
RAIL_Y = -28.0            # centre line
RAIL_NECK, RAIL_TOP, RAIL_H = 3.0, 6.0, 5.0   # widths at bottom and top, height (flanks 17 deg)
FIT = 0.3                 # sliding gap (the rail's flanks print in 0.2 mm steps)

# --- Phone bay -------------------------------------------------------------------------------
CHANNEL = 20.0            # door to back wall
BAY_X = (-44.0, 44.0)     # 88 long: fits across the box (90.5) and can't slide past its plate rails
BAY_H = 72.0              # back wall above the shelf; the narrowest phone (67 mm) can't tip over it
BACK_T = 6 * LW           # 2.52
END_T = 6 * LW            # left end; the phone's camera end can go to 41.5 left of the window
BASE_H = RAIL_H + 4.0     # thick bottom of the back wall, round the rail
BASE_BACK = RAIL_Y - RAIL_TOP / 2 - 3.5

# Spring: a curved leaf fixed at its left end; the right end rests on the back wall and
# slides along it as the leaf flattens. Pressing at its middle, it pushes straight at the
# window, so the phone can still be slid sideways.
SPRING_X = (-38.0, 32.0)  # ends of the leaf
SPRING_REACH = 15.0       # free leaf's front, from the back wall (5 mm gap to the door)
SPRING_T = 2 * LW         # 0.84
SPRING_TOP = 64.0         # pressing up to here above the shelf; a ramp on top for dropping the phone in
SPRING_END_GAP = 0.8      # free end to back wall, so it doesn't print stuck to it

# --- Derived ---------------------------------------------------------------------------------
PLUG_X = M.INNER / 2 - PLUG_GAP              # outer face of a plug side
FLANGE_X = M.OUTER / 2 + FLANGE_GAP          # inner face of a flange
DOOR_X = FLANGE_X + FLANGE_T                 # door's side edges
TOP_Z = M.OUTER - M.WALL - PLUG_GAP          # top of the plug's top ledge
Y_BACK = -DOOR_T - CHANNEL                   # inner face of the bay's back wall
SHELF_BACK = BASE_BACK                       # the shelf reaches as far back as the bay


# --- Helpers ---------------------------------------------------------------------------------
def prism(shape, z0, z1):
    """Plan shape (X, Y) from z0 to z1."""
    ms = []
    for g in getattr(shape, "geoms", [shape]):
        if g.is_empty:
            continue
        m = trimesh.creation.extrude_polygon(g, z1 - z0)
        m.apply_translation([0, 0, z0])
        ms.append(m)
    return trimesh.util.concatenate(ms) if len(ms) > 1 else ms[0]


def side_prism(profile, x0, x1):
    """Side profile (Y, Z) from x0 to x1."""
    m = trimesh.creation.extrude_polygon(profile, x1 - x0)          # (y, z, x)
    m.apply_transform(np.array([[0, 0, 1, x0], [1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 0, 1.0]]))
    return m


def front_prism(profile, y0, y1):
    """Front profile (X, Z) from y1 back to y0 (y0 < y1)."""
    m = trimesh.creation.extrude_polygon(profile, y1 - y0)          # (x, z, -y)
    m.apply_transform(np.array([[1, 0, 0, 0], [0, 0, -1, y1], [0, 1, 0, 0], [0, 0, 0, 1.0]]))
    return m


def chamfer_bottom(mesh, outline, z0=0.0):
    """0.5 mm chamfer round the outside of the face resting on the build plate at z0."""
    e = M.EDGE
    keep = trimesh.util.concatenate([prism(outline.buffer(-e, join_style=2), z0, z0 + 0.01),
                                     prism(outline, z0 + e - 0.01, z0 + e)]).convex_hull
    keep = trimesh.boolean.union([keep, trimesh.creation.box(bounds=[[-300, -100, z0 + e - 0.005], [300, 100, 300]])])
    return trimesh.boolean.intersection([mesh, keep])


def window():
    w, (zb, zt), c = M.WINDOW_W / 2, M.WINDOW_Z, M.WINDOW_CUT
    return Polygon([(-w, zb), (w, zb), (w, zt - c), (w - c, zt), (-w + c, zt), (-w, zt - c)])


def rail_profile(grow=0.0):
    """Dovetail (Y, Z) standing on the shelf, wider at the top."""
    n, t, z0, z1 = RAIL_NECK / 2 + grow, RAIL_TOP / 2 + grow, SHELF_T - 0.5, SHELF_T + RAIL_H + grow
    return Polygon([(RAIL_Y - n, z0), (RAIL_Y + n, z0), (RAIL_Y + t, z1), (RAIL_Y - t, z1)])


# --- Back door -------------------------------------------------------------------------------
def grip_side(s, bump=BUMP):
    """Plug side and flange on the right (s = 1) or left (s = -1)."""
    z0, z1 = GRIP_Z
    # Plug side: inside the box, with a lead-in on its outer tip.
    prof = Polygon([(-0.5, z0), (PLUG_D, z0 + STEEP * PLUG_D), (PLUG_D, z1), (-0.5, z1)])
    xa, xb = sorted((s * (PLUG_X - PLUG_T), s * PLUG_X))
    side = side_prism(prof, xa, xb)
    lead = Polygon([(s * (PLUG_X + 0.1), PLUG_D - 0.9), (s * (PLUG_X + 0.1), PLUG_D + 0.1),
                    (s * (PLUG_X - 0.9), PLUG_D + 0.1)])
    side = trimesh.boolean.difference([side, prism(lead, z0 - 1, z1 + 1)])
    # Flange: outside the box, springs out over the bump.
    prof = Polygon([(-0.5, z0), (FLANGE_L, z0 + STEEP * FLANGE_L), (FLANGE_L, z1), (-0.5, z1)])
    xa, xb = sorted((s * FLANGE_X, s * DOOR_X))
    flange = side_prism(prof, xa, xb)
    apex = M.OUTER / 2 - bump
    knob = Polygon([(s * (FLANGE_X + 0.1), FLANGE_L - 7.0), (s * apex, FLANGE_L - 4.5),
                    (s * apex, FLANGE_L - 3.5), (s * (FLANGE_X + 0.1), FLANGE_L - 0.3)])
    xa, xb = sorted((s * (apex - 1), s * DOOR_X))
    knob = trimesh.boolean.intersection([prism(knob, z0, z1), side_prism(prof, xa, xb)])
    return [side, flange, knob]


def grip_parts():
    parts = grip_side(-1) + grip_side(1)
    # Top ledge: keeps the door from dropping when the box is carried.
    zt = TOP_Z
    prof = Polygon([(-0.5, zt), (LEDGE_D - 0.8, zt), (LEDGE_D, zt - 0.8), (LEDGE_D, zt - 3),
                    (-0.5, zt - 3 - STEEP * (LEDGE_D + 0.5))])
    parts.append(side_prism(prof, -(PLUG_X - 1), PLUG_X - 1))
    return parts


# --- Grip test ---------------------------------------------------------------------------------
GRIP_TESTS = (0.3, 0.5, 0.7)   # bump sizes; the pieces carry 1, 2, 3 dots
TEST_TAB = 10.0                # plain end to hold and to carry the dots


def make_grip_test(bump, dots):
    """The door's right edge, GRIP_Z high: push it onto one side wall of the box.

    Lies on the door's back face for printing, like a strip cut out of the door.
    """
    z0, z1 = GRIP_Z
    xa = PLUG_X - PLUG_T - 2.0
    plate = front_prism(rect(xa, z0 - TEST_TAB, DOOR_X, z1), -DOOR_T, 0)
    piece = trimesh.boolean.union([plate, *grip_side(1, bump)])
    for i in range(dots):   # raised dots on the tab's front face
        dot = trimesh.creation.cylinder(radius=1.0, height=1.2, sections=24)
        dot.apply_transform(trimesh.transformations.rotation_matrix(np.pi / 2, [1, 0, 0]))
        dot.apply_translation([xa + 2.4, 0.0, z0 - 2.5 - 2.6 * i])   # inside the box wall's line
        piece = trimesh.boolean.union([piece, dot])
    to_print = np.array([[1, 0, 0, 0], [0, 0, -1, z1], [0, 1, 0, DOOR_T], [0, 0, 0, 1.0]])
    piece.apply_transform(to_print)
    return chamfer_bottom(piece, rect(xa, 0, DOOR_X, z1 - z0 + TEST_TAB))


def make_door():
    plate = front_prism(rect(-DOOR_X, 0, DOOR_X, M.OUTER), -DOOR_T, 0)
    shelf = prism(rect(-DOOR_X, SHELF_BACK, DOOR_X, -DOOR_T + 0.5), 0, SHELF_T)
    rail = side_prism(rail_profile(), -DOOR_X, DOOR_X)
    # Stop at the rail's left end: the bay slides on from the right until it touches this.
    stop = prism(rect(-DOOR_X, SHELF_BACK, BAY_X[0] - FIT, Y_BACK), SHELF_T - 0.5, SHELF_T + BASE_H)
    door = trimesh.boolean.union([plate, shelf, rail, stop, *grip_parts()])
    door = trimesh.boolean.difference([door, front_prism(window(), -DOOR_T - 0.1, 0.1)])
    return chamfer_bottom(door, rect(-DOOR_X, SHELF_BACK, DOOR_X, 0))


# --- Phone bay (built in use position, sitting on the shelf) -----------------------------------
def spring_plan():
    x0, x1 = SPRING_X
    xs = np.linspace(x0, x1, 81)
    u = (xs - x0) / (x1 - x0)
    reach = SPRING_REACH - SPRING_T
    ys = Y_BACK + SPRING_T / 2 + reach * np.sin(np.pi * u) + SPRING_END_GAP * u
    leaf = LineString(np.c_[xs, ys]).buffer(SPRING_T / 2)
    root = rect(x0 - 3, Y_BACK - 0.5, x0 + 1, Y_BACK + 1.5)
    return unary_union([leaf, root])


def make_spring():
    shape = spring_plan()
    z0, z1 = SHELF_T, SHELF_T + SPRING_TOP
    body = prism(shape, z0, z1)
    # Ramp on top: the phone's edge pushes the leaf back as it goes in.
    ramp = Polygon([(Y_BACK - 1, z1), (Y_BACK + 25, z1 - 26), (Y_BACK + 25, z1 + 5), (Y_BACK - 1, z1 + 5)])
    x0, _, x1, _ = shape.bounds
    return trimesh.boolean.difference([body, side_prism(ramp, x0 - 1, x1 + 1)])


def make_bay():
    z0 = SHELF_T
    xa, xb = BAY_X
    base = side_prism(Polygon([(BASE_BACK, z0), (Y_BACK, z0), (Y_BACK, z0 + BASE_H), (BASE_BACK, z0 + BASE_H)]), xa, xb)
    back = prism(rect(xa, Y_BACK - BACK_T, xb, Y_BACK), z0, z0 + BAY_H)
    end = prism(rect(xa, Y_BACK - 0.5, xa + END_T, -DOOR_T - FIT), z0, z0 + BAY_H)
    bay = trimesh.boolean.union([base, back, end])
    bay = trimesh.boolean.difference([bay, side_prism(rail_profile(FIT), xa - 1, xb + 1)])
    bay = chamfer_bottom(bay, rect(xa, BASE_BACK, xb, -DOOR_T - FIT), z0)
    return trimesh.boolean.union([bay, make_spring()])


if __name__ == "__main__":
    if "grip-test" in sys.argv:
        names = [f"grip-test-{i + 1}" for i in range(len(GRIP_TESTS))]
        export({n: make_grip_test(b, i + 1) for i, (n, b) in enumerate(zip(names, GRIP_TESTS))}, __file__)
        if "--slice" in sys.argv:
            from printkit.slice import slice_to_3mf

            out = Path(__file__).resolve().parent / "out"
            print(slice_to_3mf([out / f"{n}.stl" for n in names], out / "grip-test.gcode.3mf"))
        sys.exit()
    bay = make_bay()
    bay.apply_translation([0, 0, -SHELF_T])
    export({"back-door": make_door(), "phone-bay": bay}, __file__)
    if "--slice" in sys.argv:
        from printkit.slice import slice_to_3mf

        out = Path(__file__).resolve().parent / "out"
        print(slice_to_3mf([out / "back-door.stl", out / "phone-bay.stl"], out / "phone-dock.gcode.3mf"))
