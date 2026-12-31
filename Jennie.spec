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
    "web/assets/wallpaper.png",
    "web/assets/app-icon.png",
]
datas = [(str(root / file), str(Path(file).parent)) for file in public_files]
import ssl as _ssl
_extra_ca = Path(_ssl.__file__).with_name("codex-rejected-cas.pem")
if _extra_ca.is_file():
    datas.append((str(_extra_ca), "."))
icon = str(root / "assets" / "Jennie.png")
hidden = []
exe_options = {}
excluded = ["tkinter", "playwright", "pytest", "PySide6", "PyQt6", "gi", "IPython", "numpy"]
if mac:
    excluded += ["backend.windows", "webview.platforms.winforms", "webview.platforms.edgechromium", "keyring.backends.Windows"]
else:
    from PyInstaller.building.icon import normalize_icon_type
    from PyInstaller.utils.win32 import versioninfo as vi

    excluded += ["backend.macos", "webview.platforms.cocoa", "keyring.backends.macOS"]
    hidden += ["webview.platforms.edgechromium", "webview.platforms.winforms",
               "clr", "keyring.backends.Windows", "win32ctypes.pywin32.win32cred"]
    icon = normalize_icon_type(icon, ("ico",), "ico", str(root / "build"))
    version_tuple = tuple(int(part) for part in VERSION.split(".")) + (0,)
    properties = {
        "CompanyName": "WilhelmWang-cloud",
        "FileDescription": "Jennie · AI 提示词编织器",
        "FileVersion": VERSION,
        "InternalName": APP_NAME,
        "OriginalFilename": APP_NAME + ".exe",
        "ProductName": APP_NAME,
        "ProductVersion": VERSION,
    }
    exe_options["version"] = vi.VSVersionInfo(
        ffi=vi.FixedFileInfo(filevers=version_tuple, prodvers=version_tuple),
        kids=[vi.StringFileInfo([vi.StringTable("040904B0", [
            vi.StringStruct(key, value) for key, value in properties.items()
        ])]), vi.VarFileInfo([vi.VarStruct("Translation", [1033, 1200])])],
    )
    exe_options["manifest"] = str(root / "scripts" / "windows.manifest")

a = Analysis(
    [str(root / "desktop.py")], pathex=[str(root)], binaries=[], datas=datas,
    hiddenimports=hidden, hookspath=[], hooksconfig={}, runtime_hooks=[], excludes=excluded,
    noarchive=False,
)
pyz = PYZ(a.pure)
exe = EXE(
    pyz, a.scripts, [], exclude_binaries=True, name=APP_NAME, console=False,
    bootloader_ignore_signals=False, debug=False, strip=False, upx=False, icon=icon,
    **exe_options,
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
