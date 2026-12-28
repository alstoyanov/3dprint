"""Two books of pictures to draw with the mini spirograph and its irregular add-on.

Run:  python models/spirograph-mini/book.py [1|2] [en|bg] [title ...]     (after model.py and irregular.py)
Writes both books in both languages, or those named. The files into out/book/; the second book's are
called shapes-book-2 and so on, the Bulgarian ones end in -bg:
    shapes-book.pdf      single A5 pages in reading order, for printing on both sides and wire binding
    shapes-book-a4.pdf   the same as A4 landscape sheets with two facing pages, to fold
    shapes-cover.pdf     front and back cover with 3 mm to cut off all round, for a print shop
    pages/               pictures of all double pages
With (English) titles: only those double pages, to look at. The pictures are in book_pictures.py,
the stories beside them in book_stories.py, the Bulgarian texts in book_bulgarian.py, and book2_... for
the second book; everything else is the same in both languages.

Every picture has two facing pages: left the finished picture, right the ring with a little
story, the wheels and the steps. Picture and wheels are at real size, drawn from the exported parts.
Units on the page are millimetres from its lower left corner.
"""

import math
import sys
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import shapely
import trimesh
from matplotlib import font_manager
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.font_manager import FontProperties
from matplotlib.textpath import TextPath
from shapely import affinity
from shapely.geometry import LineString, Point

import book2_pictures
import book2_stories
import book_pictures
import book_stories
import irregular as I
import irregular_preview as V
import model as M
import preview as P
from book_bulgarian import translate as bulgarian

OUT = Path(__file__).resolve().parent / "out"
W, H, MARGIN = 148.0, 210.0, 10.0       # one A5 page
WIRE = 4.0                              # everything moves this much away from the binding
BLEED = 3.0
PEN = 0.6                               # line width of a pen
INK, GREY, PALE, DARK = "#22313f", "#6b7885", "#eef1f4", "#1f2d3a"
WHEEL, WHEEL_EDGE = "#fbe3c4", "#c98a3a"
COLOURS = {"red": "#d62839", "blue": "#1d6fb8", "green": "#2a9d4a", "orange": "#f08c00",
           "purple": "#7b3fa0", "turquoise": "#0f9d9d", "pink": "#e0559a", "brown": "#8a5a2b"}
SET_COLOURS = {(1,): "#1f8a4c", (2,): "#5b6ea8", (1, 2): "#8a94a0"}
SET_NAMES = {(1,): "SET 1", (2,): "SET 2", (1, 2): "SETS 1 + 2"}
FONTS = {f.name for f in font_manager.fontManager.ttflist}
TITLE = next(f for f in ("Arial Rounded MT Bold", "Segoe UI", "DejaVu Sans") if f in FONTS)
BODY = next(f for f in ("Segoe UI", "DejaVu Sans") if f in FONTS)
TITLE_BG = next(f for f in ("Segoe UI Black", "Segoe UI", "DejaVu Sans") if f in FONTS)  # has Cyrillic
plt.rcParams.update({"font.family": BODY, "pdf.fonttype": 42, "figure.max_open_warning": 0})



@dataclass(frozen=True)
class Book:
    name: str
    subtitle: str
    end: str                # of the file names
    dark: str               # colour of the cover
    pictures: dict
    stories: dict
    front: tuple            # lines on the cover: (wheel, hole, colour, start), in the big round ring
    back: tuple             # small pictures on the back: (ring, wheel, hole)


BOOKS = {
    1: Book("The Shapes Book", "60 pictures to draw with rings and wheels", "", DARK, book_pictures.PICTURES, book_stories.STORIES,
            ((("round", 52), 2, "#5db7e8", 0), (("round", 30), 1, "#ffffff", 0), (("round", 30), 4, "#f79a1e", 0)),
            (("round-72", ("oval", 40), 1), ("oval-100", ("round", 45), 1), ("square", ("oval", 40), 4),
             ("triangle", ("oval", 30), 3), ("peanut", ("round", 45), 7), ("round-96", ("egg", 40), 4))),
    2: Book("The Shapes Book 2", "60 more pictures to draw with rings and wheels", "-2", "#43254f",
            book2_pictures.PICTURES, book2_stories.STORIES,
            ((("round", 36), 1, "#5db7e8", 0), (("round", 36), 1, "#ffffff", 4), (("round", 36), 1, "#f79a1e", 8)),
            (("round-72", ("egg", 40), 2), ("oval-100", ("triangle", 30), 1), ("square", ("round", 36), 1),
             ("triangle", ("round", 40), 1), ("peanut", ("oval", 30), 2), ("round-96", ("triangle", 40), 1))),
}
RING_NAMES = {"round-96": "Big round ring", "round-72": "Small round ring", "oval-100": "Oval ring",
              "square": "Rounded square ring", "triangle": "Rounded triangle ring", "peanut": "Peanut ring"}
SHAPES = {"o": "oval", "t": "triangle", "s": "square", "e": "egg"}
FIRST_PAGE = 8                          # of the pictures; even, so it is a left page


@dataclass
class Picture:
    title: str
    ring: str
    steps: list              # ((shape, teeth), hole number, colour, teeth from the arrow to the start)
    note: str = ""
    page: int = 0

    @property
    def sets(self):
        """Which sets it takes: worked out from the ring and the wheels."""
        return tuple(sorted({1 if self.ring in M.RINGS else 2} | {1 if w[0] == "round" else 2 for w, *_ in self.steps}))

    @property
    def laps(self):
        return sum(laps(self.ring, w) for w, *_ in self.steps)

    @property
    def stars(self):
        return 1 + (self.laps > 12) + (self.laps > 16)


