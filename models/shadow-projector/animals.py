"""Moving animal plates for the shadow projector.

A bright scene with a dark animal. One part of the animal (trunk, neck, tail, jaw) is
a lever on a pivot pin. Its arm runs behind the animal's body to a knob beside the box,
so on the wall only the animal is seen moving.

  <name>-scene    plate with the scene, pivot pin and two stop posts; normal slot
  <name>-lever    the moving part with arm and knob
  bat-cap         keeps the lever on, same cap as the bat (print two, one is a spare)

Run:  python models/shadow-projector/animals.py [names...] [--slice]
Drawn as seen from the front (bat side, facing the wall); X/Y as in pictures.py.
"""

import math
import sys
from dataclasses import dataclass
from pathlib import Path

from shapely import affinity
from shapely.geometry import LineString, Point, Polygon, box as rect
from shapely.ops import unary_union

import bat_plate as B
from pictures import ellipse, smooth, spline, taper
from printkit import p2s

HUB_R = 6.5
ARM_W = 4.0
KNOB = (60.0, 5.0)       # x of the knob's centre (box side is at 47), radius
POST_X, POST_R = 39.0, 2.0   # stop posts stand in the dark border right of the scene
BASE = -28.0             # ground level
SCENE = rect(-36, -36, 34, 36).buffer(-5).buffer(5)


@dataclass
class Animal:
    light: object        # area that lets light through (without the moving part)
    part: object         # the moving part, drawn in the middle pose
    pivot: tuple
    arm: float           # direction of the arm in the middle pose, degrees
    swing: tuple         # lever rotation from the middle pose, degrees (counter-clockwise +)


def ground(points):
    return Polygon([(-45, -45), *points, (45, -45)])


def elephant():
    pivot = (0, 5)
    body = ellipse(24, -1, 23, 17)
    head = ellipse(0, 6, 11.5, 12)
    legs = [Polygon([(x - 4.5, -5), (x + 4.5, -5), (x + 4, -30), (x - 4, -30)]) for x in (9, 20, 32)]
    eye = Point(-3.5, 14.2).buffer(1.6, 16)
    dark = smooth(unary_union([body, head, *legs, ground([(-45, BASE), (45, BASE)])]), 0.9)
    trunk = taper([(-2, 4), (-11, 2), (-19, -5), (-24, -14), (-31, -16)], 6.0, 2.2)
    return Animal(SCENE.difference(dark).union(eye), trunk, pivot, -8, (-18, 18))


def giraffe():
    pivot = (12, -5)
    body = ellipse(22, -6, 17, 10, -4)
    shoulder = ellipse(12, -5, 8, 8)
    bush = unary_union([ellipse(39, -10, 13, 18), rect(32.5, -30, 45, -10)])
    legs = [Polygon([(x - 2, -8), (x + 2, -8), (x + 1.5, -30), (x - 1.5, -30)]) for x in (7, 13.5, 24, 30)]
    canopy = unary_union([ellipse(-32, 35, 15, 7), ellipse(-22, 37, 12, 5), ellipse(-38, 29, 7, 6)])
    dark = smooth(unary_union([body, shoulder, bush, *legs, canopy, ground([(-45, BASE), (45, BASE)])]), 0.7)
    neck = taper([(12, -5), (4, 5), (-4, 17), (-9, 25)], 6.0, 2.6)
    head = unary_union([ellipse(-13, 25.5, 7, 3.4, 22), taper([(-8, 26), (-6.5, 32)], 1.1, 1.3),
                        ellipse(-4.6, 27.6, 3.2, 1.5, 15)])
    return Animal(SCENE.difference(dark), smooth(unary_union([neck, head]), 0.4), pivot, 0, (-22, 24))


def dog():
    pivot = (3, -20)
    body = Polygon(spline([(-13, 8), (-4, 7), (4, -6), (9.5, -19), (8, -30), (-8, -31), (-17, -30),
                           (-15, -14), (-17, -2)], closed=True))
    head = unary_union([ellipse(-12, 16, 9, 8), ellipse(-22, 12.5, 7, 4.2, -6), Point(-28, 14).buffer(1.9, 16),
                        ellipse(-5.5, 13.5, 3.6, 8.5, 12)])
    front = Polygon([(-18, -5), (-10, -5), (-12, -30), (-20, -30)])
    eye = Point(-15.5, 18).buffer(1.5, 16)
    # The hill hides the arm; its slope is the arm's highest position.
    hill = ground([(-45, BASE), (0, BASE), (8, -14), (34, -1), (45, 4)])
    house = Polygon([(24.5, -10), (24.5, 9), (21.5, 9), (34, 22), (45, 22), (45, -10)])
    door = unary_union([rect(28.3, -0.5, 34, 5), Point(31.8, 5).buffer(3.5, 24).intersection(SCENE)])
    gap = Polygon([(-10.5, -28), (-5.5, -28), (-8.5, -15)])   # between front and hind leg
    dark = smooth(unary_union([body, head, front, hill, house]), 0.7).difference(gap)
    tail = taper([(3, -20), (9, -14), (13, -3), (12, 10)], 3.4, 1.9)
    return Animal(SCENE.difference(dark).union(eye).union(door), tail, pivot, 4, (-20, 20))


