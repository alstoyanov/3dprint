"""Tile dice: a printed core with a pocket on each face for a square ceramic tile.

Six tiles (about 24.4 x 24.4 x 5 mm) are pressed into the pockets and become the faces
of the die. The core is a cube with large 45 deg chamfers instead of square edges, so
little plastic shows: a narrow ledge around each tile and the sloped edge strips.
Each pocket's floor sits behind the edges of the neighbouring pockets, so the tiles
don't collide at the cube's edges.

Run:  python models/tile-dice/model.py [--no-slice]
Writes out/tile-dice.stl/.step/.png and out/tile-dice.gcode.3mf (Textured PEI,
Bambu PLA Basic). Units are millimetres. Z is up; the part sits on Z=0.
"""

import sys

from build123d import *  # noqa: F403

from printkit import p2s
from printkit.build import export
from printkit.slice import slice_to_3mf

# --- Parameters ----------------------------------------------------------------
POCKET = 24.4      # pocket width: tight press fit, from fit_test.py (2026-12-21)
TILE_T = 5.0       # tile thickness
DEPTH = 3.5        # pocket depth, picked by the user over 4.0 and 4.5 (2026-12-21)
CORE_WALL = 0.7    # pocket floor sits this far behind the neighbouring pockets
LEDGE = 1.0        # flat top of the pocket wall; the part stands on these when printed
CEILING_RELIEF = 0.2  # side pockets only: their ceilings print on supports and sag
FOOT_CHAMFER = 0.3    # bottom pocket's mouth, so elephant's foot can't pinch the tile

# --- Derived -------------------------------------------------------------------
FLOOR = POCKET / 2 + CORE_WALL            # centre to pocket floor
HALF = FLOOR + DEPTH                      # half the printed part's side
EDGE_CHAMFER = HALF - POCKET / 2 - LEDGE  # 45 deg strip between two ledges
DIE = 2 * (FLOOR + TILE_T)                # finished die, across the tile faces

# The pocket ceilings are bridges as wide as the pocket. Past the clean-bridge limit
# they would sag into the tile's space, so support them (all inside open pockets).
SUPPORTS = POCKET > p2s.MAX_BRIDGE
# Bambu otherwise skips the side pockets' ceilings when the pockets are shallow.
OVERRIDES = {"support_remove_small_overhang": "0"} if SUPPORTS else None

assert 0 < DEPTH < TILE_T, "the tile must stand out of the pocket"
assert CORE_WALL * 2**0.5 >= p2s.MIN_WALL * 0.99, "core too thin between pockets"
assert LEDGE >= p2s.MIN_WALL, "pocket wall too thin"
assert EDGE_CHAMFER > 0, "ledge too wide for the pocket depth"
# The side pockets start and end on whole layers, or their height is off by a layer.
for _z in (HALF - POCKET / 2, HALF + POCKET / 2 + CEILING_RELIEF):
    assert abs(_z / p2s.LAYER_HEIGHT - round(_z / p2s.LAYER_HEIGHT)) < 1e-6, f"z={_z:.2f}"

# --- Geometry ------------------------------------------------------------------
def dice() -> Part:
    low = (Align.CENTER, Align.CENTER, Align.MIN)
    core = Box(2 * HALF, 2 * HALF, 2 * HALF)
    core = chamfer(core.edges(), EDGE_CHAMFER)

    # Top and bottom pockets.
    pocket = Pos(0, 0, FLOOR) * Box(POCKET, POCKET, DEPTH + 1, align=low)
    core -= pocket
    core -= Rot(180, 0, 0) * pocket

    # Side pockets: made on +X, turned around Z, with a slightly raised ceiling.
    side = Pos(FLOOR, 0, -POCKET / 2) * Box(
        DEPTH + 1, POCKET, POCKET + CEILING_RELIEF, align=(Align.MIN, Align.CENTER, Align.MIN)
    )
    for angle in (0, 90, 180, 270):
        core -= Rot(0, 0, angle) * side

    foot = [
        e for e in core.edges()
        if abs(e.length - POCKET) < 0.01 and abs(e.center().Z + HALF) < 0.01
    ]
    assert len(foot) == 4, f"expected 4 bottom mouth edges, found {len(foot)}"
    core = chamfer(foot, FOOT_CHAMFER)
    return Pos(0, 0, HALF) * core  # stands on the bottom pocket's walls


# --- Export --------------------------------------------------------------------
if __name__ == "__main__":
    print(f"part {2 * HALF:.1f} mm, finished die {DIE:.1f} mm, "
          f"pocket {POCKET:.2f} x {POCKET:.2f} x {DEPTH:.1f} mm, edge chamfer {EDGE_CHAMFER:.2f}")
    report = export({"tile-dice": dice()}, __file__)[0]
    if "--no-slice" not in sys.argv:
        print(slice_to_3mf([report.path], report.path.with_suffix(".gcode.3mf"),
                           supports=SUPPORTS, process_overrides=OVERRIDES))