def read_pictures(number=1):
    found = []
    for ring, text in BOOKS[number].pictures.items():
        group = []
        for row in text.strip().splitlines():
            title, recipe, *note = (q.strip() for q in row.split("|"))
            steps = []
            for part in recipe.split(";"):
                wheel, used = part.split(":")
                wheel = wheel.strip()
                wheel = (SHAPES[wheel[0]], int(wheel[1:])) if wheel[0] in SHAPES else ("round", int(wheel))
                assert wheel in (V.NEW_WHEELS if wheel[0] != "round" else [("round", n) for n in M.PENCIL_WHEELS]), title
                assert ring in M.RINGS or wheel[1] <= I.MAX_WHEEL[ring], f"{title}: wheel too big for the ring"
                for q in used.split(","):
                    hole, colour = q.split()
                    hole, _, start = hole.partition("+")
                    assert 1 <= int(hole) <= len(holes(wheel)) and colour in COLOURS, f"{title}: {q}"
                    # The other wheels have only been checked in the other rings starting at the arrow.
                    assert not start or wheel[0] == "round" or ring.startswith("round"), f"{title}: {q}"
                    steps.append((wheel, int(hole), colour, int(start or 0)))
            assert len(steps) <= 4 and len({c for _, _, c, _ in steps}) == len(steps), title
            assert steps[0][3] == 0 and max(s[3] for s in steps) <= 24, title
            group.append(Picture(title, ring, steps, *note))
        assert len(group) == 10, ring
        if ring in M.RINGS:
            assert sum(p.sets == (1,) for p in group) == 5, ring
        found += sorted(group, key=lambda p: (p.sets != (1,), p.laps))    # easy ones first
    assert len({p.title for p in found}) == 60 and {p.title for p in found} == set(BOOKS[number].stories)
    for i, p in enumerate(found):
        p.page = FIRST_PAGE + 2 * i
    return found


# --- Language --------------------------------------------------------------------------
LANGUAGES = {"en": "", "bg": "-bg"}     # name: end of the file names
language = "en"
book = BOOKS[1]


def use(name, number=1):
    global language, book
    language, book = name, BOOKS[number]


def tr(text):
    return bulgarian(text) if language == "bg" else text


# --- What is drawn ------------------------------------------------------------------
def key(ring):
    return ("old" if ring in M.RINGS else "new", ring)


def ring_teeth(ring):
    return M.RINGS[ring] if ring in M.RINGS else I.RING_TEETH[ring]


def in_plate(ring, x, y):
    """From the ring's own axes to the plate as it lies in the board: START at the upper right."""
    a = math.radians(M.RING_ANGLE)
    dx, dy = (0.0, 0.0) if ring in M.RINGS else I.ring_shift(ring)
    return x * math.cos(a) - y * math.sin(a) + dx, x * math.sin(a) + y * math.cos(a) + dy


@lru_cache
def holes(wheel):
    return M.pencil_holes(wheel[1]) if wheel[0] == "round" else I.wheel_holes(*wheel)


@lru_cache
def line(ring, wheel, hole, start=0):
    """The pattern as it lies on the sheet."""
    return in_plate(ring, *V.pattern(key(ring), wheel, holes(wheel)[hole - 1], start).T)


@lru_cache
def wheel_face(wheel, kind="pencil"):
    """Body with holes, and the engraving, from the exported part."""
    shape, n = wheel
    path = OUT / (f"wheel-{kind}-{n}.stl" if shape == "round" else f"{I.SUBDIR}/wheel-{shape}-{n}.stl")
    mesh = trimesh.load(path)
    body, top = P.section(mesh, 1.3), P.section(mesh, 2.5)
    for d, x, y in holes(wheel) if kind == "pencil" else M.chunky_holes(n):
        # The book must show the holes where the part has them.
        assert body.distance(Point(x, y)) > d / 2 - 0.1, f"{wheel}: no hole at {x:.1f}, {y:.1f}"
        top = top.union(Point(x, y).buffer(d / 2 + M.countersink(d) + 0.6))
    return body.simplify(0.02), body.difference(top).buffer(-0.02).simplify(0.01)


@lru_cache
def ring_face(ring):
    path = f"ring-{ring}.stl" if ring in M.RINGS else f"{I.SUBDIR}/ring-{ring}-{ring_teeth(ring)}.stl"
    mesh = trimesh.load(OUT / path)
    body, top = P.section(mesh, 1.3), P.section(mesh, 3.5)
    return body.simplify(0.02), body.buffer(-0.6).difference(top)


def laps(ring, wheel):
    return P.laps(ring_teeth(ring), wheel[1])


# --- The page -------------------------------------------------------------------------
def write(ax, x, y, s, size, colour=INK, font=BODY, translated=False, **kw):
    s = s if translated else tr(s)
    if language == "bg" and font == TITLE and not s.isdigit():
        font, size = TITLE_BG, 0.92 * size      # a wider font
    return ax.text(x, y, s, fontsize=size, color=colour, family=font, **{"va": "center", **kw})


