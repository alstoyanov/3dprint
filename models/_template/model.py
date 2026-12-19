"""{{title}}

Run:  python models/{{name}}/model.py
Output goes to models/{{name}}/out/ (STL + STEP + preview PNG).
Units are millimetres. Z is up; the part should sit on Z=0 in its print orientation.
"""

from build123d import *  # noqa: F403

from printkit import p2s
from printkit.build import export

# --- Parameters ----------------------------------------------------------------
WIDTH = 40.0
DEPTH = 30.0
HEIGHT = 10.0
FILLET = 2.0
WALL = p2s.GOOD_WALL

# --- Geometry ------------------------------------------------------------------
with BuildPart() as part:
    Box(WIDTH, DEPTH, HEIGHT, align=(Align.CENTER, Align.CENTER, Align.MIN))
    fillet(part.edges().filter_by(Axis.Z), radius=FILLET)

# --- Export --------------------------------------------------------------------
if __name__ == "__main__":
    export({"{{name}}": part.part}, __file__)
