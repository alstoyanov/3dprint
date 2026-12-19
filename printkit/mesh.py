"""Mesh checks and preview renders for any STL/3MF/OBJ, ours or downloaded."""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import trimesh

from . import p2s

# Faces facing down more steeply than this need support (unless on the plate).
_OVERHANG_NZ = -math.sin(math.radians(p2s.MAX_OVERHANG_DEG))


@dataclass
class Report:
    path: Path
    triangles: int
    size: tuple[float, float, float]
    min_z: float
    bodies: int
    watertight: bool
    volume_cm3: float
    overhang_mm2: float
    warnings: list[str] = field(default_factory=list)

    def weight_g(self, material: str = "PLA") -> float:
        return self.volume_cm3 * p2s.DENSITY[material]

    def __str__(self) -> str:
        x, y, z = self.size
        lines = [
            f"{self.path.name}",
            f"  size        {x:.1f} x {y:.1f} x {z:.1f} mm  (X x Y x Z)",
            f"  fits P2S    {'yes' if p2s.fits_on_plate(x, y, z) else 'NO'}",
            f"  triangles   {self.triangles:,}   bodies {self.bodies}",
            f"  watertight  {'yes' if self.watertight else 'NO'}",
            f"  volume      {self.volume_cm3:.1f} cm3  "
            f"(solid PLA {self.weight_g('PLA'):.0f} g, PETG {self.weight_g('PETG'):.0f} g; "
            f"real prints with infill weigh less)",
            f"  overhang    {self.overhang_mm2:.0f} mm2 steeper than "
            f"{p2s.MAX_OVERHANG_DEG} deg (not on plate)",
        ]
        lines += [f"  WARNING: {w}" for w in self.warnings]
        return "\n".join(lines)


def load(path: str | Path) -> trimesh.Trimesh:
    mesh = trimesh.load(str(path), force="mesh")
    if not isinstance(mesh, trimesh.Trimesh) or mesh.is_empty:
        raise ValueError(f"No mesh found in {path}")
    return mesh


def check(path: str | Path) -> Report:
    path = Path(path)
    mesh = load(path)
    lo, hi = mesh.bounds
    size = tuple(float(v) for v in hi - lo)

    # Overhang area: down-facing triangles that are not resting on the plate.
    normals_z = mesh.face_normals[:, 2]
    face_min_z = mesh.triangles[:, :, 2].min(axis=1)
    steep = (normals_z < _OVERHANG_NZ) & (face_min_z > lo[2] + 0.05)
    overhang = float(mesh.area_faces[steep].sum())

    bodies = len(mesh.split(only_watertight=False))
    volume = abs(float(mesh.volume)) / 1000.0 if mesh.is_volume else 0.0

    warnings = []
    if not p2s.fits_on_plate(*size):
        warnings.append("does not fit the 256 mm build volume - split or scale it")
    if not mesh.is_watertight:
        warnings.append("mesh has holes; volume is unreliable, the slicer may need to repair it")
    if abs(lo[2]) > 0.01:
        warnings.append(f"lowest point is at Z={lo[2]:.2f}, not 0 (Bambu Studio drops it to the plate)")
    if bodies > 1:
        warnings.append(f"{bodies} separate bodies - intended?")
    if overhang > 1.0:
        warnings.append("has overhangs - enable supports or reorient")

    return Report(
        path=path,
        triangles=len(mesh.faces),
        size=size,
        min_z=float(lo[2]),
        bodies=bodies,
        watertight=bool(mesh.is_watertight),
        volume_cm3=volume,
        overhang_mm2=overhang,
        warnings=warnings,
    )


_VIEWS = [  # (title, elevation, azimuth)
    ("iso", 28, -55),
    ("front (-Y)", 0, -90),
    ("right (+X)", 0, 0),
    ("top", 90, -90),
    ("back iso", 28, 125),
    ("bottom", -90, -90),
]
_MAX_RENDER_FACES = 60_000


def render(path: str | Path, out_png: str | Path | None = None, highlight_overhangs: bool = True) -> Path:
    """Save a 6-view preview PNG. Overhangs that need support are drawn red."""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from mpl_toolkits.mplot3d.art3d import Poly3DCollection

    path = Path(path)
    out_png = Path(out_png) if out_png else path.with_suffix(".png")
    mesh = load(path)

    if len(mesh.faces) > _MAX_RENDER_FACES:
        try:
            mesh = mesh.simplify_quadric_decimation(face_count=_MAX_RENDER_FACES)
        except Exception:
            pass  # render at full resolution; slower but fine

    lo, hi = mesh.bounds
    extent = np.maximum(hi - lo, 1e-3)
    # Matplotlib depth-sorts whole triangles, so long thin CAD triangles draw
    # through each other. Splitting big ones keeps the sort mostly right.
    if len(mesh.faces) < _MAX_RENDER_FACES:
        try:
            v, f = trimesh.remesh.subdivide_to_size(
                mesh.vertices, mesh.faces, max_edge=float(extent.max()) / 20, max_iter=6
            )
            if len(f) <= 2 * _MAX_RENDER_FACES:
                mesh = trimesh.Trimesh(v, f, process=False)
        except Exception:
            pass

    tris = mesh.triangles
    normals = mesh.face_normals
    center = (lo + hi) / 2
    # A little padding, with axes scaled to the part so it fills each panel.
    half = extent / 2 * 1.08

    light = np.array([0.4, -0.6, 0.7])
    light /= np.linalg.norm(light)
    shade = 0.35 + 0.65 * np.clip(normals @ light, 0, 1)
    base = np.array([0.30, 0.55, 0.85])
    colors = np.outer(shade, base)
    if highlight_overhangs:
        face_min_z = tris[:, :, 2].min(axis=1)
        steep = (normals[:, 2] < _OVERHANG_NZ) & (face_min_z > lo[2] + 0.05)
        colors[steep] = np.outer(0.6 + 0.4 * shade[steep], [0.9, 0.25, 0.2])
    colors = np.clip(colors, 0, 1)

    fig = plt.figure(figsize=(16, 10))
    x, y, z = hi - lo
    fig.suptitle(f"{path.name}   {x:.1f} x {y:.1f} x {z:.1f} mm   (red = overhang > {p2s.MAX_OVERHANG_DEG}°)")
    for i, (title, elev, azim) in enumerate(_VIEWS, start=1):
        ax = fig.add_subplot(2, 3, i, projection="3d")
        ax.add_collection3d(Poly3DCollection(tris, facecolors=colors, edgecolors="none"))
        for set_lim, c, h in zip((ax.set_xlim, ax.set_ylim, ax.set_zlim), center, half):
            set_lim(c - h, c + h)
        ax.set_box_aspect(tuple(half), zoom=1.15)
        ax.view_init(elev=elev, azim=azim)
        ax.set_title(title)
        ax.set_xlabel("X")
        ax.set_ylabel("Y")
        ax.set_zlabel("Z")
        ax.tick_params(labelsize=7)
    fig.tight_layout()
    fig.savefig(out_png, dpi=100)
    plt.close(fig)
    return out_png