def paragraph(ax, x, y, s, size, width):
    """Text broken into lines of at most `width` mm; y is its top. Returns the number of lines."""
    lines = [""]
    for word in s.split():
        longer = f"{lines[-1]} {word}".strip()
        if TextPath((0, 0), longer, size=size, prop=FontProperties(family=BODY)).get_extents().width * 25.4 / 72 > width:
            lines.append(word)
        else:
            lines[-1] = longer
    write(ax, x, y, "\n".join(lines), size, translated=True, va="top", linespacing=1.32)
    return len(lines)


def lw(mm):
    return mm * 72 / 25.4


def draw(ax, x, y, scale, ring, steps, width=PEN):
    for wheel, hole, colour, start in steps:
        px, py = line(ring, wheel, hole, start)
        ax.plot(x + scale * px, y + scale * py, color=COLOURS[colour], lw=lw(width), solid_joinstyle="round")


def badge(ax, x, y, s, colour, r=4.0):
    ax.add_patch(plt.Circle((x, y), r, fc=COLOURS.get(colour, colour), ec="none", zorder=5))
    write(ax, x, y - 0.1, str(s), 12 * r / 4, "white", TITLE, ha="center", zorder=6)


def pie(ax, x, y, r, colours, z=5):
    """A disc with one slice per colour: these pens all use this hole."""
    a = 360 / len(colours)
    for i, c in enumerate(colours):
        ax.add_patch(matplotlib.patches.Wedge((x, y), r, 90 - (i + 1) * a, 90 - i * a, fc=COLOURS[c], ec="none", zorder=z))


def start_tag(ax, x, y, start, size=8.0):
    """+8: start 8 teeth after the arrow."""
    w, h = 0.8 * size, 0.46 * size
    ax.add_patch(matplotlib.patches.FancyBboxPatch((x - w / 2 + 1, y - h / 2 + 1), w - 2, h - 2, boxstyle="round,pad=1",
                                                   fc=INK, ec="white", lw=0.6, zorder=7))
    write(ax, x, y - 0.1, f"+{start}", size, "white", weight="bold", ha="center", zorder=8)


def star(ax, x, y, r, on):
    a = np.pi / 2 + np.arange(10) * np.pi / 5
    q = np.where(np.arange(10) % 2, 0.42 * r, r)
    ax.fill(x + q * np.cos(a), y + q * np.sin(a), fc="#f5b301" if on else "#d9dee3", ec="none")


def badge_width(sets, size=9.0):
    return size * ((0.2604 if language == "en" else 0.285) * len(tr(SET_NAMES[sets])) + 0.75)


def set_badge(ax, x, y, sets, size=9.0):
    """What you need to own. Set 1 alone stands out: solid green."""
    text = SET_NAMES[sets]
    h = size * 0.62
    w = badge_width(sets, size)
    solid = sets == (1,)
    ax.add_patch(matplotlib.patches.FancyBboxPatch((x + 1, y - h / 2 + 1), w - 2, h - 2, boxstyle="round,pad=1",
                 fc=SET_COLOURS[sets] if solid else "white", ec=SET_COLOURS[sets], lw=1.0))
    write(ax, x + w / 2, y - 0.1, text, size, "white" if solid else SET_COLOURS[sets], TITLE, ha="center")
    return w


def heading(ax, x, y, s):
    write(ax, x, y, s, 11.5, INK, TITLE)


def left_page(ax, pic):
    write(ax, MARGIN, 196, pic.title, 25, INK, TITLE)
    for i in range(3):
        star(ax, W - MARGIN - 20 + 8 * i, 196.5, 3.8, i < pic.stars)
    set_badge(ax, MARGIN, 184, pic.sets)
    draw(ax, W / 2, 108, 1.0, pic.ring, pic.steps)
    if pic.note:
        write(ax, W / 2, 27, pic.note, 10, INK, ha="center")
    write(ax, W / 2, 17, "This picture is as big as yours will be.", 8.5, GREY, ha="center")


def ring_picture(ax, ring, step, x0, y0, size, later=()):
    """The ring as it lies in the board, with the wheel at START and the two arrows circled.
    later: the steps that start somewhere else; their places are marked on the ring."""
    k = size / M.PLATE
    centre = (x0 + size / 2, y0 + size / 2)

    def put(shape):
        return affinity.translate(affinity.scale(shape, k, k, origin=(0, 0)), *centre)

    body, engraved = ring_face(ring)
    P.fill(ax, put(body), fc="#d5dce3", ec="#8997a5", lw=0.4)
    P.fill(ax, put(engraved), fc=INK, ec="none")
    wheel, hole, colour, _ = step
    track = V.track_of(key(ring))
    c, f = V.roll(track, V.curve(wheel), np.array(0.0))
    turn, c = float(f) + math.radians(M.RING_ANGLE), in_plate(ring, *c)
    for shape, fc, ec in zip(wheel_face(wheel), (WHEEL, INK), (WHEEL_EDGE, "none")):
        P.fill(ax, put(I.place(shape, turn, *c)), fc=fc, ec=ec, lw=0.4)
    spot = put(I.place(Point(holes(wheel)[hole - 1][1:]), turn, *c))
    ax.add_patch(plt.Circle((spot.x, spot.y), 1.3, fc=COLOURS[colour], ec="white", lw=0.6, zorder=5))
    # Point at the two arrows.
    tip = put(Point(in_plate(ring, track.at(0.0)[0][0] + 1.5, 0.0)))
    ax.add_patch(plt.Circle((tip.x, tip.y), 4.0, fc="none", ec=COLOURS["red"], lw=1.6, zorder=6))
    last = None
    for start, colour in sorted({s[3]: s[2] for s in later if s[3]}.items()):
        p, d = track.at(start * M.PITCH)
        p, d = put(Point(in_plate(ring, *p))), float(d) + math.radians(M.RING_ANGLE)
        out, side = np.array([math.sin(d), -math.cos(d)]), np.array([math.cos(d), math.sin(d)])
        p = np.array([p.x, p.y])
        ax.fill(*np.transpose([p + 0.5 * out, p + 3.2 * out + 1.4 * side, p + 3.2 * out - 1.4 * side]),
                fc=COLOURS[colour], ec="white", lw=0.5, zorder=6)
        # Two marks close together: the second number moves aside, not up to the edge of the page.
        tag = p + 5.0 * out
        if last is not None:
            tag = tag + max(0.0, 5.7 - np.linalg.norm(tag - last)) * side
        start_tag(ax, *tag, start, 6.5)
        last = tag
    return tip


