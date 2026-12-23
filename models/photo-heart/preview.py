"""Assemble the photo heart virtually: check collisions and tipping, and draw it.

Run:  python models/photo-heart/preview.py
Writes out/preview.png: closed, open from the front, open from behind (the coloured
rectangles are the 35 x 45 mm pictures).
"""

from pathlib import Path

import numpy as np
import trimesh
from build123d import Box, Pos, export_stl
from PIL import Image, ImageDraw

import model as m

OUT = Path(__file__).resolve().parent / "out"
# Printed volume / solid volume (from the slicer's weights), for the tipping check.
FILL_STAND, FILL_HEART = 0.36, 0.43


def overlap(a, b) -> float:
    c = a & b
    return 0.0 if c is None else sum(s.volume for s in c.solids())


def to_mesh(part) -> trimesh.Trimesh:
    tmp = OUT / "_tmp.stl"
    export_stl(part, str(tmp), tolerance=0.03, angular_tolerance=0.15)
    mesh = trimesh.load(tmp, force="mesh")
    tmp.unlink()
    return mesh


def photos(lift=None):
    """The two pictures of one half in the heart's frame; lift given = front half."""
    out = []
    for side in (1, -1):
        p = Pos(side * (m.PHOTO_X + m.POCKET_W / 2), m.POCKET_Y + m.POCKET_H / 2,
                m.T - m.PHOTO_DEEP + 0.15) * Box(m.PHOTO_W, m.PHOTO_H, 0.3)
        out.append(p if lift is None else m.front_in_place(p, lift))
    return out


def draw(items, azim: float, elev: float, size=(760, 1000), centre=(0, 10, 105), scale=4.1) -> Image.Image:
    """Orthographic z-buffer render, 2x oversampled. items: (mesh, rgb)."""
    w, h = size[0] * 2, size[1] * 2
    a, e = np.radians(azim), np.radians(elev)
    fwd = np.array([-np.sin(a) * np.cos(e), np.cos(a) * np.cos(e), -np.sin(e)])  # azim 0 looks along +Y
    right = np.array([np.cos(a), np.sin(a), 0.0])
    up = np.cross(right, fwd)
    light = -fwd * 0.6 + up * 0.7 - right * 0.4
    light /= np.linalg.norm(light)
    img = np.full((h, w, 3), 245.0)
    depth = np.full((h, w), np.inf)
    s = scale * 2
    for mesh, rgb in items:
        v = mesh.vertices - np.array(centre)
        px, py, pz = w / 2 + v @ right * s, h / 2 - v @ up * s, v @ fwd
        for f, n in zip(mesh.faces, mesh.face_normals):
            if n @ fwd >= 0:
                continue
            x, y, z = px[f], py[f], pz[f]
            x0, x1 = max(int(x.min()), 0), min(int(x.max()) + 2, w)
            y0, y1 = max(int(y.min()), 0), min(int(y.max()) + 2, h)
            det = (y[1] - y[2]) * (x[0] - x[2]) + (x[2] - x[1]) * (y[0] - y[2])
            if x0 >= x1 or y0 >= y1 or abs(det) < 1e-9:
                continue
            gy, gx = np.mgrid[y0:y1, x0:x1] + 0.5
            l0 = ((y[1] - y[2]) * (gx - x[2]) + (x[2] - x[1]) * (gy - y[2])) / det
            l1 = ((y[2] - y[0]) * (gx - x[2]) + (x[0] - x[2]) * (gy - y[2])) / det
            l2 = 1 - l0 - l1
            zz = l0 * z[0] + l1 * z[1] + l2 * z[2]
            hit = (l0 >= 0) & (l1 >= 0) & (l2 >= 0) & (zz < depth[y0:y1, x0:x1])
            depth[y0:y1, x0:x1][hit] = zz[hit]
            img[y0:y1, x0:x1][hit] = np.array(rgb) * (0.35 + 0.65 * max(n @ light, 0))
    return Image.fromarray(img.clip(0, 255).astype("uint8")).resize(size, Image.LANCZOS)


if __name__ == "__main__":
    back, front, foot = m.heart_back(), m.heart_front(), m.stand()

    # Collisions, in the heart's frame. The faces touch, so lift the front by 0.05 mm.
    for name, lift in (("closed", 0.0), ("open", m.TRAVEL)):
        print(f"{name:7s} halves overlap    {overlap(back, m.front_in_place(front, lift, 0.05)):.3f} mm3")
    mid = overlap(back, m.front_in_place(front, m.TRAVEL / 2, m.RAIL_GAP))
    print(f"halfway, faces {m.RAIL_GAP} mm apart: bump presses into the groove floor by {mid:.2f} mm3 (wanted: > 0)")
    print(f"beyond open by 4 mm: {overlap(back, m.front_in_place(front, m.TRAVEL + 4, m.RAIL_GAP)):.2f} mm3")
    b = m.on_stand(back)
    print(f"stand / back overlap      {overlap(foot, b):.3f} mm3")
    for name, lift in (("closed", 0.0), ("open", m.TRAVEL)):
        f = m.on_stand(m.front_in_place(front, lift, 0.05))
        print(f"stand / front {name:7s}     {overlap(foot, f):.3f} mm3, lowest {f.bounding_box().min.Z - m.BASE_T:.1f} mm above the base")
        vols = [(p.volume * k, p.center()) for p, k in ((foot, FILL_STAND), (b, FILL_HEART), (f, FILL_HEART))]
        total = sum(v for v, _ in vols)
        cy, cz = (sum(v * getattr(c, ax) for v, c in vols) / total for ax in "YZ")
        lo, hi = m.BASE_BACK - m.BASE_D / 2, m.BASE_BACK + m.BASE_D / 2
        print(f"  centre of gravity {cz:.0f} mm high, {cy - lo:.0f} mm from the front edge, {hi - cy:.0f} mm from the "
              f"back edge -> tips at {np.degrees(np.arctan((cy - lo) / cz)):.0f} deg forward, "
              f"{np.degrees(np.arctan((hi - cy) / cz)):.0f} deg backward")

    red, pink, grey = (225, 45, 65), (250, 150, 165), (150, 150, 158)
    tints = [(90, 150, 220), (95, 185, 130), (240, 190, 70), (165, 120, 205)]

    def scene(lift):
        items = [(to_mesh(foot), grey), (to_mesh(b), pink),
                 (to_mesh(m.on_stand(m.front_in_place(front, lift))), red)]
        pics = [m.on_stand(p) for p in photos() + photos(lift)]
        return items + [(to_mesh(p), c) for p, c in zip(pics, tints)]

    closed, opened = scene(0.0), scene(m.TRAVEL)
    views = [("closed", closed, 28, 14), ("open, front", opened, 0, 6), ("open, front right", opened, 32, 14),
             ("open, back", opened, 180, 6), ("open, back left", opened, 212, 14)]
    sheet = Image.new("RGB", (len(views) * 640, 900), "white")
    for i, (title, items, az, el) in enumerate(views):
        im = draw(items, az, el, size=(640, 900), scale=3.8)
        ImageDraw.Draw(im).text((12, 10), title, fill=(40, 40, 40), font_size=26)
        sheet.paste(im, (i * 640, 0))
    sheet.save(OUT / "preview.png")
    print(OUT / "preview.png")
