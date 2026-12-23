"""Photo heart: two heart-shaped halves, one behind the other, on a desk stand.

The front half slides straight up on a dovetail rail and uncovers four pictures: two on
the back half (seen from the front) and two inside the front half (seen from behind).
A flat spring in the rail clicks into a notch in the closed and in the open position.
The back half hangs on a dovetail tongue on the stand.

Run:  python models/photo-heart/model.py [--no-slice]
Writes out/heart-back, heart-front, stand and rail-test (.stl/.step/.png) and
heart.gcode.3mf, stand.gcode.3mf, rail-test.gcode.3mf.

Units are millimetres. Both halves are drawn as printed: outside face on Z=0, picture side
up, heart upright along +Y with Y=0 at the height of the lobe centres.
"""

import sys
from concurrent.futures import ThreadPoolExecutor
from math import asin, atan, cos, degrees, hypot, sin, sqrt, tan

from build123d import *  # noqa: F403

from printkit import p2s
from printkit.build import export
from printkit.slice import slice_to_3mf

# --- Heart outline: two circles and two tangent lines ---------------------------
LOBE_X = 29.0      # lobe centre, left and right of the middle
LOBE_R = 42.0
TIP_D = 82.0       # tip below the lobe centres, before rounding
TIP_R = 5.0
CLEFT_R = 3.0
T = 7.0            # thickness of each half
BEVEL = (1.5, 4.0)       # outer edge, steep facet: inwards, along Z
BEVEL_FACE = (2.2, 2.4)  # outer edge, flatter facet on the plate, just under 45 deg
SEAM = 0.5               # small chamfer where the halves meet

# --- Pictures -------------------------------------------------------------------
PHOTO_W, PHOTO_H = 35.0, 45.0
PHOTO_GAP = 0.3          # per side
PHOTO_X = 8.7            # pocket's inner edge, from the middle
FRAME = 3.0              # least distance from a pocket to the heart's edge
PHOTO_DEEP = 1.2         # pocket: 0.6 slot for the picture + 0.6 corner tab
TAB_T = 0.6
TAB_LEG = 5.0            # corner tabs, like in a photo album
NAIL_R, NAIL_DEEP = 6.0, 0.6  # fingernail notch below each picture

# --- Rail (on the back half) and groove (in the front half) ----------------------
RAIL_H = 3.0
RAIL_NECK = 10.0         # width where it meets the back half; 45 deg flanks
RAIL_GAP = 0.35          # sideways per side = 0.25 square to the flank
RAIL_TOP_GAP = 0.3       # rail top to groove floor
RAIL_END_WALL = 2.6      # front half left above the closed end of the groove

# --- Spring in the rail: a strip held at both ends, printed as a bridge ----------
SPRING_L, SPRING_W, SPRING_T = 19.0, 5.0, 0.8
SPRING_SLOT = 0.8        # free space on both sides
SPRING_ROOM = 1.2        # free space below
BUMP_H = 1.0             # above the rail top
BUMP_TOP, BUMP_BASE = 1.0, 5.0
NOTCH_DEEP = 0.6

# --- Stand ------------------------------------------------------------------------
LEAN = 10.0              # degrees backwards
HANG_NECK, HANG_H = 7.6, 3.2   # dovetail groove in the outside of the back half
HANG_TOP = -32.0         # upper end of that groove; the heart rests here
HANG_GAP = 0.2           # sideways per side
HANG_ROOF_GAP = 0.4      # the groove's roof is a bridge and sags a little
TIP_LIFT = 4.0           # heart tip above the base
POST_W, POST_T = 20.0, 9.0
BASE_W, BASE_D, BASE_T = 100.0, 84.0, 8.0
BASE_BACK = 14.0         # base centre behind the heart's outside back face

EPS = 0.01
LOW = (Align.CENTER, Align.CENTER, Align.MIN)

# --- Derived -----------------------------------------------------------------------
_half_angle = atan(LOBE_X / TIP_D) + asin(LOBE_R / hypot(LOBE_X, TIP_D))
SLOPE = 1 / tan(_half_angle)                       # of the heart's straight sides
CLEFT_Y = sqrt(LOBE_R**2 - LOBE_X**2)
WIDTH = 2 * (LOBE_X + LOBE_R)


def side_y(x: float) -> float:
    """Height of the straight lower edge at distance x from the middle."""
    return -TIP_D + SLOPE * abs(x)


