"""Write a Bambu Studio project .3mf: one object made of a model plus modifier parts.

Lets code do what support painting does in the GUI: a `support_enforcer` part forces
support wherever it overlaps an overhang, a `support_blocker` part forbids it.
All meshes are given in the same (model) coordinates.
"""

from __future__ import annotations

import uuid
import zipfile
from pathlib import Path

import numpy as np
import trimesh

SUBTYPES = ("normal_part", "support_enforcer", "support_blocker", "modifier_part")

_NS = (
    'xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02" '
    'xmlns:BambuStudio="http://schemas.bambulab.com/package/2021" '
    'xmlns:p="http://schemas.microsoft.com/3dmanufacturing/production/2015/06" requiredextensions="p"'
)


def _mesh_xml(obj_id: int, mesh: trimesh.Trimesh) -> str:
    v = np.asarray(mesh.vertices, dtype=np.float64)
    f = np.asarray(mesh.faces, dtype=np.int64)
    verts = "\n".join(f'     <vertex x="{x:.6g}" y="{y:.6g}" z="{z:.6g}"/>' for x, y, z in v)
    tris = "\n".join(f'     <triangle v1="{a}" v2="{b}" v3="{c}"/>' for a, b, c in f)
    return (
        f'  <object id="{obj_id}" p:UUID="{uuid.uuid4()}" type="model">\n   <mesh>\n    <vertices>\n'
        f"{verts}\n    </vertices>\n    <triangles>\n{tris}\n    </triangles>\n   </mesh>\n  </object>\n"
    )


def write_project(
    path: str | Path,
    parts: list[tuple[str, trimesh.Trimesh, str]],
    project_settings: bytes,
    name: str = "model",
    custom_gcode_per_layer: str | None = None,
) -> Path:
    """parts: (name, mesh, subtype). The first part must be a normal_part.

    project_settings: a Metadata/project_settings.config from a Bambu Studio export.
    Bambu Studio crashes loading a project 3mf without one, and the file has many
    more keys than the presets, so take it from Bambu rather than building it.
    custom_gcode_per_layer: Metadata/custom_gcode_per_layer.xml (filament changes at
    layer heights, as the GUI's layer slider makes them); see colour_changes_xml().
    """
    if not parts or parts[0][2] != "normal_part":
        raise ValueError("First part must be the model itself (normal_part)")
    for _, _, sub in parts:
        if sub not in SUBTYPES:
            raise ValueError(f"Unknown subtype {sub!r}")
    path = Path(path)
    top_id = len(parts) + 1
    identity = "1 0 0 0 1 0 0 0 1 0 0 0"

    objects = "".join(_mesh_xml(i, m) for i, (_, m, _) in enumerate(parts, start=1))
    sub_model = (
        f'<?xml version="1.0" encoding="UTF-8"?>\n<model unit="millimeter" xml:lang="en-US" {_NS}>\n'
        f' <metadata name="BambuStudio:3mfVersion">1</metadata>\n <resources>\n{objects} </resources>\n <build/>\n</model>\n'
    )
    components = "".join(
        f'    <component p:path="/3D/Objects/object_1.model" objectid="{i}" p:UUID="{uuid.uuid4()}" transform="{identity}"/>\n'
        for i in range(1, len(parts) + 1)
    )
    main_model = (
        f'<?xml version="1.0" encoding="UTF-8"?>\n<model unit="millimeter" xml:lang="en-US" {_NS}>\n'
        f' <metadata name="Application">BambuStudio-02.00.00.00</metadata>\n'
        f' <metadata name="BambuStudio:3mfVersion">1</metadata>\n <resources>\n'
        f'  <object id="{top_id}" p:UUID="{uuid.uuid4()}" type="model">\n   <components>\n{components}   </components>\n  </object>\n'
        f' </resources>\n <build p:UUID="{uuid.uuid4()}">\n'
        f'  <item objectid="{top_id}" p:UUID="{uuid.uuid4()}" transform="1 0 0 0 1 0 0 0 1 128 128 0" printable="1"/>\n'
        f" </build>\n</model>\n"
    )
    part_cfg = "".join(
        f'    <part id="{i}" subtype="{sub}">\n      <metadata key="name" value="{pname}"/>\n'
        f'      <metadata key="matrix" value="1 0 0 0 0 1 0 0 0 0 1 0 0 0 0 1"/>\n    </part>\n'
        for i, (pname, _, sub) in enumerate(parts, start=1)
    )
    settings = (
        '<?xml version="1.0" encoding="UTF-8"?>\n<config>\n'
        f'  <object id="{top_id}">\n    <metadata key="name" value="{name}"/>\n'
        f'    <metadata key="extruder" value="1"/>\n{part_cfg}  </object>\n'
        '  <plate>\n    <metadata key="plater_id" value="1"/>\n    <metadata key="locked" value="false"/>\n'
        f'    <model_instance>\n      <metadata key="object_id" value="{top_id}"/>\n'
        '      <metadata key="instance_id" value="0"/>\n    </model_instance>\n  </plate>\n</config>\n'
    )
    content_types = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">\n'
        ' <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>\n'
        ' <Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/>\n'
        "</Types>\n"
    )
    rels = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">\n'
        ' <Relationship Target="/3D/3dmodel.model" Id="rel-1" '
        'Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/>\n</Relationships>\n'
    )
    model_rels = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">\n'
        ' <Relationship Target="/3D/Objects/object_1.model" Id="rel-1" '
        'Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/>\n</Relationships>\n'
    )
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", content_types)
        z.writestr("_rels/.rels", rels)
        z.writestr("3D/3dmodel.model", main_model)
        z.writestr("3D/_rels/3dmodel.model.rels", model_rels)
        z.writestr("3D/Objects/object_1.model", sub_model)
        z.writestr("Metadata/model_settings.config", settings)
        z.writestr("Metadata/project_settings.config", project_settings)
        if custom_gcode_per_layer:
            z.writestr("Metadata/custom_gcode_per_layer.xml", custom_gcode_per_layer)
    return path


def colour_changes_xml(changes: list[tuple[float, int, str]]) -> str:
    """Filament changes for plate 1: (layer top z in mm, filament number from 1, colour).

    Written the way Bambu Studio stores a "change filament" on the layer slider with an
    AMS: a tool change (type 2) in MultiAsSingle mode, applied from the layer whose top
    is at z.
    """
    layers = "".join(
        f'<layer top_z="{z:g}" type="2" extruder="{n}" color="{colour}" extra="" gcode="tool_change"/>\n'
        for z, n, colour in sorted(changes)
    )
    return (
        '<?xml version="1.0" encoding="utf-8"?>\n<custom_gcodes_per_layer>\n<plate>\n'
        f'<plate_info id="1"/>\n{layers}<mode value="MultiAsSingle"/>\n</plate>\n</custom_gcodes_per_layer>\n'
    )
