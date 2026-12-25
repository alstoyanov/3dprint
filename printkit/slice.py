"""Slice STL files into a print-ready .gcode.3mf with the Bambu Studio CLI.

    python -m printkit.slice models/foo/out/foo.stl -o models/foo/print/foo.gcode.3mf
    python -m printkit.slice a.stl b.stl -o plate.gcode.3mf --supports

Copy the .gcode.3mf to the printer's storage and start it from the printer screen.

Bambu's system presets inherit from parent presets (e.g. "Bambu PLA Basic @BBL P2S"
-> "Bambu PLA Basic @base" -> "fdm_filament_pla" -> "fdm_filament_common"). The CLI
doesn't follow that chain when given a preset file, so plate temperatures fall back
to defaults. This module merges the chain into one file per preset first, then
checks that the temperatures in the G-code match the preset.
"""

from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

BAMBU_EXE = Path(r"C:\Program Files\Bambu Studio\bambu-studio.exe")
PROFILES = BAMBU_EXE.parent / "resources" / "profiles" / "BBL"

MACHINE = "Bambu Lab P2S 0.4 nozzle"
PROCESS = "0.20mm Standard @BBL P2S"
FILAMENT = "Bambu PLA Basic @BBL P2S"

# CLI plate name -> filament preset key holding that plate's bed temperature.
PLATES = {
    "Textured PEI Plate": "textured_plate_temp",
    "High Temp Plate": "hot_plate_temp",  # Smooth PEI
    "Cool Plate": "cool_plate_temp",
    "Engineering Plate": "eng_plate_temp",
}
PLATE = "Textured PEI Plate"


@lru_cache(maxsize=None)
def _index(kind: str) -> dict[str, Path]:
    """Preset name -> file, for one of machine/process/filament."""
    index = {}
    for f in (PROFILES / kind).glob("*.json"):
        try:
            name = json.loads(f.read_text(encoding="utf-8")).get("name")
        except (json.JSONDecodeError, UnicodeDecodeError):
            continue
        if name:
            index[name] = f
    return index


def resolve(kind: str, name: str) -> dict:
    """A system preset with its whole inheritance chain merged in."""
    index = _index(kind)
    if name not in index:
        close = [n for n in index if name.lower() in n.lower()][:10]
        raise KeyError(f"No {kind} preset named {name!r}. Similar: {close}")
    chain = []
    while name:
        data = json.loads(index[name].read_text(encoding="utf-8"))
        chain.append(data)
        name = data.get("inherits")
    merged: dict = {}
    for data in reversed(chain):  # root first, child overrides
        # "include" pulls in template presets (the P2S start/end G-code lives there).
        for inc in data.get("include", []):
            if inc not in index:
                raise KeyError(f"{data['name']!r} includes missing preset {inc!r}")
            inc_data = json.loads(index[inc].read_text(encoding="utf-8"))
            merged.update({k: v for k, v in inc_data.items() if k not in ("name", "instantiation", "inherits")})
        merged.update(data)
    merged.pop("inherits", None)
    merged.pop("include", None)
    merged["name"] = chain[0]["name"]
    return merged


@dataclass
class SliceResult:
    path: Path
    time: str
    weight_g: float
    nozzle_temp: int
    bed_temp: int
    plate: str
    supports: bool
    filament_changes: tuple = ()     # (z, filament number) found in the G-code

    def __str__(self) -> str:
        text = (
            f"{self.path.name}\n"
            f"  print time  {self.time}\n"
            f"  filament    {self.weight_g:.1f} g\n"
            f"  plate       {self.plate}, bed {self.bed_temp} C, nozzle {self.nozzle_temp} C\n"
            f"  supports    {'yes' if self.supports else 'no'}"
        )
        if self.filament_changes:
            text += "\n  AMS changes " + ", ".join(f"filament {n} from z {z:g}" for z, n in self.filament_changes)
        return text


def _header_value(gcode: str, key: str) -> str | None:
    m = re.search(rf"^; {re.escape(key)}\s*[=:]\s*(.+)$", gcode, re.MULTILINE)
    return m.group(1).strip() if m else None