POCKET_W, POCKET_H = PHOTO_W + 2 * PHOTO_GAP, PHOTO_H + 2 * PHOTO_GAP
POCKET_Y = side_y(PHOTO_X + POCKET_W) + FRAME / sin(_half_angle)  # bottom of the pockets
POCKET_TOP = POCKET_Y + POCKET_H
# How far the front half rises: its lower edge must clear the pictures behind it.
TRAVEL = float(round(POCKET_TOP + 1.0 - side_y(PHOTO_X)))

RAIL_TOP_Y = CLEFT_Y - RAIL_END_WALL
GROOVE_FLOOR_HALF = RAIL_NECK / 2 + RAIL_GAP + RAIL_H + RAIL_TOP_GAP
# Lowest point of the raised groove that still has both flanks.
RAIL_LOW_Y = TRAVEL + side_y(GROOVE_FLOOR_HALF)
ENGAGED = RAIL_TOP_Y - RAIL_LOW_Y
SPRING_Y = RAIL_TOP_Y - 2.4 - SPRING_L / 2         # middle of the spring and its bump
RAIL_BOTTOM_Y = min(RAIL_LOW_Y, SPRING_Y - SPRING_L / 2) - 3.0

assert ENGAGED >= 18, f"only {ENGAGED:.1f} mm of rail left when open"
assert SPRING_Y - BUMP_BASE / 2 > RAIL_LOW_Y, "bump leaves the groove when open"
assert SPRING_L <= p2s.MAX_BRIDGE
assert (HANG_NECK + 2 * HANG_H) * sqrt(2) <= p2s.MAX_BRIDGE  # the slicer bridges it diagonally
assert POCKET_Y + TRAVEL > LOBE_R, "raised pictures hidden by the back half"
assert T - RAIL_H - RAIL_TOP_GAP - NOTCH_DEEP >= p2s.GOOD_WALL
assert T - PHOTO_DEEP - NAIL_DEEP - HANG_H >= p2s.GOOD_WALL
assert PHOTO_X - (RAIL_NECK / 2 + RAIL_GAP + PHOTO_DEEP) >= p2s.GOOD_WALL


# --- Helpers -----------------------------------------------------------------------
def slab(points, y0: float, y1: float) -> Part:
    """An (x, z) cross-section extruded along Y from y0 to y1."""
    face = make_face(Polyline(*[(x, 0, z) for x, z in points], close=True))
    solid = extrude(face, amount=y1 - y0, dir=(0, 1, 0))
    return Pos(0, y0, 0) * solid


def wedge(points, width: float) -> Part:
    """A (y, z) cross-section extruded along X, centred on X=0."""
    face = make_face(Polyline(*[(-width / 2, y, z) for y, z in points], close=True))
    return extrude(face, amount=width, dir=(1, 0, 0))


def outline() -> Face:
    a = _half_angle
    tx, ty = LOBE_X + LOBE_R * cos(a), -LOBE_R * sin(a)
    lower = make_face(Polyline((0, -TIP_D), (tx, ty), (LOBE_X, 0), (0, CLEFT_Y), (-LOBE_X, 0),
                               (-tx, ty), close=True))
    heart = lower + Pos(LOBE_X, 0) * Circle(LOBE_R) + Pos(-LOBE_X, 0) * Circle(LOBE_R)
    heart = heart.face()
    tip = [v for v in heart.vertices() if abs(v.X) < 1e-3 and v.Y < 0]
    cleft = [v for v in heart.vertices() if abs(v.X) < 1e-3 and v.Y > 0]
    assert len(tip) == len(cleft) == 1
    heart = fillet(tip, TIP_R)
    cleft = [v for v in heart.vertices() if abs(v.X) < 1e-3 and v.Y > 0]
    return fillet(cleft, CLEFT_R).face()


