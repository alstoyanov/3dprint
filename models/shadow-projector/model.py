"""Shadow projector: a box that throws the picture cut in a plate onto the wall.

A phone stands on its long side behind the box with its flash on. Three kinds of part:
  box            square tube, open at both ends, slot for the plate at the front
  phone-holder   back wall with a window for the LED and a channel for the phone
  plate-<name>   one picture each, dropped into the slot from above
  plate-<story>-<page>  story pages (stories.py): story name and page dots on the tab

Run:  python models/shadow-projector/model.py [projector|plates|plates-2|... |sinbad-1-4 ...] [--slice]
Without names it builds everything. The moving plates are in bat_plate.py and animals.py.
Units are millimetres. Parts are built directly in their print orientation.

Axes while printing -> in use:
  box     Z = towards the wall, +Y = up
  holder  Z = up, +Y = towards the wall
"""

import sys
from pathlib import Path

import numpy as np
import trimesh
from build123d import *  # noqa: F403
from shapely.geometry import MultiPolygon, Polygon as Polygon2D, box as rect

from pictures import PICTURES, SETS
from stories import STORIES
from printkit import p2s
from printkit.build import export

# --- Phone (Moto G54 5G: 161.6 x 73.8 x 8.0, on its long side) ------------------
PHONE_CHANNEL = 18.0     # 13.5 mm at an iPhone 17/18 Pro camera plateau + a thin case
LED_TO_PANEL = 1.5       # guess: LED glass to holder panel

# --- Optics ----------------------------------------------------------------------
PICTURE = 80.0           # square picture area on the plate
LED_TO_PLATE = 120.0     # shorter = bigger picture, same brightness (that depends on LED to wall)

# --- Plate -----------------------------------------------------------------------
PLATE = 90.0
PLATE_T = 1.6
TAB_W, TAB_H = 36.0, 9.0  # grip, sticks out above the box
TAB_R = 3.0              # tab corner radius
NOTCH_H, NOTCH_D = 1.0, 0.8  # chamfer under the tab's top edge for a scraper (51 deg, no support)

# --- Story plates: name and page number on the tab ---------------------------------
LABEL_CAP = 4.2          # letter height (p2s.MIN_EMBOSS_TEXT is 4)
LABEL_DEPTH = 0.6        # cut into the face that looks at the phone; leaves 1.0 mm
LABEL_Y = 5.3            # middle of name and dots above the plate's top edge (box top is at +2.35)
DOT_R, DOT_PITCH = 0.95, 3.2  # page number: holes through the tab, 1-4 on top, 5-8 below
DOT_ROWS = 2.9           # between the two rows of dots
LABEL_GAP = 3.0          # between the name and the dots
TAB_MARGIN = 4.0         # from the marks to the tab's side edges

# --- Box -------------------------------------------------------------------------
WALL = 5 * p2s.LINE_WIDTH                    # 2.1
INNER = PLATE + 2 * p2s.CLEARANCE_SLIDE      # 90.5
OUTER = INNER + 2 * WALL                     # 94.7
RAIL = 2.5               # how far the rails reach in, each side
RAIL_SLOPE = 2.8         # height of the sloped underside (a bit steeper than 45 deg)
SLOT = PLATE_T + 0.5
LIP_T = 0.8              # straight part of the front lip's edge
CORNER = 3.0

# --- Phone holder ------------------------------------------------------------------
PANEL_T = 2.6
FLOOR_T = 2.0
LIP_H = 18.0             # wall behind the phone
HOLDER_W = 150.0         # wide enough to stay under the phone's centre of gravity
WINDOW_W = 44.0
WINDOW_Z = (35.0, 82.0)  # above the table: LED anywhere from the phone's middle upwards
WINDOW_CUT = 14.0        # 45 deg top corners, leaves a 16 mm bridge
RIB_W, RIB_D = 4.0, 6.0  # ribs that plug into the back of the box
SNAP = 0.5               # height of the click ridge
SNAP_AT = 3.5            # from the back end of the box
SNAP_LEN = 40.0
EDGE = 0.5               # bottom edge chamfer

BOX_SEAT = LED_TO_PLATE - LED_TO_PANEL - PANEL_T     # back of the plate, from box back end
BOX_LEN = BOX_SEAT + SLOT + RAIL_SLOPE + LIP_T
AXIS_Z = OUTER / 2       # height of the box centre above the table


def square(size, z, r=0.0):
    s = RectangleRounded(size, size, r) if r else Rectangle(size, size)
    return Pos(0, 0, z) * s


