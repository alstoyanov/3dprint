"""Story plates: a picture per page of a story, numbered and named on the grip tab.

Each story is a list of pictures in reading order. The tab carries the story's name, cut
0.6 mm into the face that looks at the phone (so the name reads the right way round when the
plate is in the right way round), and the page number as holes: the top row counts 1-4, the
bottom row 5-8. Holes and letters sit above the box, so they never show on the wall.

Same rules as pictures.py: holes >= 3 mm, plastic between holes >= 1.6 mm, no loose islands.
The texts to read are in texts/<story>.md.
"""

import math

from shapely import affinity
from shapely.geometry import Point, Polygon, box
from shapely.ops import unary_union

from pictures import ellipse, line, smooth, spline, star, taper, wave


# --- Shared pieces ---------------------------------------------------------------------

def frond(points, r):
    """A leaf along a curve: thin at both ends, r at the middle."""
    c = spline(points)
    n = len(c) - 1
    dots = [Point(q).buffer(max(0.7, r * math.sin(math.pi * (0.12 + 0.8 * i / n))), 12) for i, q in enumerate(c)]
    return unary_union([unary_union([a, b]).convex_hull for a, b in zip(dots, dots[1:])])


def palm(x, y, h, lean=0.0, s=1.0):
    """Palm tree standing at (x, y), h tall, its top moved sideways by lean."""
    top = (x + lean, y + h)
    trunk = taper([(x, y), (x + lean * 0.2, y + h * 0.5), top], 2.2 * s, 1.5 * s)
    leaves = []
    for ang, length, droop in ((172, 17, 10), (138, 14, 5), (92, 8, 0), (42, 14, 5), (8, 17, 10)):
        a = math.radians(ang)
        mid = (top[0] + length * 0.5 * s * math.cos(a), top[1] + length * 0.5 * s * math.sin(a) + 3 * s)
        end = (top[0] + length * s * math.cos(a), top[1] + length * s * math.sin(a) - droop * s)
        leaves.append(frond([top, mid, end], 2.4 * s))
    return unary_union([trunk, *leaves])


def person(x, y, s=1.0, arms=((-4.5, 6.5), (4.5, 6.5)), turban=True):
    """Sinbad, standing at (x, y), about 19 * s tall. arms: hand positions from the feet."""
    parts = [
        line([(-1.1, 6.5), (-2.4, 0.6)], 2.8), line([(1.1, 6.5), (2.4, 0.6)], 2.8),       # legs
        Polygon([(-3.2, 5.5), (3.2, 5.5), (2.4, 13.2), (-2.4, 13.2)]),                   # tunic
        Point(0, 15.4).buffer(2.4, 24),                                                  # head
    ]
    if turban:
        parts.append(ellipse(0, 17.3, 3.0, 1.9))
    parts += [line([(sx * 1.9, 12.4), hand], 2.5) for sx, hand in zip((-1, 1), arms)]
    shape = smooth(unary_union(parts), 0.5)
    return affinity.translate(affinity.scale(shape, s, s, origin=(0, 0)), x, y)


def ship(x, y, s=1.0):
    """Two-masted ship with slanted sails; (x, y) is the keel's middle."""
    hull = Polygon(spline([(-33, 15), (-25, 10), (0, 9.5), (20, 10), (27, 14.5), (28.5, 12.5),
                           (25, 4), (12, 0), (-8, 0.5), (-22, 4)], closed=True))
    main = Polygon(spline([(-21, 22), (-4, 35), (14, 52)]) + [(11, 15), (-6, 15)])
    mizzen = Polygon(spline([(13, 22), (21, 30), (30, 39.5)]) + [(28.5, 18.5), (17, 18.5)])
    masts = [line([(2, 10), (2, 16)], 2.4), line([(22, 10.5), (22, 19.5)], 2.4)]
    flag = Polygon([(13.5, 51), (21, 48), (14.6, 46)])
    parts = [smooth(hull, 0.8), smooth(main, 0.8), smooth(mizzen, 0.8), *masts, flag]
    shape = unary_union(parts)
    return affinity.translate(affinity.scale(shape, s, s, origin=(0, 0)), x, y)


