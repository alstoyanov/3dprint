"""Export build123d parts to a model's out/ folder, then check and render them.

Usage at the end of a model.py:

    from printkit.build import export
    export({"body": body, "lid": lid}, __file__)
"""

from __future__ import annotations

from pathlib import Path

from . import mesh


def export(parts, model_file: str, step: bool = True, render: bool = True,
           subdir: str = "") -> list[mesh.Report]:
    """Write each part as out/<name>.stl (+ .step) and print a check report.

    parts: a single build123d Part/Compound or trimesh.Trimesh, or a dict of name -> part.
    model_file: pass __file__ from the model script.
    subdir: put the files in out/<subdir>/ instead, to keep a big model's out/ tidy.
    """
    from build123d import export_step, export_stl

    model_dir = Path(model_file).resolve().parent
    out_dir = model_dir / "out" / subdir
    out_dir.mkdir(parents=True, exist_ok=True)

    if not isinstance(parts, dict):
        parts = {model_dir.name: parts}

    import trimesh

    reports = []
    for name, part in parts.items():
        stl = out_dir / f"{name}.stl"
        if isinstance(part, trimesh.Trimesh):  # mesh-based model, no STEP possible
            part.export(stl)
        else:
            # Fine tessellation so curves come out smooth in the slicer.
            export_stl(part, str(stl), tolerance=0.01, angular_tolerance=0.1)
            if step:
                export_step(part, str(out_dir / f"{name}.step"))
        report = mesh.check(stl)
        reports.append(report)
        print(report)
        if render:
            png = mesh.render(stl, out_dir / f"{name}.png")
            print(f"  preview     {png.relative_to(model_dir)}")
        print()
    print(f"Open in Bambu Studio: {out_dir}")
    return reports
