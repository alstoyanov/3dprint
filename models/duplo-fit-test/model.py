"""Duplo fit test: five 2x2 bases with different grip, to find the right CLUTCH.

The number on top is the gap per side in hundredths of a mm (20 = 0.20 mm) between
the Duplo studs and the base's walls and tube. Smaller = tighter.

Run:  python models/duplo-fit-test/model.py
Writes out/duplo-fit-test.gcode.3mf, ready to print (Textured PEI, Bambu PLA Basic).
"""

from printkit import duplo
from printkit.build import export
from printkit.slice import slice_to_3mf

CLUTCHES = [0.00, 0.10, 0.20, 0.30, 0.40]

if __name__ == "__main__":
    parts = {
        f"clutch-{round(c * 100):02d}": duplo.base(2, 2, clutch=c, label=f"{round(c * 100):02d}")
        for c in CLUTCHES
    }
    reports = export(parts, __file__)
    out = reports[0].path.parent
    result = slice_to_3mf([r.path for r in reports], out / "duplo-fit-test.gcode.3mf")
    print(result)