def gull(x, y, s=1.0):
    w = line(spline([(-5, 0), (-2.5, 2), (0, 0), (2.5, 2), (5, 0)]), 2.2)
    return affinity.translate(affinity.scale(w, s, s, origin=(0, 0)), x, y)


def cloud(x, y, s=1.0):
    c = unary_union([Point(-6, 0).buffer(4.5, 32), Point(0, 3).buffer(6, 32), Point(7, 0.5).buffer(4.5, 32),
                     box(-6, -4.5, 7, 0)])
    return affinity.translate(affinity.scale(c, s, s, origin=(0, 0)), x, y)


def gem(x, y, s=1.0, angle=0):
    g = Polygon([(-2.8, 0), (2.8, 0), (4.4, -1.8), (0, -6.4), (-4.4, -1.8)])
    g = affinity.translate(g, 0, 3.2)
    return affinity.translate(affinity.rotate(affinity.scale(g, s, s, origin=(0, 0)), angle, origin=(0, 0)), x, y)


def flames(x, y, s=1.0):
    f = Polygon(spline([(-4.5, 0), (-4.8, 4), (-2.6, 8.5), (-1.6, 4.5), (0, 11), (1.8, 5), (3, 8),
                        (4.8, 3.5), (4.5, 0)]))
    return affinity.translate(affinity.scale(f, s, s, origin=(0, 0)), x, y)


# --- Sinbad ------------------------------------------------------------------------------

def sinbad_1_ship():
    """The ship sails out: ship, sun, gulls, waves."""
    return unary_union([ship(0, -21), Point(-26, 25).buffer(7, 48), gull(-8, 29), gull(4, 35, 0.8),
                        wave(-26.5, -36, 36), wave(-34, -28, 30)])


def sinbad_2_island():
    """The little island with one palm; the sailors light a fire and cook."""
    island = ellipse(-4, -21, 25, 10).intersection(box(-40, -21, 40, 0))
    tree = palm(-14, -13, 32, lean=5)
    fire = flames(6, -12.4)
    pot = unary_union([Point(6, 6.5).buffer(5, 32).intersection(box(-5, 0, 20, 6.5)), box(0, 5.6, 12, 7.8)])
    sailor = person(19, -12.5, 0.85, arms=((-5.5, 8), (4, 6.5)), turban=False)
    return unary_union([smooth(unary_union([island, tree, fire, sailor]), 0.6), pot, gull(28, 22),
                        wave(-28, -36, 36), wave(-35, -28, 30)])


def sinbad_3_whale():
    """The island was a whale: its tail rises, the ship sails off, Sinbad holds on to a tub."""
    fluke = Polygon(spline([(10, -13.5), (13, -4), (14, 8), (8, 14), (-1, 19), (2, 22), (11, 20), (17, 15),
                            (23, 20), (32, 22), (35, 19), (26, 14), (21, 8), (20, -4), (24, -13.5)], closed=True))
    splash = [taper([(8, -13), (3, -8), (-1, -8)], 1.8, 1.5), taper([(26, -13), (31, -8), (35, -8)], 1.8, 1.5),
              Point(1, -1).buffer(1.8, 16), Point(34, 0).buffer(1.7, 16)]
    tub = Polygon([(-35, -21.5), (-15, -21.5), (-17.5, -29.5), (-32.5, -29.5)])
    man = person(-25, -26, 0.9, arms=((-7, 16), (6, 17)))
    boat = ship(-21, 14.5, 0.45)
    return unary_union([smooth(fluke, 0.8), *splash, smooth(unary_union([tub, man]), 0.5),
                        boat, wave(-19.5, -4, 37), wave(-35.5, -36, 36)])


def sinbad_4_egg():
    """A big white egg on the beach, and little Sinbad looking up at it."""
    sand = Polygon(spline([(-38, -31), (-15, -29), (10, -30), (38, -32)]) + [(38, -37), (-38, -37)])
    egg = ellipse(10, -8, 16, 22.5)
    man = person(-22, -30.5, 0.9, arms=((-4.5, 6.5), (8, 22)))
    return unary_union([smooth(unary_union([sand, egg, man]), 0.7), Point(-26, 23).buffer(6.5, 48),
                        gull(-10, 31), gull(28, 26, 0.8)])