def make_box():
    r_in = CORNER - WALL
    body = extrude(square(OUTER, 0, CORNER), BOX_LEN)
    body = chamfer(body.faces().sort_by(Axis.Z)[0].edges(), EDGE)
    body -= extrude(square(INNER, 0, r_in), BOX_LEN)

    # Rear rail: sloped underside, flat seat for the plate.
    opening = INNER - 2 * RAIL
    z0 = BOX_SEAT - RAIL_SLOPE - LIP_T
    ring = extrude(square(INNER + 0.2, z0), BOX_SEAT - z0)
    ring -= loft([square(INNER + 0.2, z0), square(opening, z0 + RAIL_SLOPE)])
    ring -= extrude(square(opening, z0), BOX_SEAT - z0)
    body += ring

    # Front lip on the bottom and the sides, sloped underside again.
    z1 = BOX_SEAT + SLOT
    lip = extrude(square(INNER + 0.2, z1), RAIL_SLOPE + LIP_T)
    lip -= loft([square(INNER, z1), square(opening, z1 + RAIL_SLOPE)])
    lip -= extrude(square(opening, z1), RAIL_SLOPE + LIP_T)
    body += lip

    # Open the top side in front of the seat so plates drop in from above.
    body -= Pos(0, OUTER / 2, BOX_SEAT) * Box(
        INNER, OUTER / 2, BOX_LEN, align=(Align.CENTER, Align.CENTER, Align.MIN))

    # Click grooves for the holder's ridges, in the left and right walls.
    g = SNAP + 0.15
    for s in (-1, 1):
        v = Polyline((s * (INNER / 2 - 0.2), 0, SNAP_AT - g - 0.3), (s * (INNER / 2 + g), 0, SNAP_AT),
                     (s * (INNER / 2 - 0.2), 0, SNAP_AT + g + 0.3), close=True)
        body -= extrude(make_face(v), (SNAP_LEN + 4) / 2, both=True)
    return body


def make_holder():
    depth = PANEL_T + PHONE_CHANNEL + PANEL_T
    # Y = 0 is the face that touches the box; everything for the phone is behind it.
    outline = Polyline((-HOLDER_W / 2, 0), (HOLDER_W / 2, 0), (HOLDER_W / 2, LIP_H),
                       (OUTER / 2, LIP_H + 26), (OUTER / 2, OUTER), (-OUTER / 2, OUTER),
                       (-OUTER / 2, LIP_H + 26), (-HOLDER_W / 2, LIP_H), close=True)
    # Plane.XZ's normal is -Y, so extruding goes backwards, away from the wall.
    panel = extrude(Plane.XZ * make_face(outline), PANEL_T)
    base = Pos(0, -depth / 2, 0) * Box(HOLDER_W, depth, FLOOR_T, align=(Align.CENTER, Align.CENTER, Align.MIN))
    lip = Pos(0, -depth + PANEL_T / 2, 0) * Box(
        HOLDER_W, PANEL_T, LIP_H, align=(Align.CENTER, Align.CENTER, Align.MIN))
    holder = panel + base + lip

    w, (zb, zt), c = WINDOW_W / 2, WINDOW_Z, WINDOW_CUT
    win = Polyline((-w, zb), (w, zb), (w, zt - c), (w - c, zt), (-w + c, zt), (-w, zt - c), close=True)
    holder -= extrude(Plane.XZ * make_face(win), PANEL_T)

    holder = chamfer(holder.faces().sort_by(Axis.Z)[0].edges(), EDGE)

    # Ribs plug into the box. Their sloped bottom starts just above the box's floor.
    gap = p2s.CLEARANCE_SNUG
    z0, z1 = WALL + gap + 0.5, OUTER - WALL - gap - 0.5
    for s in (-1, 1):
        x = s * (INNER / 2 - gap - RIB_W / 2)
        side = Polyline((0, z0), (RIB_D, z0 + RIB_D * 1.1), (RIB_D, z1 - 1), (RIB_D - 1, z1), (0, z1), close=True)
        rib = extrude(Plane.YZ * make_face(side), RIB_W / 2, both=True)
        holder += Pos(x, 0, 0) * rib
        xo = s * (INNER / 2 - gap)
        ridge = Polyline((xo - s * 0.2, SNAP_AT - SNAP - 0.2), (xo + s * (SNAP + gap), SNAP_AT),
                         (xo - s * 0.2, SNAP_AT + SNAP + 0.2), close=True)
        ridge = extrude(make_face(ridge), SNAP_LEN)
        holder += Pos(0, 0, AXIS_Z - SNAP_LEN / 2) * ridge
    return holder


def plate_shape(name, hole=None, tab_w=TAB_W, marks=None):
    """2D plate with its picture (and any marks) cut out; (0, 0) is the picture centre."""
    hole = PICTURES[name]() if hole is None else hole
    half = PICTURE / 2
    if not rect(-half, -half, half, half).contains(hole):
        raise ValueError(f"{name}: picture is larger than {PICTURE} mm: {hole.bounds}")
    p = PLATE / 2
    blank = rect(-p, -p, p, p).buffer(-1).buffer(1)
    tab = rect(-tab_w / 2, p - 5, tab_w / 2, p + TAB_H).buffer(-TAB_R).buffer(TAB_R)
    shape = blank.union(tab).difference(hole)
    if marks is not None:
        shape = shape.difference(marks)
    if isinstance(shape, MultiPolygon):
        raise ValueError(f"{name}: has loose islands")
    thin = shape.difference(shape.buffer(-0.75).buffer(0.8))
    if thin.area > 1.0:
        print(f"  {name}: {thin.area:.1f} mm2 of the plate is thinner than 1.5 mm")
    return shape


