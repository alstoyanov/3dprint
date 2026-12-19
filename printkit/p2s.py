"""Bambu Lab P2S printer limits and FDM design defaults.

Sources: Bambu Lab P2S FAQ / launch blog (see docs/printer-p2s.md).
Fit clearances are starting values for a 0.4 mm nozzle on PLA/PETG;
replace them with your own numbers after printing models/tolerance-test.
"""

# --- Printer -----------------------------------------------------------------
BUILD_X = 256.0  # mm
BUILD_Y = 256.0  # mm
BUILD_Z = 256.0  # mm
# Keep parts a little inside the plate edge so the slicer never complains.
PLATE_MARGIN = 3.0  # mm

NOZZLE = 0.4          # mm, stock hardened-steel nozzle
MAX_NOZZLE_TEMP = 300  # °C
MAX_BED_TEMP = 110     # °C
# The chamber is enclosed but not actively heated.

# --- Layers ------------------------------------------------------------------
LAYER_HEIGHT = 0.20        # mm, Bambu "0.20mm Standard"
FIRST_LAYER_HEIGHT = 0.20  # mm
LINE_WIDTH = 0.42          # mm, typical outer wall width for a 0.4 nozzle

# --- Design rules (0.4 nozzle) -----------------------------------------------
MIN_WALL = 2 * LINE_WIDTH     # thinnest wall that prints solid (~0.84 mm)
GOOD_WALL = 4 * LINE_WIDTH    # sturdy wall (~1.7 mm)
MIN_FEATURE = NOZZLE          # anything thinner disappears
MAX_OVERHANG_DEG = 45         # from vertical, without supports
MAX_BRIDGE = 20.0             # mm, unsupported bridge that prints cleanly
MIN_EMBOSS_TEXT = 4.0         # mm cap height for raised/engraved text

# --- Fit clearances (gap per side, mm) ---------------------------------------
# Calibrate with models/tolerance-test and update these.
CLEARANCE_PRESS = 0.10   # press fit, needs force
CLEARANCE_SNUG = 0.15    # stays put, removable by hand
CLEARANCE_SLIDE = 0.25   # slides/rotates freely
CLEARANCE_LOOSE = 0.40   # loose, print-in-place hinges
HOLE_COMPENSATION = 0.10  # vertical holes print undersize; add to radius

# --- Materials: density in g/cm³, for weight estimates ------------------------
DENSITY = {
    "PLA": 1.24,
    "PETG": 1.27,
    "ABS": 1.04,
    "ASA": 1.07,
    "TPU": 1.21,
    "PA": 1.14,
    "PC": 1.20,
}


def fits_on_plate(size_x: float, size_y: float, size_z: float) -> bool:
    """True if a bounding box fits the build volume (in either XY rotation)."""
    usable_x = BUILD_X - 2 * PLATE_MARGIN
    usable_y = BUILD_Y - 2 * PLATE_MARGIN
    flat = (size_x <= usable_x and size_y <= usable_y) or (
        size_y <= usable_x and size_x <= usable_y
    )
    return flat and size_z <= BUILD_Z
