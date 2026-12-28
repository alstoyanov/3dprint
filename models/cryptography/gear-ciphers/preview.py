"""Check the assembled gear ciphers and draw them. Run after model.py.

For each of the four wheel sets: do the teeth turn without touching and without too much
play, does any part run into another, and does the window code and decode correctly when
the letters are read from the real wheel angles? Draws out/wheels.png and out/assembly.png.
"""

import math
import random
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import manifold3d
import numpy as np
import trimesh
from shapely import affinity

sys.path.insert(0, str(Path(__file__).resolve().parent))
import model as m  # noqa: E402

OUT = Path(__file__).resolve().parent / "out"
D = m.AXIS_DIST / 2
SETS = [(lang, c) for lang in m.ALPHABET for c in m.CIPHERS]


def solid(name, turn=0.0, at=(0, 0, 0), flip=False):
    mesh = trimesh.load(OUT / f"{name}.stl")
    s = manifold3d.Manifold(manifold3d.Mesh(np.asarray(mesh.vertices, np.float32), np.asarray(mesh.faces, np.uint32)))
    if flip:
        s = s.rotate((0, 180, 0))
    return s.rotate((0, 0, turn)).translate(at)


def LID():
    return solid("lid", at=(0, 0, m.BOX_H + m.LID_T), flip=True)


def working(lang, cipher, t=0.0, click=0):
    """The wheels in use, turned by t letters, with the dial moved by some clicks."""
    a, b = t * 360 / len(m.white_symbols(lang)), 360 / len(m.orange_symbols(lang, cipher))
    z = m.WHEEL_Z
    return {"white": solid(f"white-{lang}", a, (-D, 0, z)),
            "gear": solid(f"gear-{lang}-{cipher}", -t * b, (D, 0, z)),
            "dial": solid(f"dial-{lang}-{cipher}", (click - t) * b, (D, 0, z + m.DIAL_Z))}


def knobs(lang, cipher, t=0.0, click=0, away=False):
    """The knobs in the wheels, or on their pegs under the lid."""
    if away:
        top = m.STORE_TOP + m.DECK_T - m.PEG_POCKET + m.KNOB_TOP - m.STEM_Z
        places = [(0, (0, y, top)) for y in (-m.PEG_Y, m.PEG_Y)]
    else:
        top = m.WHEEL_Z + m.KNOB_TOP
        places = [(t * 360 / len(m.white_symbols(lang)), (-D, 0, top)),
                  ((click - t) * 360 / len(m.orange_symbols(lang, cipher)), (D, 0, top))]
    return {f"knob {i}": solid("knob", a, at, flip=True) for i, (a, at) in enumerate(places)}