def half() -> Part:
    """One heart half without rail or groove: bevelled outside, picture pockets on top."""
    body = extrude(outline(), T)
    for inwards, along_z in (BEVEL, BEVEL_FACE):
        bottom = body.faces().sort_by(Axis.Z)[0]
        body = chamfer(bottom.edges(), length=inwards, length2=along_z, reference=bottom)
    body = chamfer(body.faces().sort_by(Axis.Z)[-1].edges(), SEAM)

    for side in (1, -1):
        cx, cy = side * (PHOTO_X + POCKET_W / 2), POCKET_Y + POCKET_H / 2
        body -= Pos(cx, cy, T - PHOTO_DEEP) * Box(POCKET_W, POCKET_H, PHOTO_DEEP + 1, align=LOW)
        body -= Pos(cx, POCKET_Y, T - PHOTO_DEEP - NAIL_DEEP) * Cylinder(NAIL_R, 5, align=LOW)
        for sx in (1, -1):
            for sy in (1, -1):
                corner = Polyline((0, 0), (-sx * TAB_LEG, 0), (0, -sy * TAB_LEG), close=True)
                tab = extrude(make_face(corner), TAB_T, dir=(0, 0, 1))
                # Reaches slightly into the pocket's wall so the two fuse.
                body += Pos(cx + sx * (POCKET_W / 2 + EPS), cy + sy * (POCKET_H / 2 + EPS), T - TAB_T) * tab
    return body


def bump(height: float, top: float, base: float, width: float, y: float, z: float) -> Part:
    return Pos(0, y, z) * wedge([(-base / 2, 0), (base / 2, 0), (top / 2, height), (-top / 2, height)], width)


# --- Parts ----------------------------------------------------------------------------
def heart_back() -> Part:
    body = half()
    n = RAIL_NECK / 2
    rail = slab([(-n, T - EPS), (n, T - EPS), (n, T), (n + RAIL_H, T + RAIL_H), (-n - RAIL_H, T + RAIL_H), (-n, T)],
                RAIL_BOTTOM_Y, RAIL_TOP_Y)
    lead = [e for e in rail.edges().filter_by(Axis.Z, reverse=True)
            if abs(e.center().Y - RAIL_BOTTOM_Y) < EPS and e.center().Z > T + 0.1]
    rail = chamfer(lead, 0.8)  # finds the groove more easily
    body += rail

    # Spring: a cavity under it and a slot on each side leave a strip held at both ends.
    top = T + RAIL_H
    room = SPRING_W + 2 * SPRING_SLOT
    body -= Pos(0, SPRING_Y, top - SPRING_T - SPRING_ROOM) * Box(room, SPRING_L, SPRING_T + SPRING_ROOM + 1, align=LOW)
    body += Pos(0, SPRING_Y, top - SPRING_T) * Box(SPRING_W, SPRING_L + 1, SPRING_T, align=LOW)
    body += bump(BUMP_H + EPS, BUMP_TOP, BUMP_BASE, SPRING_W, SPRING_Y, top - EPS)

    # Groove in the outside face for the stand's tongue, with a chamfered mouth.
    m = HANG_NECK / 2
    body -= slab([(-m - 0.4, -1), (m + 0.4, -1), (m + 0.4, 0), (m + 0.2, 0.2), (m + HANG_H, HANG_H),
                  (-m - HANG_H, HANG_H), (-m - 0.2, 0.2), (-m - 0.4, 0)], -TIP_D - 5, HANG_TOP)
    return body


def heart_front() -> Part:
    body = half()
    n = RAIL_NECK / 2 + RAIL_GAP
    deep = RAIL_H + RAIL_TOP_GAP
    floor = T - deep
    body -= slab([(-n, T + 1), (-n, T), (-n - deep, floor), (n + deep, floor), (n, T), (n, T + 1)],
                 -TIP_D - 5, RAIL_TOP_Y + 0.1)
    # Notches for the spring's bump: closed, and one travel lower for open.
    for y in (SPRING_Y, SPRING_Y - TRAVEL):
        body -= Pos(0, y, floor) * wedge(
            [(-BUMP_BASE / 2 - 0.2, 0), (-BUMP_TOP / 2 - 0.4, -NOTCH_DEEP), (BUMP_TOP / 2 + 0.4, -NOTCH_DEEP),
             (BUMP_BASE / 2 + 0.2, 0), (BUMP_BASE / 2 + 0.2, 1), (-BUMP_BASE / 2 - 0.2, 1)], SPRING_W + 1.6)
    # Ramp at the tip that presses the spring down when the halves are joined.
    y0 = -TIP_D
    y1 = SPRING_Y - TRAVEL - BUMP_BASE / 2 - 2.0
    body -= wedge([(y0 - 1, floor + 1), (y0 - 1, floor - 1.0), (y0 + TIP_R / 2, floor - 1.0), (y1, floor), (y1, floor + 1)],
                  SPRING_W + 1.6)
    return body


