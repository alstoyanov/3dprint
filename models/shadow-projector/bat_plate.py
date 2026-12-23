"""Moving plate for the shadow projector: a bat that swings across a bright moon.

  bat-moon    plate with a round moon, stars and a pivot pin; fits the normal slot
  bat-lever   dark bat on a thin arm, hangs from the pin, moved by the knob on top
  bat-cap     pressed onto the pin to keep the lever on (print two, one is a spare)

Run:  python models/shadow-projector/bat_plate.py [--slice]
All parts are modelled as they print: flat, details upwards. X/Y as in pictures.py.
"""

import math
import sys
from pathlib import Path

import trimesh
from shapely import affinity
from shapely.geometry import Point, Polygon, box as rect
from shapely.ops import unary_union

import model as M
from pictures import ellipse, smooth, star
from printkit import p2s
from printkit.build import export

# --- Picture ---------------------------------------------------------------------
MOON_R = 26.0
MOON_Y = -6.0
STARS = [(-32, 31, 6), (32, 30, 5), (-33, -31, 5), (32, -31, 6)]

# --- Pivot (heights are above the plate's front face) ------------------------------
PIVOT_Y = 44.0
SPACER_R, SPACER_H = 8.0, 5.0   # carries the lever in front of the box's lip
PIN_R = 3.0                     # the lever turns on this
STUB_R, STUB_H = 2.2, 3.0       # the cap is pressed on this
PLAY = 0.4                      # end play of the lever under the cap
MAX_SWING = 49.0                # degrees each way: the bat is then clear of the moon
STOP_R, STOP_AT = 2.5, 15.0     # stop posts: radius, distance from the pivot

# --- Lever -----------------------------------------------------------------------
LEVER_T = 2.0
ARM = PIVOT_Y - MOON_Y          # pivot to bat: the bat crosses the moon's centre
ARM_W, ARM_THIN = 4.0, 1.6      # thin only where it crosses the moon
HUB_R = 8.0
KNOB_AT, KNOB_R = 22.0, 5.0

# --- Cap -------------------------------------------------------------------------
CAP_R, CAP_H = 5.5, 3.2
TAB_W = 56.0                    # wider than the normal tab: grip beside the pivot


def prism(shape, z0, z1):
    m = trimesh.creation.extrude_polygon(shape, z1 - z0)
    m.apply_translation([0, 0, z0])
    return m


def bat():
    """Bat centred on (0, 0), 26 mm across."""
    half = Polygon([(0, 3.2), (1.0, 3.4), (2.6, 6.6), (3.6, 1.8), (5.5, 2.6), (8.0, 5.6), (13, 4.2),
                    (11.6, 0.6), (10.6, -3.2), (8.4, -1.4), (6.6, -5.2), (4.0, -3.0), (0, -7.5)])
    wings = unary_union([half, affinity.scale(half, -1, 1, origin=(0, 0))])
    return smooth(unary_union([wings, ellipse(0, -0.5, 3.4, 5.5)]), 0.4)


def lever_shape():
    """2D lever with the pivot at (0, 0), hanging down."""
    thin_from = PIVOT_Y - (MOON_Y + MOON_R) - 2.0    # just above the moon
    arm = Polygon([(-ARM_W / 2, 0), (ARM_W / 2, 0), (ARM_W / 2, -thin_from + 4), (ARM_THIN / 2, -thin_from),
                   (ARM_THIN / 2, -ARM), (-ARM_THIN / 2, -ARM), (-ARM_THIN / 2, -thin_from),
                   (-ARM_W / 2, -thin_from + 4)])
    handle = unary_union([rect(-2.5, 0, 2.5, KNOB_AT), Point(0, KNOB_AT).buffer(KNOB_R, 32)])
    hole = Point(0, 0).buffer(PIN_R + p2s.CLEARANCE_SLIDE + p2s.HOLE_COMPENSATION, 64)
    solid = unary_union([Point(0, 0).buffer(HUB_R, 64), arm, handle, affinity.translate(bat(), 0, -ARM)])
    return solid.difference(hole)


def picture():
    return unary_union([Point(0, MOON_Y).buffer(MOON_R, 96), *[star(x, y, r, 8) for x, y, r in STARS]])


def pivot_plate(light, pivot_at, posts, post_r, spacer_r=SPACER_R, tab_w=M.TAB_W):
    """Normal plate with the holes `light`, a pivot pin and stop posts at the given points."""
    p, t = M.PLATE / 2, M.PLATE_T
    blank = rect(-p, -p, p, p).buffer(-1).buffer(1)
    tab = rect(-tab_w / 2, p - 5, tab_w / 2, p + M.TAB_H).buffer(-M.TAB_R).buffer(M.TAB_R)
    pivot = Point(pivot_at)
    shape = blank.union(tab).difference(light)
    if shape.geom_type != "Polygon":
        raise ValueError("plate has loose islands")
    top = t + SPACER_H + LEVER_T + PLAY
    lead = 0.6  # tapered tip of the stub, so the cap finds its way
    tip = trimesh.creation.cone(STUB_R, STUB_R * 4, sections=128)
    tip = trimesh.intersections.slice_mesh_plane(tip, [0, 0, -1], [0, 0, lead], cap=True)
    tip.apply_translation([*pivot_at, top + STUB_H - lead])
    plate = trimesh.boolean.union([
        prism(shape, 0, t),
        prism(pivot.buffer(spacer_r, 64), t - 0.4, t + SPACER_H),
        prism(pivot.buffer(PIN_R, 64), t, top),
        prism(pivot.buffer(STUB_R, 64), t, top + STUB_H - lead),
        tip,
        *[prism(Point(q).buffer(post_r, 32), t - 0.4, t + SPACER_H + LEVER_T) for q in posts],
    ])
    return trimesh.boolean.difference([plate, M.scraper_notch(tab_w)])


def make_plate():
    # Posts stop the arm's edge at MAX_SWING.
    a = math.radians(MAX_SWING) + math.asin((ARM_W / 2 + STOP_R) / STOP_AT)
    posts = [(s * STOP_AT * math.sin(a), PIVOT_Y - STOP_AT * math.cos(a)) for s in (-1, 1)]
    return pivot_plate(picture(), (0, PIVOT_Y), posts, STOP_R, tab_w=TAB_W)


def make_cap():
    """Ring with three small ribs that get squashed when it is pressed on."""
    ribs = [Point(2.6 * math.cos(a), 2.6 * math.sin(a)).buffer(0.45, 16)
            for a in (math.radians(90 + 120 * i) for i in range(3))]
    hole = Point(0, 0).buffer(STUB_R + 0.1 + p2s.HOLE_COMPENSATION, 64).difference(unary_union(ribs))
    return prism(Point(0, 0).buffer(CAP_R, 64).difference(hole), 0, CAP_H)


if __name__ == "__main__":
    export({"bat-moon": make_plate(), "bat-lever": prism(lever_shape(), 0, LEVER_T), "bat-cap": make_cap()}, __file__)
    if "--slice" in sys.argv:
        from printkit.slice import slice_to_3mf

        out = Path(__file__).resolve().parent / "out"
        stls = [out / f"{n}.stl" for n in ("bat-moon", "bat-lever", "bat-cap", "bat-cap")]
        print(slice_to_3mf(stls, out / "bat.gcode.3mf"))
