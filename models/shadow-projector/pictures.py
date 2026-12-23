"""Pictures for the shadow projector plates, as shapely shapes (the holes to cut).

Every function returns the area that lets light through, centred on (0, 0) and inside
an 80 x 80 mm square. Y is up. The wall shows the plate as seen from the phone's side.

Rules: details of the hole >= 3 mm (smaller ones blur away), strips of plastic between
holes >= 1.6 mm, and no loose islands (model.py checks this).
"""

import math

import numpy as np
from shapely import affinity
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import unary_union


def spline(points, closed=False, steps=16):
    """Catmull-Rom curve through the points."""
    p = [np.array(q, float) for q in points]
    p = [p[-1], *p, p[0], p[1]] if closed else [2 * p[0] - p[1], *p, 2 * p[-1] - p[-2]]
    out = []
    for a, b, c, d in zip(p, p[1:], p[2:], p[3:]):
        for t in np.linspace(0, 1, steps, endpoint=False):
            out.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t**2
                              + (3 * b - a - 3 * c + d) * t**3))
    if not closed:
        out.append(p[-2])
    return out


def ellipse(x, y, rx, ry, angle=0):
    return affinity.rotate(affinity.scale(Point(x, y).buffer(1, 32), rx, ry), angle)


def taper(points, r0, r1):
    """A curved limb whose radius goes from r0 to r1 (tails, necks)."""
    c = spline(points)
    n = len(c) - 1
    dots = [Point(q).buffer(r0 + (r1 - r0) * i / n, 16) for i, q in enumerate(c)]
    return unary_union([unary_union([a, b]).convex_hull for a, b in zip(dots, dots[1:])])


def star(x, y, r, angle=0):
    pts = []
    for i in range(10):
        a = math.radians(90 + angle + 36 * i)
        rr = r if i % 2 == 0 else r * 0.48
        pts.append((x + rr * math.cos(a), y + rr * math.sin(a)))
    return Polygon(pts)


def smooth(shape, r):
    """Round inner corners, then outer ones."""
    return shape.buffer(r).buffer(-2 * r).buffer(r)


def moon():
    crescent = Point(-8, 0).buffer(31, 64).difference(Point(7, 7).buffer(26, 64))
    stars = [star(11, 10, 10, 8), star(29, 28, 7, -10), star(30, -8, 6, 15), star(4, 31, 5, 0)]
    return unary_union([smooth(crescent, 0.8), *stars])


def cat():
    head = ellipse(-5, 15, 14, 12)
    ears = [Polygon([(-18.9, 14), (-18, 34), (-6, 25)]), Polygon([(8.9, 14), (8, 34), (-4, 25)])]
    body = Polygon(spline([(-5, 12), (4, 4), (12, -12), (14, -28), (10, -35), (-5, -36),
                           (-20, -35), (-22, -28), (-19, -12), (-13, 4)], closed=True))
    tail = taper([(6, -32), (20, -33), (30, -26), (30, -13), (23, -4), (26, 6)], 3.6, 2.4)
    return smooth(unary_union([head, *ears, body, tail]), 0.8)


def dinosaur():
    body = ellipse(-2, -8, 20, 12.5, -4)
    neck = taper([(10, -4), (19, 6), (22, 18), (24, 27)], 8.5, 3.6)
    head = ellipse(29, 28, 8, 4.6, -10)
    tail = taper([(-14, -8), (-26, -10), (-34, -4), (-37, 6)], 8.5, 1.7)
    legs = [Polygon([(x - 4, -10), (x + 4, -10), (x + 3.6, -31), (x - 3.6, -31)])
            for x in (-16, -5, 6, 16)]
    legs = [affinity.translate(leg, 0, dy) for leg, dy in zip(legs, (0, 2, 2, 0))]
    return smooth(unary_union([body, neck, head, tail, *legs]), 0.9)


