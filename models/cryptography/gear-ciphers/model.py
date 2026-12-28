"""Gear ciphers: one box that holds the machine and all its wheels (two ciphers, two alphabets).

Run:  python models/cryptography/gear-ciphers/model.py [--slice | --slice-only [names]]
Then: python models/cryptography/gear-ciphers/preview.py    checks meshing, fits and coding

How it works
  box           spare wheels lie in two stacks at the bottom; a loose deck with two pillars
                rests on top of them and carries the wheels in use; the lid snaps on
  knobs         two for all wheels, pushed through the lid into a six-sided hole; for the
                drawer they stand on two pegs between the wheels, under the lid
  white wheel   gear and letter disc in one piece. Letters clockwise, space first.
                The same wheel is used for both ciphers.
  orange wheel  a gear and a letter dial. Two springs in the gear click into
                the dial, so the dial can be turned on its gear to set the key.
  twin          both wheels have n teeth: the letter pairs never change, A<->B works both ways
  drift         the orange wheel has n-1 teeth: the pairs move on by one every turn

Assembly coordinates: X to the right, Y away from the user, Z up. The pillars are at
x = -33 (white) and +33 (orange), z = 0 is the underside of the wheels.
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
from shapely.geometry import LineString, Point, Polygon, box
from shapely.geometry.polygon import orient
from shapely.ops import unary_union

from printkit import p2s
from printkit.build import export

LAYER = p2s.LAYER_HEIGHT
CHAMFER = 0.4

# --- Alphabets: the space comes first on wheels that have one ------------------------
SPACE = " "
ALPHABET = {"en": "ABCDEFGHIJKLMNOPQRSTUVWXYZ", "bg": "АБВГДЕЖЗИЙКЛМНОПРСТУФХЦЧШЩЪЬЮЯ"}
CAP_H = {"en": 4.8, "bg": 4.2}     # letter height; limited by the pitch round the wheel
CIPHERS = ("twin", "drift")


def white_symbols(lang):
    return SPACE + ALPHABET[lang]


def orange_symbols(lang, cipher):
    return white_symbols(lang) if cipher == "twin" else ALPHABET[lang]


# --- Gears ---------------------------------------------------------------------------
AXIS_DIST = 66.0                   # between the pillars, the same for all wheel sets
PRESSURE = math.radians(20)
BACKLASH = 0.3
TEETH_H = 4.4

# --- Letter discs (heights from the underside of the wheels) ---------------------------
DISC_R = 32.0
LETTER_R = 28.5
LETTER_MAX_W = 5.6
FACE_Z = 8.4
LETTER_T = 0.6
DIAL_Z = 4.8                       # underside of the orange dial, above the other wheel's teeth
CONE_R = 29.4                      # white: the disc widens at 45 deg from here, above its teeth

# --- Knobs (heights as when plugged into a wheel) -----------------------------------------
KNOB_R, NECK_R = 9.0, 6.8          # cap above the lid, neck through it
KNOB_TOP, CAP_Z = 16.0, 12.0
HEX = 11.8                         # stem, across the flats
STEM_Z = 5.2                       # lower end of the stem; the socket in the white wheel starts at DIAL_Z
PILLAR_R = 4.0
PILLAR_TOP = 11.2                  # below the top of the lid
BORE_R = PILLAR_R + p2s.CLEARANCE_SLIDE + p2s.HOLE_COMPENSATION
BORE_TOP = 12.2

# --- Key click ----------------------------------------------------------------------------
WAVE_R, WAVE = 21.3, 0.4           # wavy wall in the dial, one valley per letter
GROOVE_IN, GROOVE_TOP = 13.2, 2.6  # groove in the underside of the dial, for the springs
HUB_R, WEB_R = 12.4, 22.8          # the gear is open between these, apart from two spokes
ARM_R, ARM_T, ARM_TOP = 18.5, 1.4, 7.0
ARM_DEG = 65.0
NOSE_R = 1.0
PRELOAD = 0.15                     # how far the nose presses into the valley

# --- Box ------------------------------------------------------------------------------------
WALL, FLOOR = 2.0, 2.0
REST = 0.6                         # rings that carry the wheels above the deck
WHEEL_H = FACE_Z + LETTER_T        # every wheel without its knob
STORE_X = 35.7                     # the spare stacks stand further apart than the pillars: their teeth must not meet
STORE_TOP = FLOOR + 2 * WHEEL_H + 0.4      # underside of the deck
DECK_T = 2.0
IN_X, IN_Y, IN_CORNER = STORE_X + 35.9, 36.5, 14.0
LID_Z = WHEEL_H + 0.6              # underside of the lid
WHEEL_Z = STORE_TOP + DECK_T + REST        # underside of the wheels in use, in the box
LID_T = 2.0
LIP_H, LIP_T = 3.0, 1.6
PEG_Y, PEG_H = 27.1, 5.0           # pegs for the stored knobs, at x = 0
PEG_POCKET, PEG_POCKET_R = 1.0, 7.5        # sunk into the deck
TAB_H = 4.6                        # tabs on the lid that close the scoops
SCOOP_X, SCOOP_H = 12.0, 4.8       # opening in the long walls to grip a stored knob (half width, depth)
SNAP, SNAP_AT = 0.35, 1.6          # ridge on the lip, its depth below the lid
SNAP_X = (17.0, 37.0)              # from, to; on both sides of the scoops
BOX_H = WHEEL_Z + LID_Z
WINDOW_X, WINDOW_Y = 7.6, 3.3      # half sizes
KNOB_HOLE_R = NECK_R + 0.6
ENGRAVE = 0.6

FONT = FontProperties(family="Arial", weight="bold")


# --- Helpers ----------------------------------------------------------------------------------
def circle(r, x=0.0, y=0.0):
    return Point(x, y).buffer(r, 90)


def ring(r0, r1):
    return circle(r1).difference(circle(r0))


def turned(shape, deg):
    return affinity.rotate(shape, deg, origin=(0, 0))


def polar(r, deg):
    a = math.radians(deg)
    return r * math.cos(a), r * math.sin(a)


def arc(r, a0, a1, width, cap="flat"):
    return LineString([polar(r, a) for a in np.linspace(a0, a1, 60)]).buffer(width / 2, cap_style=cap)


def text(s, cap_h, max_w=None):
    """Outline of s, centred on its own bounds; cap_h is the height of an H."""
    shape = Polygon()
    for p in TextPath((0, 0), s, size=10, prop=FONT).to_polygons():
        if len(p) > 3:
            shape = shape.symmetric_difference(Polygon(p).buffer(0))
    x0, y0, x1, y1 = shape.bounds
    k = cap_h / TextPath((0, 0), "H", size=10, prop=FONT).get_extents().height
    kx = min(k, max_w / (x1 - x0)) if max_w else k
    return affinity.scale(affinity.translate(shape, -(x0 + x1) / 2, -(y0 + y1) / 2), kx, k, origin=(0, 0))


def symbol(s, cap_h):
    if s == SPACE:                 # the usual "open box" sign for a space
        return box(-2.3, -1.3, 2.3, 1.3).difference(box(-1.4, -0.4, 1.4, 2))
    return text(s, cap_h, LETTER_MAX_W)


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


def inset(shape, d):
    return shape.buffer(-d, join_style="mitre") if d > 0 else shape


# --- Gear outlines ------------------------------------------------------------------------------
def inv(a):
    return math.tan(a) - a


def profile_shift(n_white, n):
    """Shift that lets a gear with n teeth mesh with n_white teeth at AXIS_DIST."""
    if n == n_white:
        return 0.0
    working = math.acos(math.cos(PRESSURE) * (n_white + n) / (2 * n_white))
    return (inv(working) - inv(PRESSURE)) * (n_white + n) / (2 * math.tan(PRESSURE))


def gear_outline(n_white, n, tooth_deg):
    """Involute gear with n teeth, one centred at tooth_deg."""
    m = AXIS_DIST / n_white
    x = profile_shift(n_white, n)
    r = n * m / 2
    base, root, tip = r * math.cos(PRESSURE), r + (x - 1.25) * m, AXIS_DIST / 2 + m
    if n != n_white:               # same clearance to the white root as a normal gear
        root = AXIS_DIST - tip - 0.25 * m
    at = lambda q: inv(math.acos(min(1, base / q)))
    half = (math.pi * m / 2 + 2 * x * m * math.tan(PRESSURE) - BACKLASH / 2) / (2 * r)
    flank = [(root, half + at(r))] * (root < base)
    flank += [(q, half + at(r) - at(q)) for q in np.linspace(max(base, root), tip, 12)]
    pts = []
    for k in range(n):
        a = 2 * math.pi * k / n
        pts += [(q * math.cos(a - w), q * math.sin(a - w)) for q, w in flank]
        pts += [(q * math.cos(a + w), q * math.sin(a + w)) for q, w in reversed(flank)]
    return turned(Polygon(pts), tooth_deg)


def white_gear_outline(lang):
    n = len(white_symbols(lang))
    return gear_outline(n, n, 0)                       # a tooth points at the window


def orange_gear_outline(lang, cipher):
    n = len(orange_symbols(lang, cipher))
    return gear_outline(len(white_symbols(lang)), n, 180 + 180 / n)   # a gap at the window


# --- Wheels ---------------------------------------------------------------------------------------
def letters(symbols, cap_h, window_deg):
    """Letters clockwise, upright when they are at the window."""
    step = 360 / len(symbols)
    x = LETTER_R if window_deg == 0 else -LETTER_R
    return unary_union([turned(affinity.translate(symbol(s, cap_h), x, 0), -j * step)
                        for j, s in enumerate(symbols)])


def knob_outline(z):
    grip = circle(KNOB_R).difference(unary_union([circle(1.4, *polar(KNOB_R + 0.6, 36 * k)) for k in range(10)]))
    return inset(grip, 0.6 - (KNOB_TOP - z))


def hexagon(grow=0.0):
    r = (HEX / 2 + grow) / math.cos(math.pi / 6)
    return Polygon([polar(r, 60 * k) for k in range(6)])


def make_knob():
    """Printed upside down, standing on its top."""
    def at(z):
        up = KNOB_TOP - z                      # height in the machine
        if up > CAP_Z:
            shape = knob_outline(up)
        else:
            shape = circle(NECK_R) if up > FACE_Z else inset(hexagon(), CHAMFER - (up - STEM_Z))
        return shape.difference(circle(BORE_R)) if up < BORE_TOP else shape

    return stack(KNOB_TOP - STEM_Z, at)


def name_plate(top, bottom=""):
    marks = [affinity.translate(text(top, 4.5), 0, 18.3)]
    if bottom:
        marks.append(affinity.translate(text(bottom, 4.5), 0, -18.3))
    return unary_union(marks)


def make_white(lang):
    gear, bore = white_gear_outline(lang), circle(BORE_R)
    socket = hexagon(p2s.CLEARANCE_SNUG)
    marks = letters(white_symbols(lang), CAP_H[lang], 0).union(name_plate(lang.upper()))

    def at(z):
        if z < TEETH_H:
            shape = inset(gear, CHAMFER - z)
        elif z < FACE_Z:
            shape = inset(circle(min(DISC_R, CONE_R + z - TEETH_H)), CHAMFER - (FACE_Z - z))
        else:
            shape = marks
        return shape.difference(socket if z > DIAL_Z else bore.buffer(max(CHAMFER - z, 0)))

    return stack(WHEEL_H, at)


def nose_angles(n):
    return 180.0, 180.0 + 360 / n * (n // 2)


def spring_arms(n):
    """(arms with noses, their fixed ends): outlines, relaxed."""
    tip = WAVE_R + WAVE + PRELOAD
    arms, posts = [], []
    for a in nose_angles(n):
        arms.append(arc(ARM_R, a - ARM_DEG, a, ARM_T))
        arms.append(LineString([polar(ARM_R, a), polar(tip - NOSE_R, a)]).buffer(NOSE_R, 24))
        posts.append(arc(ARM_R, a - ARM_DEG - 5, a - ARM_DEG + 5, 3.6))
    return unary_union(arms), unary_union(posts)


def make_gear(lang, cipher):
    n = len(orange_symbols(lang, cipher))
    outline, bore = orange_gear_outline(lang, cipher), circle(BORE_R)
    arms, posts = spring_arms(n)
    spokes = unary_union([turned(box(HUB_R - 1, -3.5, WEB_R + 1, 3.5), a - ARM_DEG) for a in nose_angles(n)])
    web = outline.difference(circle(WEB_R)).union(circle(HUB_R)).union(spokes)
    springs = arms.union(posts)
    label = turned(affinity.translate(text(f"{lang.upper()} {n}", 3.6), 0, 25.4), 0)
    rest = ring(WEB_R, 28.2).union(circle(HUB_R)).difference(label)

    def at(z):
        if z < TEETH_H:
            shape = inset(web, CHAMFER - z).union(inset(springs, 0.2 - z))
        elif z < DIAL_Z:
            shape = rest.union(springs)
        else:
            shape = springs
        return shape.difference(bore.buffer(max(CHAMFER - z, 0)))

    return stack(ARM_TOP, at)


def wave(n):
    a = np.linspace(0, 360, 1440, endpoint=False)
    r = WAVE_R + WAVE * np.cos(np.radians(n * (a - 180)))
    return Polygon([polar(q, b) for q, b in zip(r, a)])


def make_dial(lang, cipher):
    symbols = orange_symbols(lang, cipher)
    groove = wave(len(symbols)).difference(circle(GROOVE_IN))
    socket = hexagon(p2s.CLEARANCE_SNUG)
    marks = letters(symbols, CAP_H[lang], 180).union(name_plate(lang.upper(), cipher.upper()))
    face = FACE_Z - DIAL_Z

    def at(z):
        if z < face:
            shape = inset(circle(DISC_R), max(CHAMFER - z, CHAMFER - (face - z)))
            if z < GROOVE_TOP:
                shape = shape.difference(groove)
        else:
            shape = marks
        return shape.difference(socket.buffer(max(CHAMFER - z, 0)))

    return stack(face + LETTER_T, at)


# --- Box ----------------------------------------------------------------------------------------------
def rounded(grow):
    r = IN_CORNER + grow
    x, y = IN_X + grow - r, IN_Y + grow - r
    return box(-x, -y, x, y).buffer(r, 48)


def both(shape, d=AXIS_DIST / 2):
    return affinity.translate(shape, -d, 0).union(affinity.translate(shape, d, 0))


def long_sides(x0, x1):
    """Both long sides, between x0 and x1 to the left and right of the middle."""
    return box(-x1, -99, x1, 99).difference(box(-x0, -100, x0, 100))


def pegs(r):
    return circle(r, 0, PEG_Y).union(circle(r, 0, -PEG_Y))


def snap_at(depth, size):
    """Height of the snap ridge (or groove) at this depth below the lid."""
    return max(0.0, size - abs(depth - SNAP_AT))


def make_box():
    outer, inner = rounded(WALL), rounded(0)
    thumb = box(-IN_X - 9, -8, IN_X + 9, 8)
    # The deck rests on the posts for the spare wheels and on the four filled corners.
    corners = rounded(1).difference(both(circle(36), STORE_X)).difference(box(-STORE_X, -99, STORE_X, 99))
    corners = corners.buffer(-1).buffer(1)

    def at(z):
        if z < FLOOR:
            return inset(outer, 0.6 - z)
        depth = BOX_H - z
        shape = outer.difference(inner)
        groove = snap_at(depth, SNAP + 0.15)
        if groove > 0:
            shape = shape.difference(rounded(groove).intersection(long_sides(SNAP_X[0] - 1, SNAP_X[1] + 1)))
        if depth < 1.6:                        # finger notches to lift the lid
            shape = shape.difference(thumb)
        if depth < SCOOP_H:
            shape = shape.difference(box(-SCOOP_X, -99, SCOOP_X, 99))
        if z < STORE_TOP:
            shape = shape.union(corners).union(both(circle(PILLAR_R - max(0.0, 0.8 - (STORE_TOP - z))), STORE_X))
        return shape

    return stack(BOX_H, at)


def make_deck():
    """Loose floor with the two pillars; lift it out by them to get at the spare wheels."""
    plate = rounded(-p2s.CLEARANCE_SLIDE)
    carry = both(circle(7).union(ring(24, 27)))
    top, peg_top = DECK_T + REST + PILLAR_TOP, DECK_T - PEG_POCKET + PEG_H

    def at(z):
        peg = pegs(PILLAR_R - max(0.0, 0.8 - (peg_top - z))) if z < peg_top else Polygon()
        if z < DECK_T:
            shape = inset(plate, CHAMFER - z)
            return shape.difference(pegs(PEG_POCKET_R)).union(peg) if z > DECK_T - PEG_POCKET else shape
        shape = both(circle(PILLAR_R - max(0.0, 0.8 - (top - z)))).union(peg)
        return shape.union(carry) if z < DECK_T + REST else shape

    return stack(top, at)


def lid_marks():
    """Arrow: which way to turn the white wheel; KEY next to the orange knob. Seen from above."""
    d = AXIS_DIST / 2
    tip = np.array(polar(17, 158))
    along = np.array(polar(1, 158 + 90))
    out = np.array(polar(1, 158))
    head = Polygon([tip + out * 3, tip - out * 3, tip + along * 4.5])
    arrow = arc(17, 60, 159, 1.8).union(head)
    return affinity.translate(arrow, -d, 0).union(affinity.translate(text("KEY", 6), d, 18.5))


def make_lid():
    """Printed with its top on the plate, so the outline is mirrored."""
    outer = rounded(WALL)
    knobs = both(circle(KNOB_HOLE_R))
    window = box(-WINDOW_X, -WINDOW_Y, WINDOW_X, WINDOW_Y)
    marks = lid_marks()
    fit = rounded(-p2s.CLEARANCE_SNUG)
    # Tabs that close the scoops in the walls. There the lip is cut away for the stored knobs.
    tabs = outer.difference(rounded(p2s.CLEARANCE_SNUG))
    tabs = tabs.intersection(box(-SCOOP_X + p2s.CLEARANCE_SLIDE, -99, SCOOP_X - p2s.CLEARANCE_SLIDE, 99))

    def at(z):
        if z < LID_T:
            shape = inset(outer, 0.6 - z)
            shape = shape.difference(window.buffer(max(0, 1.4 - z), join_style="mitre"))
            shape = shape.difference(knobs.buffer(max(0, CHAMFER - z)))
            if z < ENGRAVE:
                shape = shape.difference(marks)
        else:
            depth = z - LID_T
            shape = inset(tabs, CHAMFER - (TAB_H - depth))
            if depth < LIP_H:
                plug = inset(fit, 0.6 - (LIP_H - depth))
                ridge = snap_at(depth, SNAP)
                if ridge > 0:
                    plug = plug.union(rounded(ridge - p2s.CLEARANCE_SNUG).intersection(long_sides(*SNAP_X)))
                lip = plug.difference(rounded(-p2s.CLEARANCE_SNUG - LIP_T))
                shape = shape.union(lip.difference(box(-SCOOP_X, -99, SCOOP_X, 99)))
        return affinity.scale(shape, -1, 1, origin=(0, 0))

    return stack(LID_T + TAB_H, at)


def make_test_post():
    """A pillar on a foot, to try one orange wheel before printing the box."""
    def at(z):
        if z < REST + 1:
            return inset(circle(27), CHAMFER - z)
        return circle(PILLAR_R - max(0.0, 0.8 - (REST + 1 + PILLAR_TOP - z)))
    return stack(REST + 1 + PILLAR_TOP, at)


# --- Plates ----------------------------------------------------------------------------------------------
def place(mesh, x, y):
    """Copy with its lower left corner at x, y."""
    lo = mesh.bounds[0]
    return mesh.copy().apply_translation((x - lo[0], y - lo[1], -lo[2]))


def jobs():
    """Part name -> (function, arguments)."""
    parts = {"box": (make_box,), "deck": (make_deck,), "lid": (make_lid,), "knob": (make_knob,)}
    for lang in ALPHABET:
        parts[f"white-{lang}"] = (make_white, lang)
        for cipher in CIPHERS:
            parts[f"gear-{lang}-{cipher}"] = (make_gear, lang, cipher)
            parts[f"dial-{lang}-{cipher}"] = (make_dial, lang, cipher)
    return parts


def make(name):
    f, *args = jobs()[name]
    return f(*args)


def export_one(name, mesh=None):
    log = io.StringIO()
    with contextlib.redirect_stdout(log):
        mesh = make(name) if mesh is None else mesh
        export({name: mesh}, __file__)
    return mesh, log.getvalue().split("Open in")[0].rstrip() + "\n"


def build_all():
    parts, names = {}, list(jobs())
    with ProcessPoolExecutor(5) as pool:
        for name, (mesh, log) in zip(names, pool.map(export_one, names)):
            parts[name] = mesh
            print(log)
        made = plates(parts)
        for _, log in pool.map(export_one, made, made.values()):
            print(log)


def plates(p):
    """Plates with a colour change have to be one mesh. The gears and the box are sliced as
    separate objects instead (see slice_all), so a failed one can be skipped on the printer."""
    join = trimesh.util.concatenate
    dials = [p[f"dial-{lang}-{c}"] for lang in ALPHABET for c in CIPHERS]
    s = 75
    return {
        "plate-1-test": join([place(p["gear-en-twin"], 0, 0), place(p["dial-en-twin"], s, 0),
                              place(make_test_post(), 2 * s, 0), place(p["knob"], 2 * s, 60)]),
        "plate-4-orange-dials": join([place(d, (i % 2) * s, (i // 2) * s) for i, d in enumerate(dials)]),
        "plate-5-white-wheels": join([place(p[f"white-{lang}"], i * s, 0) for i, lang in enumerate(ALPHABET)]),
    }


def slice_all(only=()):
    from printkit.slice import slice_to_3mf

    out = Path(__file__).resolve().parent / "out"
    dial_black = round(FACE_Z - DIAL_Z + LAYER, 2)       # top of the first black layer
    white_black = round(FACE_Z + LAYER, 2)
    gears = [f"gear-{lang}-{c}" for lang in ALPHABET for c in CIPHERS]
    todo = {                             # plate: (STLs, colours, colour changes)
        "plate-1-test": (["plate-1-test"], ["#FF6A13", "#000000"], [(dial_black, 2)]),
        "plate-2-gears": ([*gears, "knob", "knob"], None, None),
        "plate-3-box": (["box", "deck", "lid"], None, None),
        "plate-4-orange-dials": (["plate-4-orange-dials"], ["#FF6A13", "#000000"], [(dial_black, 2)]),
        "plate-5-white-wheels": (["plate-5-white-wheels"], ["#FFFFFF", "#000000"], [(white_black, 2)]),
    }
    # Every part on its own, to reprint just the one that failed.
    for g in gears:
        dial = g.replace("gear", "dial")
        todo[f"single/{g}"] = ([g], None, None)
        todo[f"single/{dial}"] = ([dial], ["#FF6A13", "#000000"], [(dial_black, 2)])
    for part in ("knob", "box", "deck", "lid"):
        todo[f"single/{part}"] = ([part], None, None)
    for lang in ALPHABET:
        todo[f"single/white-{lang}"] = ([f"white-{lang}"], ["#FFFFFF", "#000000"], [(white_black, 2)])

    def job(n):
        stls, colours, changes = todo[n]
        return n, slice_to_3mf([out / f"{s}.stl" for s in stls], out / f"{n}.gcode.3mf",
                               colours=colours, colour_changes=changes)

    with ThreadPoolExecutor(3) as pool:
        for n, r in pool.map(job, [n for n in todo if not only or n in only]):
            print(n, r, sep="\n")


if __name__ == "__main__":
    if "--slice-only" in sys.argv:       # optionally followed by the names to slice
        slice_all(sys.argv[sys.argv.index("--slice-only") + 1:])
    else:
        build_all()
        if "--slice" in sys.argv:
            slice_all()
