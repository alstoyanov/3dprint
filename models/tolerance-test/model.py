"""Tolerance test: find the right fit clearances for your P2S.

A block with six 10 mm holes, and six pegs, each smaller than 10 mm by
2 x clearance. The number engraved on each peg and beside each hole is the
clearance per side in hundredths of a mm (15 = 0.15 mm).

Print both parts in the filament you plan to use, push each peg into each hole,
and write the results in README.md. Then update the CLEARANCE_* values in
printkit/p2s.py.

Run:  python models/tolerance-test/model.py
"""

from build123d import *  # noqa: F403

from printkit.build import export

# --- Parameters ----------------------------------------------------------------
NOMINAL = 10.0                                     # hole diameter, mm
CLEARANCES = [0.05, 0.10, 0.15, 0.20, 0.25, 0.30]  # gap per side, mm
PITCH = 16.0                                       # hole spacing
BLOCK_DEPTH = 26.0
BLOCK_HEIGHT = 8.0
PEG_HEIGHT = 14.0
CHAMFER = 0.5        # lead-in on hole and peg edges
TEXT_SIZE = 4.5
ENGRAVE = 0.6
FONT = "Arial"


def label(c: float) -> str:
    return f"{round(c * 100):02d}"


xs = [(i - (len(CLEARANCES) - 1) / 2) * PITCH for i in range(len(CLEARANCES))]
HOLE_Y = 4.0
TEXT_Y = -7.5

# --- Holes block ---------------------------------------------------------------
with BuildPart() as block:
    Box(len(CLEARANCES) * PITCH + 4, BLOCK_DEPTH, BLOCK_HEIGHT,
        align=(Align.CENTER, Align.CENTER, Align.MIN))
    fillet(block.edges().filter_by(Axis.Z), radius=3)
    with Locations(*[(x, HOLE_Y) for x in xs]):
        Hole(radius=NOMINAL / 2)
    chamfer(block.edges(Select.LAST).group_by(Axis.Z)[-1], length=CHAMFER)
    top = block.faces().sort_by(Axis.Z)[-1]
    with BuildSketch(top):
        for x, c in zip(xs, CLEARANCES):
            with Locations((x, TEXT_Y)):
                Text(label(c), font_size=TEXT_SIZE, font=FONT)
    extrude(amount=-ENGRAVE, mode=Mode.SUBTRACT)

# --- Pegs ----------------------------------------------------------------------
pegs = []
for x, c in zip(xs, CLEARANCES):
    d = NOMINAL - 2 * c
    with BuildPart() as peg:
        with Locations((x, -30)):
            Cylinder(radius=d / 2, height=PEG_HEIGHT, align=(Align.CENTER, Align.CENTER, Align.MIN))
        chamfer(peg.edges().group_by(Axis.Z)[-1], length=CHAMFER)
        with BuildSketch(peg.faces().sort_by(Axis.Z)[-1]):
            Text(label(c), font_size=TEXT_SIZE, font=FONT)
        extrude(amount=-ENGRAVE, mode=Mode.SUBTRACT)
    pegs.append(peg.part)

# --- Export --------------------------------------------------------------------
if __name__ == "__main__":
    export({"holes": block.part, "pegs": Compound(pegs)}, __file__)