def rocket():
    right = spline([(0, 37), (7, 27), (11, 14), (11.5, 0), (8, -16)])
    hull = Polygon([*right, *[(-x, y) for x, y in reversed(right)]])
    hull = hull.difference(box(-20, 19, 20, 21))                 # nose cone line
    window = Point(0, 7).buffer(5.2, 32)                         # dark porthole...
    hull = hull.difference(window).difference(box(-20, 6.2, 20, 7.8))  # ...and its bridges
    fin = Polygon(spline([(13.2, -3), (20, -10), (22, -24)]) + [(14, -19), (10.3, -17)])
    fins = [fin, affinity.scale(fin, -1, 1, origin=(0, 0))]
    flame = Polygon(spline([(-6.5, -18.5), (-7, -25), (0, -37), (7, -25), (6.5, -18.5)]))
    tilted = affinity.rotate(unary_union([hull, *fins, flame]), -20, origin=(0, 0))
    stars = [star(-27, 24, 6.5, 10), star(29, -14, 5.5, -8), star(-31, 2, 5, 0)]
    return unary_union([tilted, *stars])


# --- Set 2: winter and animals -----------------------------------------------------

def line(points, width):
    return LineString(points).buffer(width / 2, cap_style="round")


def christmas_tree():
    tiers = [Polygon([(-9, 14), (9, 14), (2, 26), (-2, 26)]),
             Polygon([(-16, 0), (16, 0), (7.5, 12), (-7.5, 12)]),
             Polygon([(-23, -16), (23, -16), (13.5, -2), (-13.5, -2)])]
    trunk = box(-4, -27, 4, -18)
    gift = box(13, -38, 28, -25).difference(box(19.6, -40, 21.4, -10))
    bow = [ellipse(17.2, -21.3, 2.8, 1.7, -25), ellipse(23.8, -21.3, 2.8, 1.7, 25)]
    small = box(-24, -38, -11, -26).difference(box(-30, -32.9, 0, -31.1))
    snow = [star(-26, 24, 5), star(27, 20, 6, 12), star(-29, 4, 4.5, 20), star(31, -3, 4.5, -10)]
    return unary_union([*[smooth(t, 0.8) for t in tiers], trunk, gift, *bow, small,
                        star(0, 33, 6.4), *snow])


def snowman():
    head = Point(0, 13).buffer(10.5, 48)
    middle = Point(0, -5).buffer(13, 48)
    bottom = Point(0, -23).buffer(15, 48).intersection(box(-20, -35, 20, 0))
    scarf = box(-20, 3.6, 20, 5.6)                    # dark lines keep the parts apart
    belt = box(-20, -15, 20, -13)
    body = unary_union([head, middle, bottom]).difference(unary_union([scarf, belt]))
    nose = Polygon([(-9, 16), (-21, 12.6), (-9, 11)])       # carrot, seen from the side
    hat = unary_union([box(-7.5, 25.6, 7.5, 37), box(-13, 24.6, 13, 27.8)])
    body = body.difference(box(-20, 22.6, 20, 24.6)).union(nose)
    arms = [line([(13.5, -2), (24, 6), (30, 8)], 2.8), line([(24, 6), (26, 14)], 2.6)]
    arms += [affinity.scale(a, -1, 1, origin=(0, 0)) for a in arms]
    snow = [star(-28, 27, 5.5), star(28, 27, 4.8, 15), star(-29, -14, 4.8, 10), star(29, -18, 5.5, -8)]
    return unary_union([body, hat, *arms, *snow])


