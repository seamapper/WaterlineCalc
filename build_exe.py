"""Build a windowed Windows EXE for the PyQt app using PyInstaller.

Output name format:
    MAC_Waterline_<APP_VERSION>.exe
"""

from __future__ import annotations

import ast
import re
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parent
APP_FILE = ROOT / "qt_app.py"
ICON_FILE = ROOT / "media" / "mac.ico"


def read_app_version(app_file: Path) -> str:
    """Extract APP_VERSION from qt_app.py without importing GUI modules."""
    source = app_file.read_text(encoding="utf-8")
    module = ast.parse(source, filename=str(app_file))
    for node in module.body:
        if isinstance(node, ast.Assign):
            for target in node.targets:
                if isinstance(target, ast.Name) and target.id == "APP_VERSION":
                    if isinstance(node.value, ast.Constant) and isinstance(
                        node.value.value, str
                    ):
                        return node.value.value
    raise RuntimeError("Could not find APP_VERSION in qt_app.py")


def sanitize_for_filename(value: str) -> str:
    """Keep filename Windows-safe while preserving readable version text."""
    cleaned = re.sub(r'[<>:"/\\|?*]', "_", value.strip())
    return cleaned.replace(" ", "_")


def main() -> int:
    if not APP_FILE.exists():
        print(f"Missing app file: {APP_FILE}", file=sys.stderr)
        return 1

    if not ICON_FILE.exists():
        print(
            f"Missing icon file: {ICON_FILE}\n"
            "Expected icon path: .\\media\\mac.ico",
            file=sys.stderr,
        )
        return 1

    version = read_app_version(APP_FILE)
    exe_name = f"MAC_Waterline_{sanitize_for_filename(version)}"

    cmd = [
        sys.executable,
        "-m",
        "PyInstaller",
        "--noconfirm",
        "--clean",
        "--onefile",
        "--windowed",
        "--name",
        exe_name,
        "--icon",
        str(ICON_FILE),
        str(APP_FILE),
    ]

    print(f"Building EXE: {exe_name}.exe")
    print(" ".join(cmd))
    result = subprocess.run(cmd, cwd=ROOT, check=False)
    if result.returncode != 0:
        return result.returncode

    dist_file = ROOT / "dist" / f"{exe_name}.exe"
    if dist_file.exists():
        print(f"Built: {dist_file}")
    else:
        print("Build finished but EXE not found in expected dist path.", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
