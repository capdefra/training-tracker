#!/usr/bin/env python3
"""Render the illustrated 3D studio form clips.

Each file is a silent WebM under public/form-demos/. The five filmed wger
clips (goblet squat, bench press, incline press, curl, hip thrust) are not
generated here.

    python3 scripts/form-demos.py
    python3 scripts/form-demos.py --only kettlebell-swing
    python3 scripts/form-demos.py --sheets /tmp/form-sheets
    python3 scripts/form-demos.py --stills /tmp/hero --only wall-sit
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

STUDIO = Path(__file__).resolve().parent / "form-studio"


def main() -> int:
    if not (STUDIO / "node_modules" / "three").exists():
        subprocess.check_call(["npm", "install", "--prefix", str(STUDIO)])
    return subprocess.call(["node", str(STUDIO / "render.mjs"), *sys.argv[1:]])


if __name__ == "__main__":
    raise SystemExit(main())
