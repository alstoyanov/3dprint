"""Secret Huffman wheel: a coding tree on a disc, with a key disc that changes its 0s and 1s.

Run:  python models/cryptography/huffman-wheel/model.py [--slice | --slice-only [names]]
Then: python models/cryptography/huffman-wheel/preview.py    checks the coding and the fits

How it works
  tree disc  raised lines lead from the centre to the letters. Every fork has a window.
             The knob in the middle turns it; three springs in its edge click.
  key disc   carries a pattern of black and white cells that shows through the windows.
             At a fork, the colour on your side is the bit: white 0, black 1.
  pin        pushed through the back of the key disc into the knob
  pegs       join the English and the Bulgarian wheel back to back (optional)

There is exactly one fork for every gap between two neighbouring letters, so each window
sits at its own angle and any click of the key disc puts a whole cell under every window.

Coordinates: angles (phi) in degrees clockwise from the top, seen from above; z = 0 is the
underside of the part. Every part is a stack of 0.2 mm layers, in print orientation.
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

# --- Code ------------------------------------------------------------------------------
SEED = 20261228                    # the key pattern; another number makes another secret disc
MAX_BITS = 7
SPACE = " "
SPACE_SHARE = 0.18
# Approximate letter frequencies in percent.
FREQ = {
    "en": dict(E=12.7, T=9.06, A=8.17, O=7.51, I=6.97, N=6.75, S=6.33, H=6.09, R=5.99, D=4.25, L=4.03, C=2.78,
               U=2.76, M=2.41, W=2.36, F=2.23, G=2.02, Y=1.97, P=1.93, B=1.49, V=.98, K=.77, J=.15, X=.15,
               Q=.095, Z=.074),
    "bg": dict(А=11.9, Б=1.6, В=4.5, Г=1.6, Д=3.5, Е=8.9, Ж=.8, З=2.1, И=9.1, Й=.7, К=3.4, Л=3.2, М=2.5, Н=7.2,
               О=8.7, П=2.9, Р=4.8, С=5, Т=7.6, У=1.5, Ф=.2, Х=.7, Ц=.7, Ч=1.6, Ш=.6, Щ=.6, Ъ=1.6, Ь=.05,
               Ю=.1, Я=2),
}

# --- Tree disc (radii, mm) ----------------------------------------------------------------
HUB_R = 8.0                        # knob
RING_0, RING_W = 13.0, 2.4         # inner edge of the first ring of forks, and ring width
WINDOW_HALF = 0.42                 # half width of a window, in letter steps
WINDOW_IN = 0.3                    # frame between a window and the edges of its ring
LINE_W = 0.9
LINE_END = 29.9
LETTER_R = 33.4
CAP_H = {"en": 4.6, "bg": 4.2}
LETTER_MAX_W = 5.6
TREE_R = 38.6
TREE_T, RAISED = 1.6, 0.6
KNOB_H = 4.0                       # above the face
KNOB_ROOF = 1.2

# --- Click springs in the edge of the tree disc -----------------------------------------------
ARM_T, SLIT, ARM_DEG = 1.4, 1.0, 21.0
NOSE_R, PRELOAD = 1.0, 0.1
FENCE_R, FENCE_OUT = 38.9, 40.4    # black ring on the key disc with one notch per letter
NOTCH_R, NOTCH = 1.2, 0.6
FENCE_H = 1.8                      # above the white face

# --- Key disc ------------------------------------------------------------------------------------
KEY_R = 45.6
KEY_LETTER_R, KEY_CAP_H, KEY_MAX_H = 43.0, 4.0, 4.7
KEY_T, PATTERN = 2.4, 0.4
LAND = 0.8                         # the tree disc runs on two rings, 0.4 above the pattern
TREE_Z = KEY_T + LAND              # underside of the tree disc

# --- Pin and pegs ---------------------------------------------------------------------------------
PIN_R, PIN_HEAD_R, PIN_HEAD = 4.0, 7.0, 1.4
HEAD_POCKET = 1.6
BORE_R = PIN_R + p2s.HOLE_COMPENSATION                       # in the knob, gripped by the ribs
KEY_BORE_R = PIN_R + p2s.CLEARANCE_SLIDE + p2s.HOLE_COMPENSATION
BORE_TOP = TREE_T + KNOB_H - KNOB_ROOF                         # in tree disc coordinates
PIN_L = TREE_Z + BORE_TOP - PIN_HEAD                           # stem; the head then ends flush, 0.2 play
PEG_R, PEG_AT, PEG_DEPTH, PEG_L = 2.5, 34.0, 1.6, 3.0

FONT = FontProperties(family="Arial", weight="bold")


# --- The code -----------------------------------------------------------------------------------------
class Code:
    """Length-limited Huffman tree. leaves: [(letter, path)], in order round the disc."""

    def __init__(self, lang):
        f = FREQ[lang]
        self.lang, self.alphabet = lang, [SPACE, *sorted(f)]      # Cyrillic and Latin both sort by code point
        total = sum(f.values())
        weights = [(SPACE, SPACE_SHARE)] + [(c, v / total * (1 - SPACE_SHARE)) for c, v in f.items()]
        base = sorted([(v, (c,)) for c, v in weights], key=lambda x: x[0])
        pack = base
        for _ in range(MAX_BITS - 1):                              # package-merge
            pairs = [(a[0] + b[0], a[1] + b[1]) for a, b in zip(pack[::2], pack[1::2])]
            pack = sorted(base + pairs, key=lambda x: x[0])
        length = dict.fromkeys(self.alphabet, 0)
        for _, cs in pack[:2 * len(weights) - 2]:
            for c in cs:
                length[c] += 1
        self.leaves, value, last = [], 0, None
        for c in sorted(self.alphabet, key=lambda c: (length[c], self.alphabet.index(c))):
            if last is not None:
                value = (value + 1) << (length[c] - last)
            last = length[c]
            self.leaves.append((c, format(value, f"0{last}b")))
        self.n = len(self.leaves)
        self.step = 360 / self.n
        self.path = dict(self.leaves)
        self.forks = {}                                            # path of a fork -> gap before leaf i
        for i, (_, p) in enumerate(self.leaves):
            for d, bit in enumerate(p):
                if bit == "1":
                    self.forks.setdefault(p[:d], i)

    def phi(self, path):
        """Angle of a fork or a letter."""
        if path in self.forks:
            return (self.forks[path] - 0.5) * self.step
        return next(i for i, (_, p) in enumerate(self.leaves) if p == path) * self.step



def key_pattern():
    """pattern[ring][place]: is the left (anticlockwise) half of the cell black?"""
    x, out = SEED, []
    for _ in range(MAX_BITS):
        row = []
        for _ in range(31):
            x = (x * 1664525 + 1013904223) % 2**32
            row.append(x / 2**32 < 0.5)
        out.append(row)
    return out


# --- Helpers --------------------------------------------------------------------------------------------
def circle(r, x=0.0, y=0.0):
    return Point(x, y).buffer(r, 90)


def ring(r0, r1):
    return circle(r1).difference(circle(r0))


def at(r, phi):
    a = math.radians(90 - phi)
    return r * math.cos(a), r * math.sin(a)


def turned(shape, phi):
    return affinity.rotate(shape, -phi, origin=(0, 0))


def arc(r, phi0, phi1):
    return LineString([at(r, p) for p in np.linspace(phi0, phi1, max(3, int(abs(phi1 - phi0) * 2)))])


def sector(r0, r1, phi0, phi1):
    a = [at(r1, p) for p in np.linspace(phi0, phi1, 24)]
    return Polygon(a + [at(r0, p) for p in np.linspace(phi1, phi0, 24)])


def text(s, cap_h, max_w, max_h=99.0):
    """Outline of s, centred on its own bounds; cap_h is the height of an H."""
    if s == SPACE:                 # the usual "open box" sign for a space
        return box(-2.3, -1.3, 2.3, 1.3).difference(box(-1.4, -0.4, 1.4, 2))
    shape = Polygon()
    for p in TextPath((0, 0), s, size=10, prop=FONT).to_polygons():
        if len(p) > 3:
            shape = shape.symmetric_difference(Polygon(p).buffer(0))
    x0, y0, x1, y1 = shape.bounds
    k = cap_h / TextPath((0, 0), "H", size=10, prop=FONT).get_extents().height
    shape = affinity.translate(shape, -(x0 + x1) / 2, -(y0 + y1) / 2)
    return affinity.scale(shape, min(k, max_w / (x1 - x0)), min(k, max_h / (y1 - y0)), origin=(0, 0))


def stack(height, outline):
    """Mesh of 0.2 mm layers; outline(z) is the shape at the middle of a layer."""
    n = round(height / LAYER)
    solid, previous, start = [], None, 0
    for i in range(n + 1):
        shape = outline((i + 0.5) * LAYER) if i < n else None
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


# --- Tree disc --------------------------------------------------------------------------------------------
def windows(code):
    out = {}
    for path in code.forks:
        r, phi, w = RING_0 + len(path) * RING_W, code.phi(path), WINDOW_HALF * code.step
        out[path] = sector(r + WINDOW_IN, r + RING_W - WINDOW_IN, phi - w, phi + w)
    return out


def tree_lines(code):
    """Line from every window's two sides to the next windows and the letters."""
    lines = [LineString([at(HUB_R - 1, code.phi("")), at(RING_0 + WINDOW_IN, code.phi(""))])]
    for path in code.forks:
        mid, here = RING_0 + (len(path) + 0.5) * RING_W, code.phi(path)
        for bit in "01":
            child = path + bit
            there = code.phi(child)
            side = here + (WINDOW_HALF * code.step if bit == "1" else -WINDOW_HALF * code.step)
            end = RING_0 + len(child) * RING_W + WINDOW_IN if child in code.forks else LINE_END
            lines += [arc(mid, side, there), LineString([at(mid, there), at(end, there)])]
    drawn = unary_union([g.buffer(LINE_W / 2, cap_style="square") for g in lines])
    return drawn.difference(unary_union(list(windows(code).values())))