def bird(notch=True):
    """Big bird seen from below, wings spread, head turned right; its feet are at (+-4, -4)."""
    body = ellipse(0, 12, 5.5, 11)
    head = unary_union([Point(1, 25).buffer(4.3, 32), Polygon([(4, 27), (9.5, 25.5), (8, 21.5), (4.5, 23)])])
    wing = Polygon(spline([(3, 18), (12, 22.5), (22, 25), (28, 25)]) + [(29.5, 21), (28.5, 16.5)]
                   + spline([(27, 15.5), (21, 11), (13, 7.5), (6, 5.5), (3, 6)]))
    fingers = [taper([a, b], 2.2, 1.4) for a, b in (((26, 23.5), (38, 28)), ((27.5, 21.5), (39, 22)),
                                                     ((27.5, 19), (37.5, 15.5)), ((26, 16.5), (33.5, 9.5)))]
    wing = unary_union([wing, *fingers])
    wings = [wing, affinity.scale(wing, -1, 1, origin=(0, 0))]
    tail = Polygon([(-3, 2), (3, 2), (9, -9), (-9, -9)])
    if notch:
        tail = tail.difference(line([(0, -10), (0, -5)], 1.8))
    legs = [line([(2.5, 2), (4, -4)], 2.6), line([(-2.5, 2), (-4, -4)], 2.6)]
    return unary_union([smooth(unary_union([body, head, *wings, tail]), 0.7), *legs])


def sinbad_5_roc():
    """The huge bird Roc flies over the clouds, Sinbad hanging from its foot by his turban."""
    rope = line([(4, -4), (5, -10), (8, -17)], 2.0)
    man = person(4, -39, 0.95, arms=((5, 21.5), (-6, 13)))
    clouds = [cloud(-25, -30, 1.1), cloud(29, -33, 0.9)]
    return affinity.scale(unary_union([bird(), rope, man, *clouds]), 0.94, 0.94, origin=(0, 0))


def sinbad_6_valley():
    """The valley of diamonds: dark mountains on a bright sky, gems glittering in the rock."""
    sky = box(-37, -37, 37, 37).buffer(-4).buffer(4)
    left = Polygon(spline([(-41, 12), (-30, 24), (-23, 30), (-18, 20), (-14, 2), (-12, -12), (-10, -24)])
                   + [(-10, -41), (-41, -41)])
    right = Polygon(spline([(10, -24), (13, -8), (19, 8), (25, 22), (30, 17), (36, 26), (41, 22)])
                    + [(41, -41), (10, -41)])
    floor = box(-41, -41, 41, -25)
    rock = Polygon(spline([(-11, -24), (-9, -18), (-5, -16.5), (-3, -20), (-2, -25)]) + [(-2, -26), (-11, -26)])
    man = person(4, -25.5, 1.0, arms=((-4.8, 6.4), (10, 17)))
    dark = smooth(unary_union([left, right, floor, rock, man]), 0.6)
    gems = [gem(-26, -32), gem(-13, -32, 0.9, 10), gem(1, -32.5, 1.1), gem(16, -31.5, 0.9, -12), gem(28, -32),
            gem(-29, -12, 0.9, 15), gem(-20, 1, 0.8), gem(27, -14, 0.9, -10), gem(21, 4, 0.8, 10),
            star(-30, 10, 3.6), star(32, 2, 3.6), star(-21, -23, 3.6), star(23, -24, 3.4)]
    return unary_union([sky.difference(dark), *gems])


