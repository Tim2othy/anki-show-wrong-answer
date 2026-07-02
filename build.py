"""Build the distributable .ankiaddon file.

Usage:  python build.py

Produces  dist/wrong_answer_color_compare.ankiaddon  — a zip whose files sit at
the archive root (as AnkiWeb / Anki require), without any parent folder.
"""

import pathlib
import zipfile

ROOT = pathlib.Path(__file__).parent
SRC = ROOT / "src" / "wrong_answer_color_compare"
DIST = ROOT / "dist"
OUT = DIST / "wrong_answer_color_compare.ankiaddon"

# Files bundled into the add-on (no __pycache__, no meta.json).
INCLUDE = ["__init__.py", "config.json", "config.md", "manifest.json"]


def main() -> None:
    DIST.mkdir(exist_ok=True)
    with zipfile.ZipFile(OUT, "w", zipfile.ZIP_DEFLATED) as z:
        for name in INCLUDE:
            path = SRC / name
            if not path.exists():
                raise SystemExit(f"Missing file: {path}")
            z.write(path, name)
    print(f"Built {OUT} ({OUT.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