def stored(lang, cipher):
    """The other white wheel and three orange wheels, in two stacks under the deck."""
    other = next(a for a in m.ALPHABET if a != lang)
    spare = [f"white-{other}", *[f"{a}-{c}" for a, c in SETS if (a, c) != (lang, cipher)]]
    out = {}
    for i, name in enumerate(spare):
        x, z = (-m.STORE_X, m.STORE_X)[i % 2], m.FLOOR + (i // 2) * m.WHEEL_H
        if name.startswith("white"):
            out[f"stored {name}"] = solid(name, 0, (x, 0, z))
        else:
            out[f"stored gear-{name}"] = solid(f"gear-{name}", 0, (x, 0, z))
            out[f"stored dial-{name}"] = solid(f"dial-{name}", 0, (x, 0, z + m.DIAL_Z))
    return out


# --- Reading the window from wheel angles (degrees, counterclockwise) ----------------
def at_window(symbols, angle, window):
    """Symbol whose place on the disc is at the window, and how far off centre it is."""
    step = 360 / len(symbols)
    j = round(angle / step)
    return symbols[j % len(symbols)], abs(angle / step - j) * step


class Machine:
    def __init__(self, lang, cipher, key):
        self.w, self.o = m.white_symbols(lang), m.orange_symbols(lang, cipher)
        self.steps = 0                          # teeth the white wheel has turned, counterclockwise
        self.dial = -self.o.index(key)          # clicks of the dial on its gear

    def read(self):
        a, e1 = at_window(self.w, self.steps * 360 / len(self.w), 0)
        b, e2 = at_window(self.o, (-self.steps - self.dial) * 360 / len(self.o), 180)
        assert max(e1, e2) < 1e-6
        return a, b

    def turn_until(self, side, letter):
        for _ in range(len(self.w)):
            self.steps += 1
            if self.read()[side] == letter:
                return self.read()[1 - side]
        raise ValueError(letter)


def coding(lang, cipher):
    rng = random.Random(1)
    letters = m.ALPHABET[lang]
    for _ in range(60):
        key = rng.choice(m.orange_symbols(lang, cipher))
        text = "".join(rng.choice(m.white_symbols(lang)) for _ in range(40))
        if cipher == "drift":                   # doubles need a filler between them
            text = "".join(c for i, c in enumerate(text) if i == 0 or text[i - 1] != c)
            text = text.lstrip()                # the wheel starts on the space
        enc, dec = Machine(lang, cipher, key), Machine(lang, cipher, key)
        assert enc.read() == (m.SPACE, key)     # the key shows opposite the space
        code = "".join(enc.turn_until(0, c) for c in text)
        assert "".join(dec.turn_until(1, c) for c in code) == text
        if cipher == "twin":                    # the same action also decodes
            assert "".join(dec.turn_until(0, c) for c in code) == text
        else:
            assert m.SPACE not in code
    a = Machine(lang, cipher, letters[10])
    return "".join(a.turn_until(0, c) for c in ("MEXET AT THE OAK" if lang == "en" else "СРЕЩА ДО ДЪБА"))


def check(job):
    lang, cipher = job
    nw, no = len(m.white_symbols(lang)), len(m.orange_symbols(lang, cipher))
    white, orange = m.white_gear_outline(lang), m.orange_gear_outline(lang, cipher)
    out = [f"{lang} {cipher}: {nw} + {no} teeth"]

    # Teeth, through one whole tooth: overlap at the exact angle, and play of the orange wheel.
    def pair(f, extra=0.0):
        return (affinity.translate(m.turned(white, f * 360 / nw), -D, 0),
                affinity.translate(m.turned(orange, -f * 360 / no + extra), D, 0))
    over, gaps, play = 0, [], []
    for f in np.linspace(0, 1, 11):
        a, b = pair(f)
        over = max(over, a.intersection(b).area)
        gaps.append(a.distance(b))
        play.append(sum(next(e for e in np.arange(0.05, 3, 0.05) if a.intersects(pair(f, s * e)[1])) for s in (1, -1)))
    out.append(f"  teeth: overlap {over:.4f} mm2, gap {min(gaps):.2f} mm, "
               f"play {math.radians(max(play)) * D:.2f} mm at the teeth")
    ok = over < 1e-6 and max(play) < 2

    # Parts against each other at a few positions, with the lid on, the other wheels stored
    # and the knobs either in use or put away.
    fixed = {"box": solid("box"), "deck": solid("deck", at=(0, 0, m.STORE_TOP)), "lid": LID(), **stored(lang, cipher)}
    worst = {}
    for t, away in ((0, False), (0.3, True), (5.5, False), (12.8, True)):
        everything = {**fixed, **working(lang, cipher, t, 7), **knobs(lang, cipher, t, 7, away)}
        names = list(everything)
        for i, a in enumerate(names):
            for b in names[i + 1:]:
                v = (everything[a] ^ everything[b]).volume()
                worst[a, b] = max(worst.get((a, b), 0), v)
    touching = {k: round(v, 2) for k, v in worst.items() if v > 0.01}
    out.append(f"  touching parts (mm3): {touching}")
    springs = {("gear", "dial")} | {(f"stored gear-{a}-{b}", f"stored dial-{a}-{b}") for a, b in SETS}
    ok &= set(touching) <= springs             # only the click springs may touch their dials
    apart = 2 * m.STORE_X - m.AXIS_DIST - 2 * m.AXIS_DIST / len(m.white_symbols("en"))
    top = max(s.bounding_box()[5] for s in {**fixed, **working(lang, cipher), **knobs(lang, cipher, away=True)}.values())
    out.append(f"  closed box is {top:.1f} mm high, nothing above the lid")
    ok &= top < m.BOX_H + m.LID_T + 1e-3
    out.append(f"  stored stacks: {apart:.2f} mm between the teeth in any position")
    ok &= apart > 0.3
    out.append(f"  coding ok; sample with key {m.ALPHABET[lang][10]}: {coding(lang, cipher)!r}")
    return ok, "\n".join(out)


def draw_wheels():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import PathPatch
    from matplotlib.path import Path as MPath
    import shapely

    def fill(ax, shape, colour, z):
        for p in shapely.get_parts(shape):
            if p.geom_type != "Polygon":
                continue
            rings = [p.exterior, *p.interiors]
            path = MPath.make_compound_path(*[MPath(np.asarray(r.coords), closed=True) for r in rings])
            ax.add_patch(PathPatch(path, fc=colour, ec="none", zorder=z))

    fig, axes = plt.subplots(3, 2, figsize=(15, 12.5))
    for ax, (lang, cipher), lid in zip(axes.flat, [*SETS, ("en", "twin"), ("bg", "drift")], [0, 0, 0, 0, 1, 2]):
        w, o, t = m.white_symbols(lang), m.orange_symbols(lang, cipher), 5
        left = lambda s: affinity.translate(m.turned(s, t * 360 / len(w)), -D, 0)
        right = lambda s, k=0: affinity.translate(m.turned(s, (-t + k) * 360 / len(o)), D, 0)
        fill(ax, m.rounded(m.WALL), "#222", 0)
        fill(ax, m.rounded(0), "#444", 1)
        fill(ax, left(m.white_gear_outline(lang)), "#ddd", 2)
        fill(ax, right(m.orange_gear_outline(lang, cipher)), "#888", 2)
        fill(ax, left(m.circle(m.DISC_R)), "#fff", 3)
        fill(ax, right(m.circle(m.DISC_R)), "#ff6a13", 3)
        k = o.index(m.ALPHABET[lang][10])
        fill(ax, left(m.letters(w, m.CAP_H[lang], 0).union(m.name_plate(lang.upper()))), "#000", 4)
        fill(ax, right(m.letters(o, m.CAP_H[lang], 180).union(m.name_plate(lang.upper(), cipher.upper())), k), "#000", 4)
        if lid:
            top = m.rounded(m.WALL).difference(m.both(m.circle(m.KNOB_HOLE_R)))
            top = top.difference(m.box(-m.WINDOW_X, -m.WINDOW_Y, m.WINDOW_X, m.WINDOW_Y))
            fill(ax, top, "#222", 5)
            fill(ax, m.lid_marks(), "#777", 6)
        if lid == 1:
            fill(ax, left(m.knob_outline(14)), "#000", 7)
            fill(ax, right(m.knob_outline(14), k), "#000", 7)
        else:
            if not lid:
                fill(ax, left(m.hexagon()), "#444", 7)
                fill(ax, right(m.hexagon(), k), "#444", 7)
                fill(ax, affinity.translate(m.knob_outline(14), 0, m.PEG_Y), "#000", 7)
                fill(ax, affinity.translate(m.knob_outline(14), 0, -m.PEG_Y), "#000", 7)
            fill(ax, m.both(m.circle(m.PILLAR_R)), "#999", 8)
        ax.set_xlim(-76, 76), ax.set_ylim(-41, 41), ax.set_aspect("equal"), ax.axis("off")
        ax.set_title(f"{lang} {cipher}{['; open, knobs put away', '; in use', '; closed for the drawer'][lid]}")
    fig.tight_layout()
    fig.savefig(OUT / "wheels.png", dpi=90)
    plt.close(fig)


def draw_section(lang="en", cipher="drift"):
    """Cut through both pillars, and the springs in the dial seen from below."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    no = len(m.orange_symbols(lang, cipher))
    colour = lambda n: ("#222" if "knob" in n else "#eee" if "white" in n else "#4a90d9" if "gear" in n else "#ff6a13")
    parts = [("#444", solid("box")), ("#999", solid("deck", at=(0, 0, m.STORE_TOP))), ("#777", LID())]
    parts += [(colour(n), s) for n, s in {**working(lang, cipher), **stored(lang, cipher)}.items()]
    away, used = knobs(lang, cipher, away=True), knobs(lang, cipher)
    fig, axes = plt.subplots(2, 2, figsize=(17, 11), width_ratios=[1.9, 1], height_ratios=[1, 1.6])
    views = [(axes[0, 0], away, (-90, 0, 0), "closed for the drawer, cut through the pillars", (1, 1)),
             (axes[0, 1], away, (0, -90, 0), "the same, cut through the stored knobs", (1, 1)),
             (axes[1, 0], used, (-90, 0, 0), "in use", (1, 1))]
    for ax, extra, turn, title, _ in views:
        for c, s in parts + [("#222", k) for k in extra.values()]:
            for p in s.rotate(turn).slice(0).to_polygons():
                u, v = (p[:, 0], p[:, 1]) if turn[0] else (p[:, 1], -p[:, 0])
                ax.fill(u, np.abs(v), fc=c, ec="k", lw=0.5)
        ax.set_title(title)
    b = axes[1, 1]
    level = m.DIAL_Z + 1
    dial = m.circle(m.DISC_R).difference(m.wave(no).difference(m.circle(m.GROOVE_IN)))
    for shape, colour in ((dial, "#ff6a13"), (m.unary_union(m.spring_arms(no)), "#4a90d9")):
        for p in getattr(shape, "geoms", [shape]):
            b.fill(*p.exterior.xy, fc=colour, ec="k", lw=0.5, alpha=0.8)
            for h in p.interiors:
                b.fill(*h.xy, fc="w", ec="k", lw=0.5, zorder=0.9 if colour != "#ff6a13" else 1)
    b.set_title(f"springs in the dial, {level:.1f} mm above the wheel's underside")
    for ax in axes.flat:
        ax.set_aspect("equal")
    fig.tight_layout()
    fig.savefig(OUT / "assembly.png", dpi=80)
    plt.close(fig)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")     # Cyrillic on a Windows console
    with ProcessPoolExecutor(6) as pool:
        drawings = [pool.submit(draw_wheels), pool.submit(draw_section)]
        results = list(pool.map(check, SETS))
        for d in drawings:
            d.result()
    print("\n".join(r for _, r in results))
    good = all(ok for ok, _ in results)
    print("ALL GOOD" if good else "PROBLEMS")
    sys.exit(not good)