def owl():
    moon_ = Point(0, 0).buffer(38, 96)
    body = ellipse(0, -2, 13.5, 19)
    head = ellipse(0, 13, 13, 9.5)
    tufts = [Polygon([(-13, 12), (-13.5, 27), (-3, 21)]), Polygon([(13, 12), (13.5, 27), (3, 21)])]
    dark = smooth(unary_union([body, head, *tufts]), 0.8)
    eyes = [Point(x, 13).buffer(4.2, 32) for x in (-5.4, 5.4)]
    beak = Polygon([(-2.2, 7), (2.2, 7), (0, 2.2)])
    chest = [line([(x - 2.4, y + 1.2), (x, y - 1.2), (x + 2.4, y + 1.2)], 2.2)
             for x, y in ((-4.6, -4), (4.6, -4), (0, -9.5))]
    branch = taper([(-40, -19), (-15, -22), (12, -20), (40, -25)], 3.6, 2.2)
    twig = taper([(22, -21), (28, -14), (30, -7)], 1.8, 1.2)
    leaf = [ellipse(26.5, -9, 5, 2.6, 60), ellipse(-27, -13, 5.5, 2.6, 60)]
    tail = Polygon([(-5, -15), (5, -15), (3.5, -31), (-3.5, -31)])
    return moon_.difference(unary_union([dark, branch, twig, *leaf, tail])).union(
        unary_union([*eyes, beak, *chest]))


def butterfly():
    upper = Polygon(spline([(1.6, 3), (8, 18), (22, 31), (34, 28), (34, 13), (22, 1), (8, -2)], closed=True))
    lower = Polygon(spline([(1.6, -4), (12, -5), (24, -8), (27, -20), (19, -31), (9, -24)], closed=True))
    wing = unary_union([upper, lower])
    veins = [line([(0, 0), (40, 45)], 1.8), line([(0, 0), (42, 24)], 1.8), line([(0, -3.2), (40, -4)], 2.0),
             line([(0, -5), (34, -34)], 1.8)]
    wing = wing.difference(unary_union(veins)).difference(box(-5, -45, 1.8, 45))
    wing = unary_union([g for g in getattr(wing, "geoms", [wing]) if g.area > 8]).buffer(-0.3).buffer(0.3)
    feeler = line(spline([(2.8, 13), (5, 24), (11, 34)]), 2.4)
    feeler = feeler.difference(upper.buffer(1.8))
    feeler = unary_union([g for g in getattr(feeler, "geoms", [feeler]) if g.area > 8])
    half = unary_union([wing, feeler])
    return unary_union([half, affinity.scale(half, -1, 1, origin=(0, 0))])


# --- Set 3 --------------------------------------------------------------------------

def wave(y, x0, x1, width=3.2, height=1.8, length=12.0):
    xs = np.linspace(x0, x1, 80)
    return line([(x, y + height * math.sin(2 * math.pi * x / length)) for x in xs], width)


def whale():
    body = Polygon(spline([(-34, -4), (-30, 9), (-16, 15), (2, 11), (16, 1), (25, 1), (28, 7), (32, 6),
                           (29, -5), (18, -14), (0, -19), (-22, -18)], closed=True))
    fluke = [ellipse(24, 15, 9, 3.6, -28), ellipse(34, 13, 3.8, 8, -18)]
    mouth = line(spline([(-40, -6), (-28, -8), (-18, -5)]), 1.8)
    fin = line(spline([(-8, -24), (-7, -14), (0, -9)]), 1.8)
    spout = [taper([(-14, 19), (-14, 26), (-21, 32), (-27, 27)], 1.6, 1.7),
             taper([(-14, 19), (-14, 26), (-7, 32), (-1, 27)], 1.6, 1.7)]
    shape = smooth(unary_union([body, *fluke]), 0.8).difference(unary_union([mouth, fin]))
    return unary_union([shape, *spout, wave(-28, -34, 34), wave(-35, -26, 28)])


def sailboat():
    hull = Polygon([(-27, -13), (29, -13), (20, -25), (-19, -25)])
    main = Polygon([(2, -10), (2, 31), (25, -10)])
    jib = Polygon([(-1.2, -10), (-1.2, 25), (-22, -10)])
    flag = Polygon([(2, 33), (2, 38.5), (11, 35.8)])
    sun = Point(-25, 24).buffer(7.5, 48)
    return unary_union([smooth(q, 0.6) for q in (hull, main, jib)] + [flag, sun, wave(-32, -36, 36)])


