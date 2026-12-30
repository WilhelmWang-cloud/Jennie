#!/usr/bin/env python3
"""Jennie desktop entry point, with no HTTP listener and no external browser."""

from __future__ import annotations

import sys
import tempfile
from pathlib import Path

from backend import config
from backend.native import APP_NAME, Bridge, SystemKeyStore, desktop_html, read_appearance


def run(smoke_test=False):
    import webview

    gui = "cocoa" if sys.platform == "darwin" else "edgechromium"
    localization = {"global.saveFile": "导出提示词"}
    if sys.platform == "darwin":
        from backend import macos
        localization = macos.LOCALIZATION

    bridge = Bridge()
    webview.settings["ALLOW_FILE_URLS"] = False
    webview.settings["ALLOW_DOWNLOADS"] = False
    webview.settings["DRAG_REGION_DIRECT_TARGET_ONLY"] = True
    window = webview.create_window(
        APP_NAME, html=desktop_html(), js_api=bridge,
        width=1200, height=800, min_size=(820, 600), resizable=True,
        easy_drag=False, text_select=True, zoomable=True, draggable=False,
        background_color="#001829" if read_appearance()["theme"] == "dark" else "#f7faff",
        hidden=smoke_test,
    )
    bridge._window = window
    if sys.platform == "darwin":
        window.events.before_show += macos.prepare_window
        window.events.before_load += lambda: macos.install_toolbar(bridge)
    else:
        def check_runtime(renderer):
            if renderer != "edgechromium":
                import ctypes
                ctypes.windll.user32.MessageBoxW(
                    0, "请安装 Microsoft Edge WebView2 Runtime 后重新打开 Jennie。", APP_NAME, 16
                )
                return False
        window.events.initialized += check_runtime

    passed = []

    def verify():
        import time
        try:
            for _ in range(80):
                if window.evaluate_js("document.documentElement.dataset.ready === 'true'"):
                    passed.append(True)
                    return
                time.sleep(0.1)
        finally:
            window.destroy()

    if smoke_test:
        window.events.loaded += verify
    webview.start(gui=gui, localization=localization, private_mode=True)
    if smoke_test and not passed:
        raise RuntimeError("桌面界面未能初始化。")


def main() -> None:
    if "--smoke-test" in sys.argv:
        class EmptyStore:
            def read(self):
                return ""

            def write(self, secret):
                raise AssertionError("Unexpected write during smoke test")

        with tempfile.TemporaryDirectory() as tmp:
            config.use_desktop(EmptyStore(), Path(tmp))
            run(smoke_test=True)
    else:
        config.use_desktop(SystemKeyStore())
        run()


if __name__ == "__main__":
    main()