def eagle_side():
    """Eagle seen from the side, flying right, wing raised; its foot is at (2, -10)."""
    body = ellipse(0, 0, 12, 5.5, 15)
    head = Point(11, 5.5).buffer(4.3, 32)
    beak = Polygon([(14, 8), (18, 7.2), (20.5, 4.6), (19.6, 1.6), (18, 3.6), (14.5, 3)])
    wing = Polygon(spline([(5, 3), (3, 12), (-1, 21), (-6, 27)]) + [(-9, 27.5), (-13, 25.5), (-15.5, 21.5)]
                   + spline([(-15.5, 21.5), (-12, 12), (-7, 3)]))
    fingers = [taper([a, b], 2.2, 1.4) for a, b in (((-4, 25), (-6, 35)), ((-8, 25), (-12.5, 34)),
                                                     ((-11.5, 23), (-18.5, 30)), ((-14, 19.5), (-22, 23.5)))]
    tail = Polygon([(-9, -3.5), (-23, -10), (-25, -3.5), (-10, 2.5)])
    leg = line([(1, -3), (2, -10)], 2.8)
    return unary_union([smooth(unary_union([body, head, beak, wing, *fingers, tail]), 0.7), leg])


def sinbad_7_eagle():
    """An eagle carries the meat up to its nest on the mountain, with Sinbad tied to it."""
    meat = ellipse(2, -14, 8, 4.8, -5)
    rope = line([(3, -18), (5, -24)], 2.4)
    man = person(4, -24 - 19 * 1.2, 1.2, arms=((1.5, 19.8), (-7, 11)))
    eagle = smooth(unary_union([eagle_side(), meat, rope, man]), 0.6)
    eagle = affinity.translate(affinity.rotate(affinity.scale(eagle, 0.82, 0.82, origin=(0, 0)), 18,
                                               origin=(0, 0)), -14, 13)
    mountain = Polygon([(-2, -38), (12, -18), (16, -16), (27, 3), (33, -5), (36, -3), (38, -8), (38, -38)])
    bowl = ellipse(27, 8, 10, 5).intersection(box(10, 0, 40, 8))
    chicks = [unary_union([Point(x, 10.6).buffer(2.7, 24), Polygon([(x + d * 1.2, 12.4), (x + d * 4.2, 15), (x + d * 2.6, 10.8)])])
              for x, d in ((23.5, -1), (30.5, 1))]
    return unary_union([eagle, smooth(unary_union([mountain, bowl, *chicks]), 0.6), cloud(-27, -31, 0.9),
                        gull(30, 26, 0.9)])


def sinbad_8_home():
    """Home again: the city with its domes and towers under the moon and the stars."""
    def dome(x, w, base, h):
        drum = box(x - w / 2, -34, x + w / 2, base)
        cap = Polygon(spline([(x - w / 2 - 1.2, base), (x - w / 2, base + h * 0.55), (x, base + h),
                              (x + w / 2, base + h * 0.55), (x + w / 2 + 1.2, base)]))
        spike = line([(x, base + h - 1), (x, base + h + 4)], 1.8)
        return unary_union([drum, cap, spike])

    def minaret(x, top):
        tower = box(x - 2.4, -34, x + 2.4, top)
        balcony = box(x - 3.8, top - 9, x + 3.8, top - 6.6)
        roof = Polygon([(x - 3.2, top), (x + 3.2, top), (x, top + 7)])
        return unary_union([tower, balcony, roof])

    city = unary_union([dome(-4, 24, -14, 16), dome(-26, 12, -22, 9), dome(19, 14, -20, 10),
                        minaret(-35, 4), minaret(33, 2), box(-38, -34, 38, -27)])
    doors = [unary_union([box(x - 2.6, -36, x + 2.6, -29), Point(x, -29).buffer(2.6, 24)]) for x in (-26, -4, 19)]
    city = smooth(city.difference(unary_union(doors)), 0.5)
    moon = Point(-22, 24).buffer(9, 64).difference(Point(-17.5, 27.5).buffer(8, 64))
    stars = [star(10, 29, 5, 8), star(26, 33, 3.8, -10), star(32, 18, 4, 15), star(-36, 19, 3.4, 0), star(-6, 34, 3.6, 20)]
    return unary_union([city, smooth(moon, 0.6), *stars])


STORIES = {  # story -> (name on the tab, pictures in reading order)
    "sinbad": ("СИНДБАД", [sinbad_1_ship, sinbad_2_island, sinbad_3_whale, sinbad_4_egg,
                           sinbad_5_roc, sinbad_6_valley, sinbad_7_eagle, sinbad_8_home]),
}