def castle():
    sky = box(-37, -34, 37, 37).buffer(-4).buffer(4)

    def tower(x, w, top, teeth=3):
        t = [box(x - w / 2, -40, x + w / 2, top)]
        step = w / (2 * teeth - 1)
        t += [box(x - w / 2 + 2 * i * step, top - 1, x - w / 2 + (2 * i + 1) * step, top + 3.4) for i in range(teeth)]
        return unary_union(t)

    def roof(x, w, y, h):
        return unary_union([Polygon([(x - w / 2 - 2, y), (x + w / 2 + 2, y), (x, y + h)]),
                            line([(x, y + h - 2), (x, y + h + 7)], 1.6),
                            Polygon([(x, y + h + 7.6), (x, y + h + 2.6), (x + 7, y + h + 5.1)])])

    dark = unary_union([tower(0, 50, -10, 7), tower(-24, 13, 8), tower(24, 13, 8), tower(0, 16, 4),
                        roof(0, 16, 6, 17), box(-8, 0, 8, 7), box(-40, -40, 40, -29)])
    door = unary_union([box(-5, -29, 5, -20), Point(0, -20).buffer(5, 32)])
    windows = [unary_union([box(x - 1.7, y, x + 1.7, y + 4), Point(x, y + 4).buffer(1.7, 16)])
               for x, y in ((-24, -4), (24, -4), (-24, -18), (24, -18), (0, -4), (-13, -20), (13, -20))]
    return sky.difference(dark).union(unary_union([door, *windows]))


def rabbit():
    body = ellipse(8, -14, 18, 16, -12)
    chest = ellipse(-6, -10, 11, 15, 15)
    head = ellipse(-13, 9, 11, 8.5, 12)
    ears = [ellipse(-9, 26, 3.6, 12, 4), ellipse(1, 23, 3.4, 12, -24)]
    paws = [ellipse(-14, -28, 8, 3.2), ellipse(8, -29, 15, 3.6)]
    tail = Point(28, -13).buffer(5.5, 32)
    shape = smooth(unary_union([body, chest, head, *ears, *paws]), 0.8)
    leg = line(spline([(-1, -34), (0, -20), (8, -11), (17, -13), (20, -20)]), 1.8)
    grass = [Polygon([(x - 1.9, -37.5), (x + 1.9, -37.5), (x + d, -37.5 + h)])
             for x, d, h in ((-33, -2, 13), (-28.5, 1, 9), (32, 2, 13), (27.5, -1, 0.1))][:3]
    shape = shape.difference(leg)
    return unary_union([shape, tail.difference(shape.buffer(1.8)), *grass])


# --- Set 4 --------------------------------------------------------------------------

def fish():
    body = Polygon(spline([(-31, 0), (-26, 9), (-14, 15), (2, 14), (14, 7), (19, 2), (19, -2), (14, -7),
                           (2, -14), (-14, -15), (-26, -9)], closed=True))
    tail = Polygon(spline([(16, 0), (25, 9), (34, 15), (31, 0), (34, -15), (25, -9)], closed=True))
    fins = [Polygon(spline([(-12, 12), (-6, 22), (6, 24), (10, 11)], closed=True)),
            Polygon(spline([(-6, -12), (0, -21), (6, -19), (8, -11)], closed=True))]
    shape = smooth(unary_union([body, tail, *fins]), 0.8)
    # Dark lines cut right across, so the eye can hang on the gill line.
    gill = line(spline([(-17, 20), (-14, 8), (-14, -8), (-17, -20)]), 1.8)
    stripes = [line(spline([(x - 2, 26), (x + 1, 0), (x - 2, -26)]), 1.8) for x in (1, 14)]
    eye = Point(-17.2, 4.5).buffer(2.6, 24)
    shape = shape.difference(unary_union([gill, *stripes, eye]))
    bubbles = [Point(-34, 12).buffer(2.2, 24), Point(-36, 20.5).buffer(3, 24), Point(-32, 30.5).buffer(3.8, 32)]
    weed = [taper([(x, -37.5), (x + 2 * s, -31), (x - 1 * s, -25), (x + 1.5 * s, -18 - h)], 2.0, 1.5)
            for x, s, h in ((-24, 1, 0), (24, -1, -3), (31, 1, 2))]
    return unary_union([shape, *bubbles, *weed])