def ring_panel(ax, pic, y0, size):
    ring_picture(ax, pic.ring, pic.steps[0], MARGIN, y0, size, pic.steps)
    x = MARGIN + size + 7
    heading(ax, x, y0 + size - 3, RING_NAMES[pic.ring] + f"  {ring_teeth(pic.ring)}")
    story = book.stories[pic.title][list(LANGUAGES).index(language)]
    lines = paragraph(ax, x, y0 + size - 9.5, story, 11, W - MARGIN - x - 1.5)
    assert lines <= 7, f"{pic.title}: story has {lines} lines"


@lru_cache
def place_labels(wheels, used, x0, x1, y0, y1):
    """Where the hole labels go. wheels: ((wheel, x, y), ...); used: ((index, hole), ...).

    Tries many places round each wheel for the clearest: away from everything else, with a
    line that doesn't run over other holes, numbers or lines."""
    hulls = [affinity.translate(wheel_face(w)[0].convex_hull, x, y) for w, x, y in wheels]
    marks = [affinity.translate(wheel_face(w)[1], x, y) for w, x, y in wheels]
    every = [(i, h, Point(x + hx, y + hy)) for i, (w, x, y) in enumerate(wheels)
             for h, (_, hx, hy) in enumerate(holes(w), 1)]
    options = []
    for i, h in used:
        _, x, y = wheels[i]
        start = next(p for j, g, p in every if (j, g) == (i, h))
        others = shapely.union_all([p.buffer(M.PENCIL_D / 2 + 0.9) for j, g, p in every if (j, g) != (i, h)])
        found = []
        for a in np.arange(0, 360, 7.5):
            d = np.array([math.cos(math.radians(a)), math.sin(math.radians(a))])
            edge = LineString([(x, y), (x + 99 * d[0], y + 99 * d[1])]).intersection(hulls[i]).length
            for more in (6.5, 10.0):
                spot = Point(x + (edge + more) * d[0], y + (edge + more) * d[1])
                if not (x0 + 4.5 <= spot.x <= x1 - 4.5 and y0 + 4.5 <= spot.y <= y1 - 4.5):
                    continue
                if min(q.distance(spot) for q in hulls) < 4.6:
                    continue
                way = LineString([start, spot])
                if any(way.intersects(q) for j, q in enumerate(hulls) if j != i):
                    continue
                cost = 0.12 * way.length + 12 * way.buffer(0.3).intersection(others).area \
                    + 1.5 * way.buffer(0.6).intersection(marks[i]).area
                found.append((cost, spot, way))
        assert found, f"no place for the label of hole {h}"
        options.append(sorted(found, key=lambda q: q[0])[:40])

    def clash(a, b):
        near = a[1].distance(b[1])
        return (1000 if near < 9 else 0) + (200 if a[2].distance(b[2]) < 0.8 else 0) \
            + (100 if min(a[2].distance(b[1]), b[2].distance(a[1])) < 5 else 0)

    best, rng = None, np.random.default_rng(1)
    for start in range(12):
        pick = [o[0] if start == 0 else o[rng.integers(len(o))] for o in options]
        for _ in range(6):
            for i, o in enumerate(options):
                pick[i] = min(o, key=lambda q: q[0] + sum(clash(q, r) for j, r in enumerate(pick) if j != i))
        cost = sum(q[0] for q in pick) + sum(clash(pick[i], pick[j]) for i in range(len(pick)) for j in range(i))
        if best is None or cost < best[0]:
            best = cost, [(q[1].x, q[1].y) for q in pick]
    return best


