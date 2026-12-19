"""Create a new model folder from models/_template.

    python -m printkit.new phone-stand              # parametric model (model.py)
    python -m printkit.new benchy --downloaded      # downloaded files only, no model.py
"""

import argparse
import datetime as dt
import re
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MODELS = ROOT / "models"
TEMPLATE = MODELS / "_template"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("name", help="folder name, lowercase-with-dashes")
    parser.add_argument("--downloaded", action="store_true", help="no model.py; files go in src/")
    args = parser.parse_args()

    name = args.name.strip().lower().replace(" ", "-")
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]*", name):
        print("Use lowercase letters, digits and dashes, e.g. 'cable-clip'.", file=sys.stderr)
        return 1
    target = MODELS / name
    if target.exists():
        print(f"{target} already exists.", file=sys.stderr)
        return 1

    target.mkdir()
    (target / "src").mkdir()
    (target / "print").mkdir()
    for d in ("src", "print"):
        (target / d / ".gitkeep").touch()

    values = {
        "{{name}}": name,
        "{{title}}": name.replace("-", " ").capitalize(),
        "{{date}}": dt.date.today().isoformat(),
        "{{source}}": "downloaded (see src/)" if args.downloaded else "parametric, `model.py`",
    }
    files = ["README.md"] if args.downloaded else ["README.md", "model.py"]
    for f in files:
        text = (TEMPLATE / f).read_text(encoding="utf-8")
        for k, v in values.items():
            text = text.replace(k, v)
        (target / f).write_text(text, encoding="utf-8")

    print(f"Created {target.relative_to(ROOT)}")
    if not args.downloaded:
        print(f"Build it:  python models/{name}/model.py")
    else:
        print(f"Put the files in models/{name}/src/, then: python -m printkit.check models/{name}/src/*.stl")
    return 0


if __name__ == "__main__":
    sys.exit(main())