def octopus():
    porthole = Point(0, 0).buffer(38, 96)
    head = unary_union([ellipse(0, 14, 15, 16), ellipse(0, -1, 12.5, 8)])
    arms = [  # (path, end radius); the first four reach the rim and hold the octopus
        ([(-9, -2), (-20, -4), (-30, -1), (-41, 2)], 1.8),
        ([(9, -2), (20, -4), (30, -1), (41, 2)], 1.8),
        ([(-6, -6), (-14, -18), (-14, -30), (-20, -40)], 1.8),
        ([(6, -6), (14, -18), (14, -30), (20, -40)], 1.8),
        ([(-9, -5), (-22, -14), (-30, -22), (-26, -27), (-21, -23)], 1.4),
        ([(9, -5), (22, -14), (30, -22), (26, -27), (21, -23)], 1.4),
        ([(-2, -7), (-4, -20), (-1, -30), (4, -30), (4, -25)], 1.4),
    ]
    dark = unary_union([head, *[taper(p, 3.4, r) for p, r in arms]])
    eyes = [ellipse(x, 12, 3.6, 4.6) for x in (-6, 6)]
    pupils = [Point(x + 1.4, 10.4).buffer(1.9, 16) for x in (-6, 6)]  # touch the rim: no islands
    eyes = [e.difference(p) for e, p in zip(eyes, pupils)]
    smile = line(spline([(-4.5, 3.5), (0, 1.2), (4.5, 3.5)]), 2.4)
    return porthole.difference(smooth(dark, 0.8)).union(unary_union([*eyes, smile]))


def horse():
    body = Polygon(spline([(-23, 7), (-10, 6), (2, 9), (12, 4), (14, -3), (10, -9), (-4, -10),
                           (-17, -9), (-25, -2)], closed=True))
    neck_head = Polygon(spline([(0, 9), (7, 20), (14, 28), (18, 31.5), (22, 30.5), (29, 23.5), (34.5, 17.5),
                                (34, 14.5), (30, 13), (25, 15.5), (21, 16.5), (17, 9), (13, 1)], closed=True))
    ear = Polygon([(16.5, 30), (17.5, 36.5), (21, 31)])
    tail = taper([(-23, 5), (-29, 3), (-33, -6), (-32, -19)], 3.6, 2.2)
    legs = [
        taper([(-20, -4), (-18, -14), (-21, -22), (-20, -32)], 4.0, 1.7),   # hind, far
        taper([(-14, -4), (-12, -14), (-15, -22), (-13.5, -32)], 4.0, 1.7),  # hind, near
        taper([(6, -5), (6, -18), (6, -32)], 3.2, 1.7),                     # front, standing
        taper([(10, -5), (13, -14), (18, -19), (17, -25)], 3.2, 1.7),       # front, lifted
    ]
    hooves = [box(x - 2.1, -34.6, x + 2.1, -31) for x in (-20, -13.5, 6)]
    hooves.append(affinity.rotate(box(14.9, -27, 19.1, -24), 25, origin=(17, -25)))
    shape = smooth(unary_union([body, neck_head, ear, tail, *legs, *hooves]), 0.8)
    mane = line(spline([(-0.5, 9.5), (6.5, 12.5), (11.2, 17), (18.2, 25), (21, 33)]), 1.8)  # crosses the outline at both ends
    # No bright ground line: hooves standing on one would close off the dark between the legs.
    grass = [Polygon([(x - 1.9, -34.6), (x + 1.9, -34.6), (x + d, -34.6 + h)])
             for x, d, h in ((-33, -2, 11), (-27.5, 1, 8), (26.5, 2, 10), (32, 1, 7))]
    return unary_union([shape.difference(mane), *grass])