def wheels_panel(ax, pic, y0, y1):
    """Real-size wheels side by side, the holes to use coloured and labelled."""
    wheels = list(dict.fromkeys(w for w, *_ in pic.steps))
    sizes = [np.array(wheel_face(w)[0].bounds) for w in wheels]
    gap = (W - 2 * MARGIN + 2 - sum(b[2] - b[0] for b in sizes)) / (len(wheels) + 1)
    assert gap >= 1, f"{pic.title}: wheels don't fit side by side"
    x, placed = MARGIN - 1 + gap, []
    for w, b in zip(wheels, sizes):
        placed.append((w, x - b[0], (y0 + y1) / 2 - (b[1] + b[3]) / 2))
        x += b[2] - b[0] + gap
        body, engraved = wheel_face(w)
        P.fill(ax, affinity.translate(body, *placed[-1][1:]), fc=WHEEL, ec=WHEEL_EDGE, lw=0.6)
        P.fill(ax, affinity.translate(engraved, *placed[-1][1:]), fc="#8a5a1c", ec="none")
    pens = {}                       # several pens may use the same hole
    for w, h, c, _ in pic.steps:
        pens.setdefault((wheels.index(w), h), []).append(c)
    used = tuple(pens)
    cost, spots = place_labels(tuple(placed), used, 1.0, W - 4.0, y0 - 1, y1 + 1)
    assert cost < 100, f"{pic.title}: hole labels are in each other's way ({cost:.0f})"
    for ((i, h), colours), (bx, by) in zip(pens.items(), spots):
        c = colours[0]
        w, x, y = placed[i]
        _, hx, hy = holes(w)[h - 1]
        px, py = x + hx, y + hy
        shade = COLOURS[c] if len(colours) == 1 else INK
        for colour, width, z in (("white", 2.6, 3), (shade, 1.3, 4)):
            ax.plot([px, bx], [py, by], color=colour, lw=width, zorder=z)
        ax.add_patch(plt.Circle((px, py), 2.5, fc="white", ec=shade, lw=1.4, zorder=5))
        ax.add_patch(plt.Circle((px, py), M.PENCIL_D / 2, fc=COLOURS[c], ec="none", zorder=5))
        if len(colours) == 1:
            badge(ax, bx, by, h, c)
        else:
            pie(ax, px, py, M.PENCIL_D / 2, colours, 6)
            pie(ax, bx, by, 4.6, colours)
            badge(ax, bx, by, h, INK, 2.9)


def steps_panel(ax, pic, y0, y1):
    """One card per step: the picture so far, then pen, wheel and hole."""
    n, gap = len(pic.steps), 3.0
    reach = 2 * max(np.abs(line(pic.ring, *s[:2], s[3])).max() for s in pic.steps) + 1
    reach = max(reach, 100)              # small pictures stay small
    w = min((W - 2 * MARGIN - (n - 1) * gap) / n, 40.0)
    x = W / 2 - (n * w + (n - 1) * gap) / 2
    for i, (wheel, hole, colour, start) in enumerate(pic.steps):
        ax.add_patch(matplotlib.patches.FancyBboxPatch((x + 1.5, y0 + 1.5), w - 3, y1 - y0 - 3,
                                                       boxstyle="round,pad=1.5", fc=PALE, ec="none"))
        texts = [colour, f"{wheel[0]} {wheel[1]}", f"hole {hole}, {laps(pic.ring, wheel)} lap{'s' * (laps(pic.ring, wheel) > 1)}"]
        split = "\n" in tr(texts[2])            # too long for one line in Bulgarian
        size = min(w - 6, 28.5 if split else 30.0)
        mid = (x + w / 2, y1 - 3 - size / 2)
        k = size / reach
        for past in pic.steps[:i]:
            px, py = line(pic.ring, *past[:2], past[3])
            ax.plot(mid[0] + k * px, mid[1] + k * py, color="#b9c2cb", lw=0.45)
        draw(ax, *mid, k, pic.ring, [pic.steps[i]], 0.27)
        write(ax, x + 3, y1 - 5, str(i + 1), 13, INK, TITLE)
        badge(ax, x + 6.5, y0 + (12.2 if start else 10), hole, colour, 3.6)
        if start:
            start_tag(ax, x + 6.5, y0 + 5.4, start)
        left, first, step = x + 11.6, y0 + (15.6 if split else 14.2), 3.6 if split else 4.2
        write(ax, left, first, colour, 7.6 if split else 8.5, COLOURS[colour], weight="bold")
        write(ax, left, first - step, texts[1], 8)
        if split:
            write(ax, left, first - 1.55 * step, texts[2], 8, va="top", linespacing=1.18)
        else:
            write(ax, left, first - 2 * step, texts[2], 8)
        x += w + gap


def right_page(ax, pic):
    ring_panel(ax, pic, 152, 48)
    names = [f"{w[0]} {w[1]}" for w in dict.fromkeys(w for w, *_ in pic.steps)]
    heading(ax, MARGIN, 144.5, f"Wheel{'s' * (len(names) > 1)}: " + " and ".join(names))
    write(ax, W - MARGIN, 144.5, "real size: lay yours on top to check", 8.5, GREY, ha="right")
    wheels_panel(ax, pic, 63, 140.5)
    steps_panel(ax, pic, 11, 60)


# --- The other pages --------------------------------------------------------------------
def cover_art(ax, dark=True):
    for wheel, hole, c, start in book.front:
        x, y = line("round-96", wheel, hole, start)
        ax.plot(W / 2 + x, 96 + y, color=c, lw=1.6)


def cover(ax):
    write(ax, W / 2, 190, book.name, 25, "white", TITLE, ha="center")
    write(ax, W / 2, 177, book.subtitle, 10.5, "#c9d3dc", ha="center")
    cover_art(ax)


