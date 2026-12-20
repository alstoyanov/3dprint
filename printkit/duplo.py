"""Duplo-compatible base: the underside of a Duplo brick, to put on top of Duplo studs.

Real Duplo measurements (calipers, from the Doblo Factory library's notes):
stud Ø 9.38 mm, stud height 4.55 mm, 2x2 brick 31.7 mm wide, underside tube Ø 13.48 mm.
A Duplo brick grips because its centre tube is slightly bigger than the gap between
four studs and pinches them. Here the tube and the walls touch the studs, and
CLUTCH is the gap between them and the stud (negative = interference).

Calibrate CLUTCH with models/duplo-fit-test.
"""

from __future__ import annotations

import math

from build123d import (
    Align, Axis, Box, BuildPart, BuildSketch, Cylinder, GeomType, Locations, Mode, Text,
    chamfer, extrude,
)

PITCH = 16.0         # stud grid
OUTER_GAP = 0.15     # per side, so a 2x2 is 31.7 mm like the real brick
STUD_D = 9.38
STUD_H = 4.55
CAVITY_H = 5.2       # stud height + 0.65 mm so the base always seats fully
TUBE_WALL = 1.3
TOP = 2.0            # solid roof above the cavity
LEAD_IN = 0.5        # chamfer at the cavity mouth so it slides on easily
BOTTOM_CHAMFER = 0.4  # outer bottom edge; hides elephant's foot

CLUTCH = 0.00        # mm per side; from duplo-fit-test 2026-12-20 (PLA Basic): "00" fits, 10-40 too loose


def height(top: float = TOP) -> float:
    return CAVITY_H + top


def base_cavity_half(nx: int = 2, ny: int = 2, clutch: float = CLUTCH) -> tuple[float, float]:
    """Half width/depth of the open cavity under the base (inner wall faces)."""
    stud_r = STUD_D / 2
    return ((nx - 1) / 2 * PITCH + stud_r + clutch, (ny - 1) / 2 * PITCH + stud_r + clutch)


def base(nx: int = 2, ny: int = 2, clutch: float = CLUTCH, top: float = TOP, label: str | None = None):
    """A nx x ny Duplo-compatible base, cavity facing down, sitting on Z=0, centred on XY."""
    if nx < 2 or ny < 2:
        raise ValueError("Needs at least 2x2: the grip comes from the tube between four studs.")
    stud_r = STUD_D / 2
    ox, oy = nx * PITCH - 2 * OUTER_GAP, ny * PITCH - 2 * OUTER_GAP
    # Inner faces of the walls touch the outer row of studs.
    ix = (nx - 1) / 2 * PITCH + stud_r + clutch
    iy = (ny - 1) / 2 * PITCH + stud_r + clutch
    # Tubes sit between each group of four studs and touch all four.
    tube_r = PITCH / math.sqrt(2) - stud_r - clutch
    tubes = [
        ((i - (nx - 2) / 2) * PITCH, (j - (ny - 2) / 2) * PITCH)
        for i in range(nx - 1)
        for j in range(ny - 1)
    ]
    h = CAVITY_H + top
    bottom = (Align.CENTER, Align.CENTER, Align.MIN)

    with BuildPart() as p:
        Box(ox, oy, h, align=bottom)
        Box(2 * ix, 2 * iy, CAVITY_H, align=bottom, mode=Mode.SUBTRACT)
        with Locations(*tubes):
            Cylinder(tube_r, CAVITY_H, align=bottom)
            Cylinder(tube_r - TUBE_WALL, CAVITY_H, align=bottom, mode=Mode.SUBTRACT)

        edges = p.edges().group_by(Axis.Z)[0]
        lines = edges.filter_by(GeomType.LINE)
        outer = [e for e in lines if abs(abs(e.center().X) - ox / 2) < 1e-3 or abs(abs(e.center().Y) - oy / 2) < 1e-3]
        inner = [e for e in lines if e not in outer]
        tube_out = [e for e in edges.filter_by(GeomType.CIRCLE) if abs(e.radius - tube_r) < 1e-3]
        chamfer(outer, length=BOTTOM_CHAMFER)
        chamfer(inner, length=LEAD_IN)
        chamfer(tube_out, length=LEAD_IN)

        if label:
            with BuildSketch(p.faces().sort_by(Axis.Z)[-1]):
                Text(label, font_size=7, font="Arial")
            extrude(amount=-0.6, mode=Mode.SUBTRACT)
    return p.part
