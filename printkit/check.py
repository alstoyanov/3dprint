"""Check and render mesh files, e.g. models downloaded from MakerWorld.

    python -m printkit.check models/foo/src/thing.stl [more files...] [--no-render]
"""

import argparse
import sys
from pathlib import Path

from . import mesh


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("files", nargs="+", type=Path)
    parser.add_argument("--no-render", action="store_true", help="skip the preview PNG")
    parser.add_argument("--out", type=Path, help="folder for preview PNGs (default: next to each file)")
    args = parser.parse_args()

    failed = False
    for f in args.files:
        try:
            print(mesh.check(f))
            if not args.no_render:
                png = (args.out / f.with_suffix(".png").name) if args.out else None
                if png:
                    args.out.mkdir(parents=True, exist_ok=True)
                print(f"  preview     {mesh.render(f, png)}")
        except Exception as e:  # keep going through the other files
            print(f"{f}: ERROR {e}", file=sys.stderr)
            failed = True
        print()
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
