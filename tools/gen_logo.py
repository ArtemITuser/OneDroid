#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Validate the checked-in OneDroid launcher and web marks."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
required = [
    ROOT / "app/res/drawable/ic_launcher_foreground.xml",
    ROOT / "app/res/drawable/ic_launcher_monochrome.xml",
    ROOT / "assets/onedroid-logo.svg",
    ROOT / "assets/onedroid-boot.svg",
]
missing = [str(path.relative_to(ROOT)) for path in required if not path.is_file()]
if missing:
    raise SystemExit("Missing OneDroid brand assets: " + ", ".join(missing))
print("OneDroid brand assets are present.")