def slice_to_3mf(
    stls: list[str | Path],
    out_3mf: str | Path,
    *,
    process: str = PROCESS,
    filament: str = FILAMENT,
    machine: str = MACHINE,
    plate: str = PLATE,
    supports: bool = False,
    process_overrides: dict | None = None,
    enforcers: list | None = None,
    blockers: list | None = None,
    colours: list[str] | None = None,
    colour_changes: list[tuple[float, int]] | None = None,
) -> SliceResult:
    """Slice STLs to a print-ready .gcode.3mf and verify it.

    enforcers / blockers: trimesh meshes in the first STL's coordinates. Support is
    forced where an enforcer overlaps an overhang and forbidden inside a blocker,
    like support painting in Bambu Studio. Only for a single STL.

    colours / colour_changes: AMS filament changes by layer, like "change filament" on
    the layer slider. colours lists one hex colour per filament (all use the `filament`
    preset); the print starts with filament 1, and each (z, n) switches to filament n
    from the layer whose top is at z. Only for a single STL. The G-code is checked for
    exactly these changes.
    """
    if not BAMBU_EXE.exists():
        raise FileNotFoundError(f"Bambu Studio not found at {BAMBU_EXE}")
    if plate not in PLATES:
        raise ValueError(f"plate must be one of {list(PLATES)}")
    out_3mf = Path(out_3mf).resolve()
    stls = [str(Path(s).resolve()) for s in stls]

    machine_cfg = resolve("machine", machine)
    process_cfg = resolve("process", process)
    filament_cfg = resolve("filament", filament)
    colours = colours or []
    colour_changes = sorted(colour_changes or [])
    if colour_changes and (len(colours) < 2 or any(not 1 <= n <= len(colours) for _, n in colour_changes)):
        raise ValueError("colour_changes need a colour for every filament number used")
    filament_cfgs = [dict(filament_cfg, filament_colour=[c]) for c in colours] or [filament_cfg]
    if supports:
        process_cfg.update({"enable_support": "1", "support_type": "tree(auto)"})
    process_cfg.update(process_overrides or {})

    with tempfile.TemporaryDirectory(prefix="bbslice_") as tmp:
        tmp = Path(tmp)
        files = {}
        for kind, cfg in (("machine", machine_cfg), ("process", process_cfg)):
            files[kind] = tmp / f"{kind}.json"
            files[kind].write_text(json.dumps(cfg, indent=2), encoding="utf-8")
        filament_files = []
        for i, cfg in enumerate(filament_cfgs, start=1):
            filament_files.append(tmp / f"filament{i}.json")
            filament_files[-1].write_text(json.dumps(cfg, indent=2), encoding="utf-8")

        common = [
            str(BAMBU_EXE),
            "--arrange", "1",
            "--orient", "0",
            "--curr-bed-type", plate,
            "--load-settings", f"{files['machine']};{files['process']}",
            "--load-filaments", ";".join(str(f) for f in filament_files),
            "--outputdir", str(tmp),
        ]
        inputs = stls
        if enforcers or blockers or colour_changes:
            import trimesh

            from .project3mf import colour_changes_xml, write_project

            if len(stls) != 1:
                raise ValueError("enforcers/blockers/colour_changes need exactly one STL")
            # Pass 1: let Bambu Studio write a project (no slicing) for its settings file.
            subprocess.run([*common, "--export-3mf", "settings.3mf", *stls],
                           capture_output=True, text=True, timeout=600, cwd=tmp)
            settings_3mf = tmp / "settings.3mf"
            if not settings_3mf.exists():
                raise RuntimeError("Bambu Studio did not export a project for its settings")
            with zipfile.ZipFile(settings_3mf) as z:
                project_settings = z.read("Metadata/project_settings.config")
            parts = [(Path(stls[0]).stem, trimesh.load(stls[0]), "normal_part")]
            parts += [(f"enforcer-{i}", m, "support_enforcer") for i, m in enumerate(enforcers or [])]
            parts += [(f"blocker-{i}", m, "support_blocker") for i, m in enumerate(blockers or [])]
            custom = colour_changes_xml([(z, n, colours[n - 1]) for z, n in colour_changes]) if colour_changes else None
            inputs = [str(write_project(tmp / "input.3mf", parts, project_settings, name=Path(stls[0]).stem,
                                        custom_gcode_per_layer=custom))]

        cmd = [*common, "--slice", "0", "--export-3mf", "plate.gcode.3mf", *inputs]
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=1800, cwd=tmp)
        result_file = tmp / "result.json"
        result = json.loads(result_file.read_text(encoding="utf-8")) if result_file.exists() else {}
        made = tmp / "plate.gcode.3mf"
        if proc.returncode != 0 or result.get("return_code", 1) != 0 or not made.exists():
            raise RuntimeError(
                f"Bambu Studio slicing failed (exit {proc.returncode}): "
                f"{result.get('error_string', '')} {proc.stderr[-2000:]}"
            )
        out_3mf.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(made), out_3mf)

    with zipfile.ZipFile(out_3mf) as z:
        gcode_name = next(n for n in z.namelist() if n.endswith(".gcode"))
        gcode = z.read(gcode_name).decode("utf-8", errors="replace")

    expected_bed = int(filament_cfg[PLATES[plate]][0])
    expected_nozzle = int(filament_cfg["nozzle_temperature_initial_layer"][0])
    # The printer's own start routine must be in the file, not a generic fallback.
    start_marker = next(
        (ln.strip() for ln in machine_cfg.get("machine_start_gcode", "").splitlines()
         if ln.strip().startswith(";====")), None
    )
    body = gcode.split("; EXECUTABLE_BLOCK_START", 1)[-1]  # skip the settings header
    # Temperatures in force when the first layer starts.
    before_first_layer = body.split("; CHANGE_LAYER", 1)[0]
    beds = re.findall(r"^\s*M1(?:40|90) S(\d+)", before_first_layer, re.MULTILINE)
    nozzles = re.findall(r"^\s*M10[49] S(\d+)", before_first_layer, re.MULTILINE)
    bed_temp = int(beds[-1]) if beds else -1
    nozzle_temp = int(nozzles[-1]) if nozzles else -1
    plate_in_file = _header_value(gcode, "curr_bed_type") or "?"

    problems = []
    if not start_marker or start_marker not in body:
        problems.append("printer start G-code missing (preset includes not applied)")
    if bed_temp != expected_bed:
        problems.append(f"bed {bed_temp} °C at first layer, preset says {expected_bed} °C")
    if nozzle_temp != expected_nozzle:
        problems.append(f"nozzle {nozzle_temp} °C at first layer, preset says {expected_nozzle} °C")
    if plate_in_file != plate:
        problems.append(f"plate in file is {plate_in_file!r}, wanted {plate!r}")
    if (_header_value(gcode, "printer_model") or "") != machine_cfg.get("printer_model", "Bambu Lab P2S"):
        problems.append(f"printer model is {_header_value(gcode, 'printer_model')!r}")
    # AMS changes actually in the G-code: T<n> commands after the start routine, with
    # the height of the layer they come before.
    changes, z = [], 0.0
    for line in gcode.split("; MACHINE_START_GCODE_END", 1)[-1].splitlines():
        if line.startswith("; Z_HEIGHT:"):
            z = float(line.split(":")[1])
        elif re.match(r"^T(\d{1,2})\s*$", line):
            n = int(line[1:]) + 1
            if not changes or changes[-1][1] != n:
                changes.append((z, n))
    found = [(round(cz, 2), n) for cz, n in changes if not (cz <= 0.2 + 1e-6 and n == 1)]
    wanted = [(round(cz, 2), n) for cz, n in colour_changes]
    if found != wanted:
        problems.append(f"filament changes in the G-code {found}, wanted {wanted}")
    if problems:
        raise RuntimeError("Sliced file failed checks: " + "; ".join(problems) + f" ({out_3mf})")

    weight = _header_value(gcode, "total filament weight [g]") or "0"
    return SliceResult(
        filament_changes=tuple(found),
        path=out_3mf,
        time=_header_value(gcode, "model printing time") or "?",
        weight_g=sum(float(w) for w in weight.split(",") if w.strip()),
        nozzle_temp=nozzle_temp,
        bed_temp=bed_temp,
        plate=plate_in_file,
        supports=supports,
    )


