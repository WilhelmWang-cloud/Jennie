#!/usr/bin/env python3
"""Run on the target OS. Only regular public app assets are passed to PyInstaller."""

from __future__ import annotations

import argparse
import os
import platform
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from backend.native import APP_NAME, VERSION, desktop_html

DIST = ROOT / "dist"
OUTPUT = ROOT / "release"


def run(*command: str, timeout: int = 900) -> None:
    print("+", *command, flush=True)
    subprocess.run(command, cwd=ROOT, check=True, timeout=timeout)


def package_mac(bundle: Path) -> None:
    arch = {"arm64": "arm64", "x86_64": "x64"}[platform.machine()]
    out = OUTPUT / f"{APP_NAME}-{VERSION}-macOS-{arch}.dmg"
    with tempfile.TemporaryDirectory(dir=ROOT / "build") as tmp:
        stage = Path(tmp)
        run("ditto", str(bundle), str(stage / bundle.name))
        (stage / "Applications").symlink_to("/Applications")
        run("hdiutil", "create", "-ov", "-format", "UDZO", "-volname", APP_NAME,
            "-srcfolder", str(stage), str(out))
    run("hdiutil", "verify", str(out))


def package_windows(bundle: Path) -> None:
    if platform.machine().lower() not in {"amd64", "x86_64"}:
        raise SystemExit("The Windows installer currently targets x64.")
    label = f"{APP_NAME}-{VERSION}-Windows-x64"
    shutil.make_archive(str(OUTPUT / (label + "-portable")), "zip", root_dir=DIST, base_dir=bundle.name)
    from PyInstaller.building.icon import normalize_icon_type
    from backend.windows import APP_ID

    icon = normalize_icon_type(str(ROOT / "assets" / "Jennie.png"), ("ico",), "ico", str(ROOT / "build"))
    compiler = shutil.which("ISCC")
    if not compiler:
        for prefix in ("ProgramFiles(x86)", "ProgramFiles", "LOCALAPPDATA"):
            base = Path(os.environ.get(prefix, "."))
            if prefix == "LOCALAPPDATA":
                base /= "Programs"
            for name in ("Inno Setup 6", "Inno Setup 7"):
                if (base / name / "ISCC.exe").is_file():
                    compiler = str(base / name / "ISCC.exe")
                    break
            if compiler:
                break
    if not compiler:
        raise SystemExit("Install Inno Setup 6.7 or later to build the installer. The portable ZIP is ready.")
    run(compiler, f"/DAppVersion={VERSION}", f"/DOutputName={label}-Setup",
        f"/DAppIcon={icon}", f"/DAppUserModelID={APP_ID}", str(ROOT / "scripts" / "windows.iss"))


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--app-only", action="store_true", help="Build just the .app or Windows app folder.")
    parser.add_argument("--skip-smoke", action="store_true", help="For build hosts without a graphical session.")
    args = parser.parse_args()
    mac = sys.platform == "darwin"
    if not mac and sys.platform != "win32":
        raise SystemExit("Use a macOS or Windows host.")
    desktop_html()  # Also check the document size limit before doing an expensive build.
    OUTPUT.mkdir(exist_ok=True)
    os.environ.setdefault("PYINSTALLER_CONFIG_DIR", str(ROOT / "build" / "cache"))
    run(sys.executable, "-m", "PyInstaller", "--noconfirm", "--clean", "Jennie.spec")
    bundle = DIST / (APP_NAME + ".app" if mac else APP_NAME)
    if any(p.name.lower() in {"config.json", "history.json", "secrets.json", ".env", "appearance.json"} for p in bundle.rglob("*")):
        raise SystemExit("A private profile file was found in the build. Stopping.")
    if mac:
        run("codesign", "--verify", "--deep", "--strict", str(bundle))
    if not args.skip_smoke:
        binary = bundle / ("Contents/MacOS/" + APP_NAME if mac else APP_NAME + ".exe")
        run(str(binary), "--smoke-test", timeout=65)
    if not args.app_only:
        (package_mac if mac else package_windows)(bundle)


if __name__ == "__main__":
    main()