def crocodile():
    pivot = (6, -9)
    body = unary_union([ellipse(26, -13, 26, 12), ellipse(6, -10, 9, 8.5)])
    spikes = [Polygon([(x - 3, -4), (x + 3, -4), (x + 1, y)]) for x, y in ((17, 2.5), (24, 3), (31, 2.5))]
    lower = Polygon([(6, -11), (-10, -15), (-32, -15.5), (-34, -18.5), (-31, -21), (10, -23)])
    teeth = [Polygon([(x - 1.8, -16.5), (x + 1.8, -16.5), (x, -11.4)]) for x in (-28, -21, -14)]
    feet = [rect(x - 3.5, -30, x + 3.5, -15) for x in (13, 29)]
    palm = unary_union([taper([(30, -5), (28, 10), (22, 22)], 2.6, 1.9),
                        *[taper([(22, 22), (22 + dx * .55, 22 + dy * .5 + 4), (22 + dx, 22 + dy)], 2.4, 1.2)
                          for dx, dy in ((-18, -3), (-10, -11), (13, -6), (-8, 8), (9, 6))]])
    dark = smooth(unary_union([body, *spikes, *feet, lower, palm, ground([(-45, BASE), (45, BASE)])]), 0.4)
    dark = unary_union([dark, *teeth])
    jaw = Polygon(spline([(8, -3), (2, 1.5), (-4, -0.5), (-14, -2), (-24, -2.5), (-30, 0.2), (-34, -2.5),
                          (-32, -7), (-18, -8), (4, -12)], closed=True, steps=8))
    fangs = [Polygon([(x - 1.8, -6.5), (x + 1.8, -6.5), (x, -11.8)]) for x in (-24.5, -17.5, -10.5)]
    upper = unary_union([jaw, *fangs])
    # Drawn closed; turn it to the middle pose.
    upper = affinity.rotate(upper, -14, origin=pivot)
    return Animal(SCENE.difference(dark), upper, pivot, -6, (-14, 14))


ANIMALS = {"elephant": elephant, "giraffe": giraffe, "dog": dog, "crocodile": crocodile}


def polar(origin, r, deg):
    return origin[0] + r * math.cos(math.radians(deg)), origin[1] + r * math.sin(math.radians(deg))


def lever_shape(a: Animal, turn=0.0):
    """2D lever in plate coordinates, turned from the middle pose."""
    reach = (KNOB[0] - a.pivot[0]) / math.cos(math.radians(a.arm))
    knob = polar(a.pivot, reach, a.arm)
    solid = unary_union([a.part, Point(a.pivot).buffer(HUB_R, 64), Point(knob).buffer(KNOB[1], 32),
                         LineString([a.pivot, knob]).buffer(ARM_W / 2)])
    hole = Point(a.pivot).buffer(B.PIN_R + p2s.CLEARANCE_SLIDE + p2s.HOLE_COMPENSATION, 64)
    return affinity.rotate(solid.difference(hole), turn, origin=a.pivot)


def posts(a: Animal):
    out = []
    for turn, side in zip(a.swing, (-1, 1)):
        deg = a.arm + turn
        for _ in range(20):  # find the post on x = POST_X that touches the arm here
            r = (POST_X - a.pivot[0]) / math.cos(math.radians(deg))
            deg = a.arm + turn + side * math.degrees(math.asin((ARM_W / 2 + POST_R) / r))
        out.append(polar(a.pivot, r, deg))
    return out


def scene_plate(a: Animal):
    return B.pivot_plate(a.light, a.pivot, posts(a), POST_R, spacer_r=HUB_R)


if __name__ == "__main__":
    from printkit.build import export

    names = [n for n in sys.argv[1:] if not n.startswith("-")] or list(ANIMALS)
    out = Path(__file__).resolve().parent / "out"
    for n in names:
        a = ANIMALS[n]()
        lever = B.prism(affinity.translate(lever_shape(a), -a.pivot[0], -a.pivot[1]), 0, B.LEVER_T)
        export({f"{n}-scene": scene_plate(a), f"{n}-lever": lever}, __file__)
        if "--slice" in sys.argv:
            from printkit.slice import slice_to_3mf

            B.make_cap().export(out / f"{n}-cap.stl")
            stls = [out / f"{n}-{q}.stl" for q in ("scene", "lever", "cap", "cap")]
            print(slice_to_3mf(stls, out / f"{n}.gcode.3mf"))