def stegosaurus():
    """Deep body, short thick legs, small low head, plates along the arched back, spiked tail."""
    body = Polygon(spline([(-38, -13), (-35.5, -9.5), (-30, -8.5), (-21, -1), (-7, 8), (6, 10.5), (18, 6.5),
                           (28, 0), (36, -3), (39, -4.5), (37, -6.5), (28, -6.5), (18, -10.5), (9, -15.5),
                           (-4, -17.5), (-16, -15.5), (-24, -12.5), (-30, -13.5), (-34.5, -16), (-38, -15.5)],
                          closed=True))
    # Plates stand on the back, pointing away from it, biggest over the hips.
    back = LineString(spline([(-22, -1.5), (-12, 5), (0, 9.5), (12, 9), (22, 3.5), (29, -0.5)], steps=40))
    plates = []
    for t, h, w in ((0.05, 7, 2.6), (0.21, 10.5, 3.2), (0.38, 13.5, 3.7), (0.55, 13, 3.7), (0.72, 10, 3.2),
                    (0.88, 7, 2.6)):
        p0, p1 = back.interpolate(t - 0.01, normalized=True), back.interpolate(t + 0.01, normalized=True)
        a = math.degrees(math.atan2(p1.y - p0.y, p1.x - p0.x))
        kite = Polygon([(-w * 0.45, -2), (-w, h * 0.45), (0, h), (w, h * 0.45), (w * 0.45, -2)])
        c = back.interpolate(t, normalized=True)
        plates.append(affinity.translate(affinity.rotate(kite, a, origin=(0, 0)), c.x, c.y))
    spikes = [Polygon([(x - 1.6, y), (x + 1.6, y), (x + dx, y + 7.5)])
              for x, y, dx in ((30.5, -2.5, 2.5), (35.5, -4.5, 2.8))]
    # Walking: each pair spread apart, the hind legs heavier at the hip.
    stance = ((-21, -25, 3.1), (-13.5, -12.5, 3.1), (0, -1.5, 4.3), (9.5, 13, 4.3))   # hip x, foot x, radius
    legs = [taper([(hx, -9), ((hx + fx) / 2, -19), (fx, -27.5)], r, r * 0.8) for hx, fx, r in stance]
    feet = [ellipse(fx, -28.6, r * 0.8 + 0.9, 1.7) for hx, fx, r in stance]
    thigh = ellipse(5, -10, 9, 7.5, 10)
    shape = smooth(unary_union([body, *plates, *spikes, thigh, *legs, *feet]), 0.6)
    sun = Point(-27, 26).buffer(7, 48)
    ferns = [taper([(x, -36), (x + d, -30), (x + 2 * d, -25)], 1.8, 1.5) for x, d in ((24, -1.5), (30, 0), (36, 1.2))]
    return unary_union([shape, sun, *ferns])


SETS = {  # gcode file -> the pictures on it (four fit on the printer's plate)
    "plates": {"moon": moon, "cat": cat, "dinosaur": dinosaur, "rocket": rocket},
    "plates-2": {"christmas-tree": christmas_tree, "snowman": snowman, "owl": owl, "butterfly": butterfly},
    "plates-3": {"whale": whale, "sailboat": sailboat, "castle": castle, "rabbit": rabbit},
    "plates-4": {"fish": fish, "octopus": octopus, "horse": horse, "stegosaurus": stegosaurus},
}
PICTURES = {name: f for group in SETS.values() for name, f in group.items()}
