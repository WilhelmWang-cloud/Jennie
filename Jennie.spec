# -*- mode: python ; coding: utf-8 -*-
"""Build one self-contained native Jennie bundle on its target operating system."""

import sys
from pathlib import Path

root = Path(SPECPATH)
sys.path.insert(0, str(root))
from backend.native import APP_NAME, VERSION

mac = sys.platform == "darwin"
if not (mac or sys.platform == "win32"):
    raise SystemExit("Run this build on macOS or Windows.")
# No recursive copy of the project directory. Local profiles and .env are never inputs.
public_files = [
    "web/index.html", "web/styles.css", "web/app.js",
    "web/assets/geo-light.jpg", "web/assets/geo-dark.jpg",
    "web/assets/app-icon.png",
]
datas = [(str(root / file), str(Path(file).parent)) for file in public_files]
icon = str(root / "assets" / "Jennie.png")
excluded = ["tkinter", "playwright", "pytest", "PySide6", "PyQt6", "gi", "IPython", "numpy"]
if mac:
    excluded += ["webview.platforms.winforms", "webview.platforms.edgechromium", "keyring.backends.Windows"]
else:
    excluded += ["backend.macos", "webview.platforms.cocoa", "keyring.backends.macOS"]

a = Analysis(
    [str(root / "desktop.py")], pathex=[str(root)], binaries=[], datas=datas,
    hiddenimports=[], hookspath=[], hooksconfig={}, runtime_hooks=[], excludes=excluded,
    noarchive=False,
)
pyz = PYZ(a.pure)
exe = EXE(
    pyz, a.scripts, [], exclude_binaries=True, name=APP_NAME, console=False,
    bootloader_ignore_signals=False, debug=False, strip=False, upx=False, icon=icon,
)
app_dir = COLLECT(exe, a.binaries, a.datas, strip=False, upx=False, name=APP_NAME)
if mac:
    app = BUNDLE(
        app_dir, name=APP_NAME + ".app", icon=icon,
        bundle_identifier="io.github.wilhelmwang-cloud.jennie",
        version=VERSION, info_plist={
            "CFBundleShortVersionString": VERSION, "CFBundleDisplayName": APP_NAME,
            "CFBundleDevelopmentRegion": "zh_CN", "CFBundleLocalizations": ["zh_CN", "en"],
            "LSMinimumSystemVersion": "13.0", "LSApplicationCategoryType": "public.app-category.productivity",
            "NSHighResolutionCapable": True, "NSRequiresAquaSystemAppearance": False,
        }
    )