def tree_letters(code):
    return unary_union([turned(affinity.translate(text(c, CAP_H[code.lang], LETTER_MAX_W), 0, LETTER_R), i * code.step)
                        for i, (c, _) in enumerate(code.leaves)])


def nose_steps(n):
    return [round(n * (1 + 2 * i) / 6) for i in range(3)]


def tree_outline(code):
    disc = circle(TREE_R)
    for k in nose_steps(code.n):
        phi = k * code.step
        r = TREE_R - ARM_T
        disc = disc.difference(sector(r - SLIT, r, phi - ARM_DEG, phi + 3.6))
        disc = disc.difference(sector(r - SLIT, TREE_R + 1, phi + 1.6, phi + 3.6))
        tip = FENCE_R + NOTCH + PRELOAD
        disc = disc.union(circle(NOSE_R, *at(tip - NOSE_R, phi)))
    return disc


def mark():
    """Arrow on the tree disc's edge, pointing at the key letter."""
    return Polygon([(-1.5, TREE_R - 2.3), (1.5, TREE_R - 2.3), (0, TREE_R - 0.3)])


def make_tree(lang):
    code = Code(lang)
    base = tree_outline(code).difference(unary_union(list(windows(code).values())))
    raised = unary_union([tree_lines(code), tree_letters(code), mark()])
    grip = circle(HUB_R).difference(unary_union([circle(1.3, *at(HUB_R + 0.6, 36 * k)) for k in range(10)]))
    bore = circle(BORE_R)
    top = TREE_T + KNOB_H

    def outline(z):
        if z < TREE_T:
            shape = inset(base, 0.2 - z)
        else:
            shape = inset(grip, 0.6 - (top - z))
            if z < TREE_T + RAISED:
                shape = shape.union(raised)
        return shape.difference(bore.buffer(max(CHAMFER - z, 0))) if z < BORE_TOP else shape

    return stack(top, outline)