def back_cover(ax):
    for i, (ring, wheel, hole) in enumerate(book.back):
        c = ("#5db7e8", "#ffffff", "#f79a1e")[i % 3]
        x, y = line(ring, wheel, hole)
        ax.plot(W / 2 + (-1, 1)[i % 2] * 28 + 0.36 * x, 160 - 56 * (i // 2) + 0.36 * y, color=c, lw=1.0)


def parts_page(which):
    """Everything in one set, much smaller than it is."""
    rings = list(M.RINGS) if which == 1 else list(I.RING_TEETH)
    if which == 1:
        wheels = [(("round", n), "pencil") for n in M.PENCIL_WHEELS] + [(("round", n), "chunky") for n in M.CHUNKY_WHEELS]
    else:
        wheels = [((s, n), "pencil") for s in I.WHEEL_SHAPES for n in I.WHEEL_TEETH]

    def page(ax):
        write(ax, MARGIN, 196, "What's in set " + str(which), 22, INK, TITLE)
        text = "a box, a drawing board, 3 rings and 10 wheels" if which == 1 else "a second box and board, 3 rings and 8 wheels"
        write(ax, MARGIN, 185.5, text, 10)
        heading(ax, MARGIN, 175, "Rings")
        k = 38 / M.PLATE
        for i, ring in enumerate(rings):
            x, y = MARGIN + 19 + 45 * i, 150
            for shape, fc, ec in zip(ring_face(ring), ("#d5dce3", INK), ("#8997a5", "none")):
                P.fill(ax, affinity.translate(affinity.scale(shape, k, k, origin=(0, 0)), x, y), fc=fc, ec=ec, lw=0.4)
            write(ax, x, y - 23.5, f"{RING_NAMES[ring]} {ring_teeth(ring)}", 7.5, ha="center")
        heading(ax, MARGIN, 117, "Wheels")
        k, columns = (0.28, 5) if which == 1 else (0.42, 4)
        for i, (wheel, kind) in enumerate(wheels):
            row, column = divmod(i, columns) if which == 1 else (i % 2, i // 2)
            w = (W - 2 * MARGIN) / columns
            x, y = MARGIN + w * (column + 0.5), 95 - 40 * row
            body, engraved = wheel_face(wheel, kind)
            b = body.bounds
            for shape, fc, ec in ((body, WHEEL, WHEEL_EDGE), (engraved, "#8a5a1c", "none")):
                shape = affinity.translate(shape, -(b[0] + b[2]) / 2, -(b[1] + b[3]) / 2)
                P.fill(ax, affinity.translate(affinity.scale(shape, k, k, origin=(0, 0)), x, y), fc=fc, ec=ec, lw=0.4)
            label = f"{wheel[0]} {wheel[1]}" + (", big holes" if kind == "chunky" else "")
            write(ax, x, y - 18, label, 7.5, ha="center")
        if which == 1:
            write(ax, MARGIN, 22, "The four wheels with big holes are for markers, crayons and thick pens. The pictures\n"
                                  "in this book use the wheels with small, numbered holes.", 8.5, GREY)
        else:
            write(ax, MARGIN, 22, "The second box clicks on top of the first one. All wheels fit all rings, except the\n"
                                  "big-holed wheel 60: it doesn't pass the middle of the peanut ring.", 8.5, GREY)
    return page


def steps_text(ax, items, y, step=20.0):
    for i, (title, text) in enumerate(items, 1):
        badge(ax, MARGIN + 4, y, i, INK)
        write(ax, MARGIN + 12, y + 1.8, title, 10.5, INK, TITLE)
        write(ax, MARGIN + 12, y - 2.2, text, 9, va="top", linespacing=1.3)
        y -= step


def how_page(ax):
    further = book is BOOKS[2]              # some lines start further along
    write(ax, MARGIN, 196, "How to draw", 22, INK, TITLE)
    steps_text(ax, [
        ("Ring", "Lay a ring on the board. Don't press yet."),
        ("Paper", "Slide an A5 sheet under the ring from the front. An A4 sheet cut in half is two."),
        ("Click", "Press the ring down next to the four clips until it clicks. It holds the paper."),
        ("Wheel", "Put the wheel inside, its arrow at the ring's arrow."),
        ("Pen", "Put the pen in the hole. Push gently outwards and roll the wheel round the ring."),
        ("Stop", "The line is finished when the wheel is back where it started, arrow and all." if further else
         "The line is finished when the two arrows meet again."),
        ("Next colour", "Leave the ring and the paper where they are. Take the next pen, hole or wheel\nand start at the arrows again"
         + (", or at the + number (see below)." if further else ".")),
    ], 182, 15.0)
    size = 38
    tip = ring_picture(ax, "round-96", (("round", 40), 1, "red", 0), MARGIN, 35, size,
                       ((None, None, "blue", 8),) if further else ())
    x = MARGIN + size + 9
    ax.plot([tip.x + 4.0, x - 1.5], [tip.y, 63], color=COLOURS["red"], lw=1.2)
    if further:
        write(ax, x, 63, "Red circle: the start, the two arrows together.", 9.5)
        write(ax, x, 55.5, "New: start further along", 10.5, INK, TITLE)
        write(ax, x, 52, "+8 means: count 8 teeth of the ring, from its\narrow up and to the left. Put the wheel's arrow\n"
                         "in the gap after the last one.", 9.5, va="top", linespacing=1.3)
    else:
        write(ax, x, 63, "This is the start: the two arrows together.", 10)
        write(ax, x, 52, "On every page a red circle shows you\nthis place.", 10)
    write(ax, MARGIN, 28, "Good to know", 10.5, INK, TITLE)
    write(ax, MARGIN, 24, "Two or three spare sheets under your drawing make the lines smoother.\n"
                            "If the wheel slips, put its teeth back where the line stopped and go on.\n"
                            "To change the paper, push the ring up from below through the notch in the board.", 9, va="top", linespacing=1.35)


def read_page(ax):
    write(ax, MARGIN, 196, "How to read the pages", 22, INK, TITLE)
    heading(ax, MARGIN, 182, "Which set do I need?")
    indent = max(34, badge_width((1, 2)) + 3)
    for i, (sets, text) in enumerate((((1,), "You only need the first box."),
                                      ((1, 2), "You need parts from both boxes."),
                                      ((2,), "You only need the second box."))):
        set_badge(ax, MARGIN, 172 - 10 * i, sets)
        write(ax, MARGIN + indent, 172 - 10 * i, text, 10)
    heading(ax, MARGIN, 138, "How long does it take?")
    for i, text in enumerate(("up to 12 laps", "13 to 16 laps", "more than 16 laps: a job for patient hands")):
        for j in range(3):
            star(ax, MARGIN + 4 + 8 * j, 128 - 10 * i, 3.6, j <= i)
        write(ax, MARGIN + 34, 128 - 10 * i, text, 10)
    heading(ax, MARGIN, 94, "Which hole?")
    badge(ax, MARGIN + 4, 83, 4, "blue")
    write(ax, MARGIN + 34, 83, "The number is the hole, the colour is the pen. Of course\nyou can use any colours you like!", 10)
    if book is BOOKS[2]:
        start_tag(ax, MARGIN + 4, 74.5, 8)
        write(ax, MARGIN + 34, 74.5, "Start 8 teeth further along (page 4).", 10)
    heading(ax, MARGIN, 66, "Why does it take so many laps?")
    write(ax, MARGIN, 60, "The number on a ring or a wheel tells you how many teeth it has. The line is finished\n"
                          "when the wheel and the ring are both back at their first tooth.\n\n"
                          "Ring 96 and wheel 36: the first number that is in both times tables is 288.\n"
                          "288 : 36 = 8, so the line has 8 points.\n"
                          "288 : 96 = 3, so it takes 3 laps.", 9, va="top", linespacing=1.4)


def index_page(pictures, rings):
    def page(ax):
        write(ax, MARGIN, 199, "All the pictures", 18, INK, TITLE)
        if any(p.sets == (1,) for p in pictures if p.ring in rings):
            w = set_badge(ax, 78, 199, (1,), 7)
            write(ax, 78 + w + 2, 199, "the first box is enough", 9)
        for r, ring in enumerate(rings):
            y = 187 - 61 * r
            heading(ax, MARGIN, y, f"{RING_NAMES[ring]} {ring_teeth(ring)}")
            for i, pic in enumerate(p for p in pictures if p.ring == ring):
                x, cy = MARGIN + 12.8 + 25.6 * (i % 5), y - 14 - 26.8 * (i // 5)
                only = pic.sets == (1,)
                if only:
                    ax.add_patch(matplotlib.patches.FancyBboxPatch((x - 11, cy - 15.2), 22, 24.4, boxstyle="round,pad=1",
                                                                   fc="#e4f3ea", ec=SET_COLOURS[(1,)], lw=0.8))
                draw(ax, x, cy, 19.5 / 134, ring, pic.steps, 0.16)
                write(ax, x, cy - 11.6, pic.title, 6.3, INK, ha="center")
                write(ax, x, cy - 14.6, f"page {pic.page}" + (" \u00b7 set 1" if only else ""), 5.8,
                      SET_COLOURS[(1,)] if only else GREY, ha="center")
    return page


def own_page(ax):
    write(ax, MARGIN, 196, "My own pictures", 22, INK, TITLE)
    columns = ((0, "Name"), (46, "Ring"), (74, "Wheel"), (98, "Hole"), (112, "Colour"))
    for x, name in columns:
        write(ax, MARGIN + x, 184, name, 10, INK, TITLE)
    for i in range(17):
        ax.plot([MARGIN, W - MARGIN], [174 - 9.5 * i] * 2, color="#b9c2cb", lw=0.6)


def all_pages(pictures):
    """[(draw function, background)] in reading order; the first is page 1."""
    rings = list(book.pictures)
    pages = [(cover, book.dark), (parts_page(1), "white"), (parts_page(2), "white"), (how_page, "white"), (read_page, "white"),
             (index_page(pictures, rings[:3]), "white"), (index_page(pictures, rings[3:]), "white")]
    assert len(pages) == FIRST_PAGE - 1
    for pic in pictures:
        pages += [(lambda ax, p=pic: left_page(ax, p), "white"), (lambda ax, p=pic: right_page(ax, p), "white")]
    return pages + [(own_page, "white"), (own_page, "white"), (back_cover, book.dark)]


def put_page(fig, number, page, x, y, width, height):
    """One page into a figure; x, y, width, height in mm of a figure that size."""
    function, background = page
    right = number % 2 == 1
    fw, fh = (q * 25.4 for q in fig.get_size_inches())
    if background != "white":
        fig.add_artist(plt.Rectangle((x / fw, y / fh), width / fw, height / fh, fc=background, ec="none", zorder=-1))
    shift = WIRE if right else -WIRE
    ax = fig.add_axes(((x + shift) / fw, y / fh, width / fw, height / fh))
    ax.set_xlim(0, W), ax.set_ylim(0, H), ax.axis("off")
    ax.patch.set_alpha(0)
    function(ax)
    if background == "white":
        write(ax, W - MARGIN if right else MARGIN, 5.5, str(number), 8, GREY, ha="right" if right else "left")
    return ax


def write_book(number, lang, out, pictures):
    use(lang, number)
    pages = all_pages(pictures)
    assert len(pages) % 2 == 0
    with PdfPages(out / f"shapes-book{book.end}{LANGUAGES[lang]}.pdf", metadata={"Title": tr(book.name)}) as pdf:
        for n, page in enumerate(pages, 1):
            fig = plt.figure(figsize=(W / 25.4, H / 25.4))
            put_page(fig, n, page, 0, 0, W, H)
            pdf.savefig(fig)
            plt.close(fig)
    return f"shapes-book{book.end}{LANGUAGES[lang]}.pdf: {len(pages)} pages"


def write_cover(number, lang, out, pictures):
    use(lang, number)
    with PdfPages(out / f"shapes-cover{book.end}{LANGUAGES[lang]}.pdf", metadata={"Title": tr(book.name)}) as pdf:
        for side, function in ((1, cover), (2, back_cover)):
            fig = plt.figure(figsize=((W + 2 * BLEED) / 25.4, (H + 2 * BLEED) / 25.4), facecolor=book.dark)
            put_page(fig, side, (function, book.dark), BLEED, BLEED, W, H)
            pdf.savefig(fig)
            plt.close(fig)
    return f"shapes-cover{book.end}{LANGUAGES[lang]}.pdf: front and back"


def spread(pages, left):
    """Two facing pages on A4; left is the number of the left one, 0 for the front cover."""
    fig = plt.figure(figsize=(297 / 25.4, H / 25.4))
    for number, x in ((left, 148.5 - W), (left + 1, 148.5)):
        if 1 <= number <= len(pages):
            put_page(fig, number, pages[number - 1], x, 0, W, H)
    fig.add_artist(plt.Line2D((0.5, 0.5), (0, 1), color="#c9d0d7", lw=0.5, ls=(0, (2, 4))))
    return fig


def write_a4(number, lang, out, pictures):
    use(lang, number)
    pages = all_pages(pictures)
    with PdfPages(out / f"shapes-book{book.end}-a4{LANGUAGES[lang]}.pdf", metadata={"Title": tr(book.name)}) as pdf:
        for left in range(0, len(pages) + 1, 2):
            fig = spread(pages, left)
            pdf.savefig(fig)
            plt.close(fig)
    return f"shapes-book{book.end}-a4{LANGUAGES[lang]}.pdf: {len(pages) // 2 + 1} sheets"


def write_images(number, lang, out, pictures, lefts):
    use(lang, number)
    (out / f"pages{book.end}{LANGUAGES[lang]}").mkdir(parents=True, exist_ok=True)
    pages = all_pages(pictures)
    for left in lefts:
        fig = spread(pages, left)
        fig.savefig(out / f"pages{book.end}{LANGUAGES[lang]}" / f"{left:03}.png", dpi=110)
        plt.close(fig)
    return f"pages{book.end}{LANGUAGES[lang]}/: {len(lefts)} images"


if __name__ == "__main__":
    folder = OUT / "book"
    folder.mkdir(parents=True, exist_ok=True)
    everything = {n: read_pictures(n) for n in BOOKS}
    # The second book has no picture of the first: at most one line in common.
    for p in everything[1]:
        for q in everything[2]:
            assert p.title != q.title, p.title
            same = {(p.ring, w, h, s) for w, h, _, s in p.steps} & {(q.ring, w, h, s) for w, h, _, s in q.steps}
            assert len(same) <= 1, f"{q.title} is too much like {p.title}"
    options = [str(n) for n in BOOKS] + list(LANGUAGES)
    numbers = [n for n in BOOKS if str(n) in sys.argv[1:]] or list(BOOKS)
    langs = [a for a in sys.argv[1:] if a in LANGUAGES] or list(LANGUAGES)
    titles = {a for a in sys.argv[1:] if a not in options}
    if titles:
        assert titles <= {p.title for n in numbers for p in everything[n]}, titles
        for n in numbers:
            for lang in langs:
                if lefts := [p.page for p in everything[n] if p.title in titles]:
                    print(write_images(n, lang, folder, everything[n], lefts))
        raise SystemExit
    with ProcessPoolExecutor(8) as pool:
        jobs = []
        for n in numbers:
            lefts = list(range(0, FIRST_PAGE + 2 * len(everything[n]) + 3, 2))
            for lang in langs:
                jobs += [pool.submit(f, n, lang, folder, everything[n]) for f in (write_book, write_a4, write_cover)]
                jobs += [pool.submit(write_images, n, lang, folder, everything[n], lefts[i::2]) for i in range(2)]
        for job in jobs:
            print(job.result())
    for n in numbers:
        print(f"book {n}:", *(f"{SET_NAMES[s]}: {sum(p.sets == s for p in everything[n])}," for s in SET_NAMES),
              "stars:", *(f"{k}: {sum(p.stars == k for p in everything[n])}" for k in (1, 2, 3)))