def supports_inside_footprint(gcode_3mf: str | Path, z_max: float, inset: float = 0.5) -> int:
    """Count support extrusions below z_max that lie inside the first layer's outline.

    Used to prove no supports were put inside a cavity that opens onto the plate
    (e.g. the underside of a Duplo base), where they could not be removed.
    """
    with zipfile.ZipFile(gcode_3mf) as z:
        gcode = z.read(next(n for n in z.namelist() if n.endswith(".gcode"))).decode("utf-8", "replace")
    gcode = gcode.split("; MACHINE_START_GCODE_END", 1)[-1]
    zc, feat, x, y = None, "", 0.0, 0.0
    first_layer, support = [], []
    for line in gcode.splitlines():
        if line.startswith("; Z_HEIGHT:"):
            zc = float(line.split(":")[1])
        elif line.startswith("; FEATURE:"):
            feat = line.split(":", 1)[1].strip()
        elif zc is not None and line.startswith(("G1 ", "G2 ", "G3 ")):
            mx, my, me = (re.search(rf"{a}(-?[\d.]+)", line) for a in "XYE")
            x = float(mx.group(1)) if mx else x
            y = float(my.group(1)) if my else y
            # Only real extrusion lines: XY movement with positive E (not re-primes).
            if (mx or my) and me and float(me.group(1)) > 0:
                if "Support" in feat and zc <= z_max:
                    support.append((x, y))
                elif feat == "Outer wall" and zc <= 0.25:
                    first_layer.append((x, y))
    if not first_layer:
        raise ValueError("No first-layer outer wall found")
    xs, ys = zip(*first_layer)
    x0, x1, y0, y1 = min(xs) + inset, max(xs) - inset, min(ys) + inset, max(ys) - inset
    return sum(1 for px, py in support if x0 < px < x1 and y0 < py < y1)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("stls", nargs="+", type=Path)
    parser.add_argument("-o", "--out", type=Path, required=True, help="output .gcode.3mf")
    parser.add_argument("--process", default=PROCESS)
    parser.add_argument("--filament", default=FILAMENT)
    parser.add_argument("--plate", default=PLATE, choices=list(PLATES))
    parser.add_argument("--supports", action="store_true", help="tree supports where needed")
    args = parser.parse_args()
    res = slice_to_3mf(args.stls, args.out, process=args.process, filament=args.filament,
                       plate=args.plate, supports=args.supports)
    print(res)
    return 0


if __name__ == "__main__":
    sys.exit(main())