# --- Key disc -----------------------------------------------------------------------------------------------
def black_cells(code):
    """The key pattern, with the space of the key letters at the mark."""
    cells = []
    for d, row in enumerate(key_pattern()):
        r = RING_0 + d * RING_W
        for i in range(code.n):
            phi = (i - 0.5) * code.step
            side = (phi - code.step / 2, phi) if row[i] else (phi, phi + code.step / 2)
            cells.append(sector(r, r + RING_W, *side))
    return unary_union(cells).buffer(0.01).buffer(-0.01)


def key_letters(code):
    return unary_union([turned(affinity.translate(text(c, KEY_CAP_H, LETTER_MAX_W, KEY_MAX_H), 0, KEY_LETTER_R),
                               i * code.step) for i, c in enumerate(code.alphabet)])


def fence(code):
    notches = [circle(NOTCH_R, *at(FENCE_R + NOTCH - NOTCH_R, i * code.step)) for i in range(code.n)]
    return circle(FENCE_OUT).difference(circle(FENCE_R).union(unary_union(notches)))


def make_key(lang):
    code = Code(lang)
    grips = [circle(1.6, *at(KEY_R + 1.0, (i + 0.5) * code.step)) for i in range(code.n)]
    disc = circle(KEY_R).difference(unary_union(grips))
    lands = circle(12).union(ring(30.8, 36))
    pattern, wall, marks, bore = black_cells(code), fence(code), key_letters(code), circle(KEY_BORE_R)
    pegs = unary_union([circle(PEG_R + p2s.CLEARANCE_PRESS, *at(PEG_AT, 120 * k)) for k in range(3)])

    def outline(z):
        if z < KEY_T:
            shape = inset(disc, max(CHAMFER - z, 0))
            if z < PEG_DEPTH:
                shape = shape.difference(pegs)
            if z < HEAD_POCKET:
                return shape.difference(circle(PIN_HEAD_R + p2s.CLEARANCE_SLIDE))
        else:
            up = z - KEY_T
            parts = [wall] * (up < FENCE_H) + [lands] * (up < LAND) + [marks] * (up < RAISED) + [pattern] * (up < PATTERN)
            shape = unary_union(parts)
        return shape.difference(bore)

    return stack(KEY_T + FENCE_H, outline)