def story_marks(label, page):
    """Tab width, page dots (2D holes) and name (2D, to cut LABEL_DEPTH deep) for a story plate."""
    from matplotlib.font_manager import FontProperties
    from matplotlib.textpath import TextPath
    from shapely import affinity
    from shapely.geometry import Point

    loops = [Polygon2D(q) for q in TextPath((0, 0), label, size=10, prop=FontProperties(weight="bold")).to_polygons()]
    text = Polygon2D()
    for q in loops:
        text = text.symmetric_difference(q.buffer(0))
    x0, y0, x1, y1 = text.bounds
    k = LABEL_CAP / (y1 - y0)
    text = affinity.scale(text, k, k, origin=(x0, y0))
    text_w = (x1 - x0) * k
    dots_w = 3 * DOT_PITCH + 2 * DOT_R
    width = text_w + LABEL_GAP + dots_w
    tab_w = max(TAB_W, round(width + 2 * TAB_MARGIN))
    if tab_w > PLATE - 2 * TAB_R:
        raise ValueError(f"{label}: name too long for the tab ({tab_w} mm)")
    y = PLATE / 2 + LABEL_Y
    left = -width / 2
    text = affinity.translate(text, left - x0, y - LABEL_CAP / 2 - y0)
    dx = left + text_w + LABEL_GAP + DOT_R
    dots = [Point(dx + DOT_PITCH * (i % 4), y + DOT_ROWS / 2 - DOT_ROWS * (i // 4)).buffer(DOT_R, 24)
            for i in range(page)]
    return tab_w, MultiPolygon(dots) if len(dots) > 1 else dots[0], text


def scraper_notch(tab_w=TAB_W):
    """Cutter for a chamfer under the tab's top edge, so a scraper can get under the plate.

    The tab always sits above the box, so the notch never shows in the picture.
    """
    e, h, d = PLATE / 2 + TAB_H, NOTCH_H, NOTCH_D
    side = Polygon2D([(e - d - 0.5 * d / h, -0.5), (e + 1, -0.5), (e + 1, h + h / d)])  # (y, z)
    length = tab_w - 2 * TAB_R                                # straight part of the edge
    m = trimesh.creation.extrude_polygon(side, length)       # (y, z, x) -> (x, y, z)
    m.apply_transform(np.array([[0, 0, 1, -length / 2], [1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 0, 1.0]]))
    return m


def make_plate(name):
    plate = trimesh.creation.extrude_polygon(plate_shape(name), PLATE_T)
    return trimesh.boolean.difference([plate, scraper_notch()])


def make_story_plate(story, page):
    label, pictures = STORIES[story]
    tab_w, dots, text = story_marks(label, page)
    plate = trimesh.creation.extrude_polygon(
        plate_shape(f"{story}-{page}", pictures[page - 1](), tab_w, dots), PLATE_T)
    letters = [trimesh.creation.extrude_polygon(g, LABEL_DEPTH + 1) for g in getattr(text, "geoms", [text])]
    letters = trimesh.util.concatenate(letters)
    letters.apply_translation((0, 0, PLATE_T - LABEL_DEPTH))
    return trimesh.boolean.difference([plate, scraper_notch(tab_w), letters])


def story_sets():
    """gcode file -> [(story, page)], four plates to a file."""
    sets = {}
    for story, (_, pictures) in STORIES.items():
        n = len(pictures)
        for a in range(1, n + 1, 4):
            b = min(a + 3, n)
            sets[f"{story}-{a}-{b}"] = [(story, i) for i in range(a, b + 1)]
    return sets


# --- Export --------------------------------------------------------------------
if __name__ == "__main__":
    groups = {"projector": ["box", "phone-holder"]}
    groups |= {g: [f"plate-{n}" for n in names] for g, names in SETS.items()}
    groups |= {g: [f"plate-{s}-{i}" for s, i in pages] for g, pages in story_sets().items()}
    wanted = [a for a in sys.argv[1:] if not a.startswith("-")] or list(groups)
    for g in wanted:
        sub = ""                                   # story plates go to out/<story>/
        if g == "projector":
            parts = {"box": make_box(), "phone-holder": make_holder()}
        elif g in SETS:
            parts = {f"plate-{n}": make_plate(n) for n in SETS[g]}
        else:
            pages = story_sets()[g]
            sub = pages[0][0]
            parts = {f"plate-{s}-{i}": make_story_plate(s, i) for s, i in pages}
        export(parts, __file__, subdir=sub)

        if "--slice" in sys.argv:
            from printkit.slice import slice_to_3mf

            out = Path(__file__).resolve().parent / "out" / sub
            print(slice_to_3mf([out / f"{n}.stl" for n in groups[g]], out / f"{g}.gcode.3mf"))
