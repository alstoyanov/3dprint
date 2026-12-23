"""Tile fit test: the rim of one die face in several pocket widths, to find the best fit.

Each frame has the same wall profile and depth as a pocket in model.py, without the
floor: it sits on the table, the tile drops in from above and can be pushed out from
below. The number on the tab is the pocket width in mm.

Run:  python models/tile-dice/fit_test.py
Writes out/tile-fit-test.gcode.3mf (Textured PEI, Bambu PLA Basic, no supports).
"""

from build123d import *  # noqa: F403

from model import DEPTH, EDGE_CHAMFER, LEDGE
from printkit.build import export
from printkit.slice import slice_to_3mf

WIDTHS = [24.2, 24.4, 24.6, 24.8, 25.0, 25.2]  # 25.5 was too loose (2026-12-21)
FOOT_CHAMFER = 0.4        # inside bottom edge, so elephant's foot can't pinch the tile
TAB = (17.0, 8.0, 1.6)    # label tab: width, length, thickness
TEXT, TEXT_DEPTH = 6.0, 0.6


def frame(width: float) -> Part:
    outer = width + 2 * (LEDGE + EDGE_CHAMFER)
    bottom = (Align.CENTER, Align.CENTER, Align.MIN)
    body = Box(outer, outer, DEPTH, align=bottom)
    body = chamfer(body.faces().sort_by(Axis.Z)[-1].edges(), EDGE_CHAMFER)
    tab_y = -outer / 2 - TAB[1] / 2
    body += Pos(0, tab_y + 0.5, 0) * Box(TAB[0], TAB[1] + 1, TAB[2], align=bottom)
    body -= Pos(0, 0, -1) * Box(width, width, DEPTH + 2, align=bottom)
    foot = [
        e for e in body.edges()
        if abs(e.length - width) < 0.01 and abs(e.center().Z) < 0.01
        and max(abs(e.center().X), abs(e.center().Y)) < width / 2 + 0.01
    ]
    assert len(foot) == 4, f"expected 4 inside bottom edges, found {len(foot)}"
    body = chamfer(foot, FOOT_CHAMFER)
    text = extrude(Text(f"{width:.1f}", font_size=TEXT, font="Arial"), amount=2)
    return body - Pos(0, tab_y, TAB[2] - TEXT_DEPTH) * text


if __name__ == "__main__":
    parts = {f"tile-fit-{round(w * 10)}": frame(w) for w in WIDTHS}
    reports = export(parts, __file__, step=False)
    print(slice_to_3mf([r.path for r in reports], reports[0].path.parent / "tile-fit-test.gcode.3mf"))