# --- Small parts ----------------------------------------------------------------------------------------------
def make_pin():
    core = circle(PIN_R - 0.35)
    ribs = unary_union([circle(0.6, *at(PIN_R + 0.1 - 0.6, 60 * k)) for k in range(6)])
    height = PIN_HEAD + PIN_L

    def outline(z):
        if z < PIN_HEAD:
            return inset(circle(PIN_HEAD_R), CHAMFER - z)
        up = PIN_HEAD + PIN_L - z
        # Smooth where it turns in the key disc, ribbed where the knob grips it.
        shape = core.union(ribs) if z > TREE_Z + 0.2 else circle(PIN_R)
        return inset(shape, 0.6 - up)

    return stack(height, outline)


def make_peg():
    return stack(PEG_L, lambda z: inset(circle(PEG_R), max(CHAMFER - z, CHAMFER - (PEG_L - z))))


# --- Build ---------------------------------------------------------------------------------------------------------
JOBS = {"tree-en": (make_tree, "en"), "key-en": (make_key, "en"), "tree-bg": (make_tree, "bg"),
        "key-bg": (make_key, "bg"), "pin": (make_pin,), "peg": (make_peg,)}


def export_one(name):
    log = io.StringIO()
    with contextlib.redirect_stdout(log):
        f, *args = JOBS[name]
        export({name: f(*args)}, __file__)
    return log.getvalue().split("Open in")[0].rstrip() + "\n"


def slice_all(only=()):
    from printkit.slice import slice_to_3mf

    out = Path(__file__).resolve().parent / "out"
    tree = (["#FF6A13", "#000000"], [(round(TREE_T + LAYER, 2), 2)])
    key = (["#FFFFFF", "#000000"], [(round(KEY_T + LAYER, 2), 2)])
    todo = {"1-tree-en": (["tree-en"], *tree), "2-key-en": (["key-en"], *key),
            "3-pins-and-pegs": (["pin", "pin", "peg", "peg", "peg"], None, None),
            "4-tree-bg": (["tree-bg"], *tree), "5-key-bg": (["key-bg"], *key)}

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
        with ProcessPoolExecutor(5) as pool:
            for log in pool.map(export_one, JOBS):
                print(log)
        if "--slice" in sys.argv:
            slice_all()
