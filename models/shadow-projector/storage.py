"""Storage boxes for the shadow projector: same outer size, same slots, open at the top.

  storage-pictures   16 slots for still plates + bays for the projector box and phone holder
  storage-moving     10 wide slots for moving plates, with room for the levers and knobs
  storage-clip       holds two boxes together at the rim (print two)

Run:  python models/shadow-projector/storage.py [pictures|moving] [--slice]
X = plate width, Y = front to back, Z up; the inside corner at the front left is (0, 0).
"""

import sys
from pathlib import Path

import numpy as np
import trimesh
from matplotlib.font_manager import FontProperties
from matplotlib.textpath import TextPath
from shapely import affinity
from shapely.geometry import Polygon, box as rect
from shapely.ops import unary_union

import bat_plate as B
import model as M
from printkit import p2s

# --- What goes in --------------------------------------------------------------------
PLATE_W = M.PLATE + 0.6                                   # plate + side play
TUBE = M.OUTER + 1.0                                      # projector box, standing on its back end
HOLDER_T = 2 * M.PANEL_T + M.PHONE_CHANNEL + M.RIB_D + 1.0  # phone holder, front to back

# --- Shared design ----------------------------------------------------------------------
WALL = 5 * p2s.LINE_WIDTH       # 2.1
INNER_WALL = 4 * p2s.LINE_WIDTH
FLOOR = 1.6
HEIGHT = 60.0                   # above the floor; plates stick out 39 mm at the tab
CORNER = 5.0
SLOT = M.PLATE_T + 1.0
FIN_T, FIN_D = 2.0, 4.0         # ribs that form the slots
FIN_TIP = 0.8                   # fins get thinner at the top, so plates find the slot
LEAD = 5.0

STILL_N, STILL_PITCH = 16, SLOT + FIN_T
MOVING_N, MOVING_PITCH = 10, 17.0
MOVING_FRONT = MOVING_PITCH - SLOT - 2 * FIN_T   # free space in front of a plate for its lever
LOW = 8.0                       # moving: height of the right-hand slots, below the arms

STILL_D = STILL_N * STILL_PITCH + FIN_T
IN_W = TUBE + INNER_WALL + HOLDER_T
IN_D = max(STILL_D + INNER_WALL + TUBE, MOVING_N * MOVING_PITCH + 2.0)
RIM = FLOOR + HEIGHT


def prism(shape, z0, z1):
    parts = [B.prism(g, z0, z1) for g in getattr(shape, "geoms", [shape])]
    return trimesh.util.concatenate(parts) if len(parts) > 1 else parts[0]


def fin(x0, x1, y0, height):
    """Rib from x0 to x1, FIN_T thick from y0, thinner at the top."""
    d, z = (FIN_T - FIN_TIP) / 2, FLOOR + height
    lead = min(LEAD, height / 2)
    side = Polygon([(y0, FLOOR - 0.5), (y0 + FIN_T, FLOOR - 0.5), (y0 + FIN_T, z - lead),
                    (y0 + FIN_T - d, z), (y0 + d, z), (y0, z - lead)])
    m = trimesh.creation.extrude_polygon(side, x1 - x0)     # (y, z, x) -> (x, y, z)
    m.apply_transform(np.array([[0, 0, 1, x0], [1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 0, 1.0]]))
    return m


def label(text, size=13.0, depth=0.6):
    """Letters to cut into the front wall."""
    loops = [Polygon(p) for p in TextPath((0, 0), text, size=size, prop=FontProperties(weight="bold")).to_polygons()]
    shape = Polygon()
    for q in loops:
        shape = shape.symmetric_difference(q.buffer(0))
    x0, y0, x1, y1 = shape.bounds
    shape = affinity.translate(shape, IN_W / 2 - (x0 + x1) / 2, FLOOR + HEIGHT / 2 - (y0 + y1) / 2)
    m = prism(shape, 0, depth + 1)                          # (x, z, -y)
    m.apply_transform(np.array([[1, 0, 0, 0], [0, 0, -1, -WALL + depth], [0, 1, 0, 0], [0, 0, 0, 1.0]]))
    return m


def shell():
    """The part both boxes share: floor with chamfered edge, and the outer wall."""
    inner = rect(0, 0, IN_W, IN_D).buffer(-(CORNER - WALL)).buffer(CORNER - WALL)
    outer = rect(0, 0, IN_W, IN_D).buffer(-(CORNER - WALL)).buffer(CORNER)
    edge = trimesh.util.concatenate([prism(outer.buffer(-0.5), 0, 0.01), prism(outer, 0.5, FLOOR)])
    return [edge.convex_hull, prism(outer.difference(inner), FLOOR - 0.5, RIM)]


def finish(parts, text):
    solid = trimesh.boolean.union(parts)
    return trimesh.boolean.difference([solid, label(text)])


def still_slot(i):
    """Y of the front face of slot i."""
    return FIN_T + i * STILL_PITCH


def moving_slot(i):
    return (i + 1) * MOVING_PITCH - FIN_T - SLOT


def pictures_box():
    parts = shell()
    for i in range(STILL_N + 1):
        y = i * STILL_PITCH
        parts += [fin(-0.5, FIN_D, y, HEIGHT), fin(PLATE_W - FIN_D, PLATE_W + 0.5, y, HEIGHT)]
    t = INNER_WALL
    y = STILL_D
    parts += [
        prism(rect(PLATE_W, -0.5, PLATE_W + t, y + t), FLOOR - 0.5, RIM),        # right end of the slots
        prism(rect(-0.5, y, TUBE + t, y + t), FLOOR - 0.5, FLOOR + HEIGHT / 2),  # slots | projector
        prism(rect(TUBE, y, TUBE + t, IN_D + 0.5), FLOOR - 0.5, FLOOR + HEIGHT / 2),  # projector | holder
    ]
    return finish(parts, "PICTURES")


def moving_box():
    parts = shell()
    for i in range(MOVING_N):
        for y in (moving_slot(i) - FIN_T, moving_slot(i) + SLOT):
            parts += [fin(-0.5, FIN_D, y, HEIGHT), fin(PLATE_W - FIN_D, PLATE_W + 0.5, y, LOW)]
    parts.append(prism(rect(PLATE_W, -0.5, PLATE_W + INNER_WALL, IN_D + 0.5), FLOOR - 0.5, FLOOR + LOW))
    return finish(parts, "MOVING")


def clip():
    """U that slides over the rims of two boxes side by side. Narrow, so it fits between the fins."""
    gap, depth, leg = 2 * WALL + 0.4, 14.0, 2.1
    u = rect(0, 0, gap + 2 * leg, depth + leg + 0.4).buffer(-0.6).buffer(0.6)
    u = u.difference(rect(leg, leg + 0.4, leg + gap, 100))
    return B.prism(u, 0, 9.0)


BOXES = {"pictures": pictures_box, "moving": moving_box}

if __name__ == "__main__":
    from printkit.build import export

    names = [n for n in sys.argv[1:] if not n.startswith("-")] or list(BOXES)
    out = Path(__file__).resolve().parent / "out"
    for n in names:
        parts = {f"storage-{n}": BOXES[n]()}
        if n == "moving":
            parts["storage-clip"] = clip()
        export(parts, __file__)
        if "--slice" in sys.argv:
            from printkit.slice import slice_to_3mf

            stls = [out / f"storage-{n}.stl"] + ([out / "storage-clip.stl"] * 2 if n == "moving" else [])
            print(slice_to_3mf(stls, out / f"storage-{n}.gcode.3mf"))
