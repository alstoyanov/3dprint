"""Turn messy meshes (open shells, overlapping parts, holes) into one printable solid.

Sculpted, scanned and generated models are often many overlapping open shells.
Slicers guess at those and booleans fail. `solidify` rebuilds the model on a fine
voxel grid: mark the surface, fill every horizontal slice (an FDM printer only
ever sees slices), then extract a clean, closed surface.
"""

from __future__ import annotations

import numpy as np
import trimesh


def load_any(path, y_up: bool | None = None) -> trimesh.Trimesh:
    """Load STL/OBJ/3MF/GLB/GLTF/PLY as one mesh with Z up.

    glTF (.glb/.gltf) is Y-up by definition, so it is rotated unless y_up=False.
    """
    path = str(path)
    mesh = trimesh.load(path, force="mesh")
    if y_up is None:
        y_up = path.lower().endswith((".glb", ".gltf"))
    if y_up:
        mesh.apply_transform(trimesh.transformations.rotation_matrix(np.pi / 2, [1, 0, 0]))
    return mesh


def decimate(mesh: trimesh.Trimesh, faces: int) -> trimesh.Trimesh:
    if len(mesh.faces) <= faces:
        return mesh
    import fast_simplification

    v, f = fast_simplification.simplify(
        mesh.vertices.astype(np.float32), mesh.faces, target_reduction=1 - faces / len(mesh.faces)
    )
    return trimesh.Trimesh(v, f)


def scale_to_height(mesh: trimesh.Trimesh, height: float) -> trimesh.Trimesh:
    mesh = mesh.copy()
    mesh.apply_scale(height / mesh.extents[2])
    mesh.apply_translation([0, 0, -mesh.bounds[0][2]])
    return mesh


def solidify(mesh: trimesh.Trimesh, pitch: float = 0.1, close: int = 1, smooth: float = 0.6) -> trimesh.Trimesh:
    """Rebuild as a single watertight solid.

    pitch: voxel size in mm (0.1 is well below what a 0.4 mm nozzle resolves).
    close: voxels of dilate/erode to seal cracks up to ~2*close*pitch wide.
    smooth: Gaussian sigma in voxels to remove voxel stair-steps.
    """
    from scipy import ndimage
    from skimage import measure

    vox = mesh.voxelized(pitch, method="subdivide")
    pad = close + 3
    grid = np.pad(vox.matrix, pad)

    if close:
        grid = ndimage.binary_dilation(grid, iterations=close)
    for k in range(grid.shape[2]):  # fill each horizontal slice
        grid[:, :, k] = ndimage.binary_fill_holes(grid[:, :, k])
    grid = ndimage.binary_fill_holes(grid)  # and any closed 3D pockets
    if close:
        grid = ndimage.binary_erosion(grid, iterations=close)

    field = ndimage.gaussian_filter(grid.astype(np.float32), smooth) if smooth else grid.astype(np.float32)
    verts, faces, _, _ = measure.marching_cubes(field, 0.5)
    verts = trimesh.transform_points(verts - pad, vox.transform)
    out = trimesh.Trimesh(verts, faces, process=True)
    if out.volume < 0:
        out.invert()
    # Drop specks (stray fragments smaller than 1 mm³).
    parts = out.split(only_watertight=True)
    keep = [p for p in parts if p.volume > 1.0]
    return trimesh.util.concatenate(keep) if len(keep) != len(parts) else out


def cut_below(mesh: trimesh.Trimesh, z: float) -> trimesh.Trimesh:
    """Remove everything below Z=z (flat cut, capped), and drop the result to Z=0."""
    import manifold3d as mf

    m = to_manifold(mesh)
    lo, hi = mesh.bounds
    size = hi - lo + 20
    box = mf.Manifold.cube(size.tolist(), center=False).translate([lo[0] - 10, lo[1] - 10, z])
    out = from_manifold(m ^ box)
    out.apply_translation([0, 0, -out.bounds[0][2]])
    return out


def to_manifold(mesh: trimesh.Trimesh):
    import manifold3d as mf

    m = mf.Manifold(mf.Mesh(vert_properties=np.asarray(mesh.vertices, np.float32),
                             tri_verts=np.asarray(mesh.faces, np.uint32)))
    if m.status() != mf.Error.NoError:
        raise ValueError(f"Mesh is not a closed solid ({m.status()}); run solidify() first.")
    return m


def from_manifold(m) -> trimesh.Trimesh:
    mesh = m.to_mesh()
    return trimesh.Trimesh(np.asarray(mesh.vert_properties)[:, :3], np.asarray(mesh.tri_verts))


def simplify(mesh: trimesh.Trimesh, tolerance: float = 0.02) -> trimesh.Trimesh:
    """Reduce triangles of a closed solid, keeping it closed (unlike decimate)."""
    return from_manifold(to_manifold(mesh).simplify(tolerance))


def union(*meshes: trimesh.Trimesh) -> trimesh.Trimesh:
    result = to_manifold(meshes[0])
    for other in meshes[1:]:
        result = result + to_manifold(other)
    return from_manifold(result)