def on_stand(part: Part) -> Part:
    """From the heart's frame (as printed, back half) to its place on the stand.

    The outside back face ends up on the plane through Y=0 at the base's top, leaning
    back; the picture side looks to -Y.
    """
    upright = Rot(90, 0, 0) * (Pos(0, TIP_D + TIP_LIFT, 0) * part)
    return Pos(0, 0, BASE_T) * (Rot(-LEAN, 0, 0) * upright)


def stand() -> Part:
    base = extrude(Pos(0, BASE_BACK) * Ellipse(BASE_W / 2, BASE_D / 2), BASE_T)
    base = chamfer(base.faces().sort_by(Axis.Z)[-1].edges(), 2.0)
    base = chamfer(base.faces().sort_by(Axis.Z)[0].edges(), 0.5)

    # Post and tongue in the heart's frame; the outside back face is Z=0, behind it is Z<0.
    y0 = -TIP_D - TIP_LIFT - 4                      # starts inside the base
    y1 = HANG_TOP + 4
    post = Pos(0, (y0 + y1) / 2, -POST_T / 2 - 0.2) * Box(POST_W, y1 - y0, POST_T)
    post = fillet([e for e in post.edges().filter_by(Axis.Z) if e.center().Y > 0 or e.center().Y > y1 - 1], 6)
    m = HANG_NECK / 2 - HANG_GAP
    h = HANG_H - HANG_ROOF_GAP
    tongue = slab([(-m, -1), (m, -1), (m, 0), (m + h, h), (-m - h, h), (-m, 0)], y0, HANG_TOP - 0.1)
    lead = [e for e in tongue.edges().filter_by(Axis.Y, reverse=True)
            if abs(e.center().Y - HANG_TOP + 0.1) < EPS and e.center().Z > 0.1]
    tongue = chamfer(lead, 0.8)

    # Gusset behind the post, where the layers would otherwise be pulled apart.
    back = -POST_T - 0.2
    foot = -TIP_D - TIP_LIFT
    gusset = wedge([(foot - 6, back + 1), (foot - 6, back - 14), (foot, back - 14), (foot + 26, back), (foot + 26, back + 1)], 8)
    upright = on_stand(post + tongue + gusset)
    upright &= Pos(0, 0, 1) * Box(200, 200, 300, align=LOW)
    return base + upright


def rail_test(back: Part, front: Part) -> dict[str, Part]:
    """The two sliding ends, cut out of the real halves: a quick print to feel the click."""
    lo = RAIL_BOTTOM_Y - 3
    a = back & Pos(0, (lo + 60) / 2, 0) * Box(24, 60 - lo, 40)
    cut = side_y(0) + 40
    b = front & Pos(0, (cut - 100) / 2, 0) * Box(24, cut + 100, 40)
    return {"rail-test-a": a, "rail-test-b": b}


def front_in_place(front: Part, lift: float, gap: float = 0.0) -> Part:
    """The front half turned over onto the back half (heart's frame)."""
    return Pos(0, lift, 2 * T + gap) * (Rot(0, 180, 0) * front)


# --- Export ------------------------------------------------------------------------------
if __name__ == "__main__":
    print(f"heart {WIDTH:.0f} x {TIP_D + LOBE_R:.0f} mm, side slope {degrees(_half_angle):.0f} deg, "
          f"travel {TRAVEL:.0f} mm, rail engaged when open {ENGAGED:.1f} mm, "
          f"pockets from y={POCKET_Y:.1f} to {POCKET_TOP:.1f}\n")
    back, front, foot = heart_back(), heart_front(), stand()
    reports = export({"heart-back": back, "heart-front": front, "stand": foot, **rail_test(back, front)}, __file__)
    out = reports[0].path.parent
    if "--no-slice" not in sys.argv:
        jobs = {"heart": reports[:2], "stand": reports[2:3], "rail-test": reports[3:]}
        with ThreadPoolExecutor() as pool:  # each slice is its own Bambu Studio process
            runs = [pool.submit(slice_to_3mf, [r.path for r in parts], out / f"{name}.gcode.3mf")
                    for name, parts in jobs.items()]
            for run in runs:
                print(run.result())
