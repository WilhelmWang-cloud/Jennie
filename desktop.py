#!/usr/bin/env python3
"""Jennie desktop entry point, with no HTTP listener and no external browser."""

from __future__ import annotations

import os
import sys
import tempfile
import time
from pathlib import Path

from backend import config
from backend.native import APP_NAME, Bridge, LocalKeyStore, SystemKeyStore, default_key_store, desktop_html, read_appearance


def _smoke_flow(window, bridge) -> None:
    """Exercise both directions of the native bridge without calling a model."""
    from backend.storage import list_history

    def expect(expression, exit_code):
        for _ in range(100):
            if window.evaluate_js(expression):
                return
            time.sleep(0.1)
        if not window.evaluate_js("!!document.getElementById('input-raw-task')"):
            raise SystemExit(10)  # Navigation did not load the bundled HTML.
        if not window.evaluate_js("!!window.pywebview?.api?.request"):
            raise SystemExit(11)  # Native bridge not installed.
        if window.evaluate_js("document.documentElement.dataset.ready === 'error'"):
            raise SystemExit(12)  # Settings/bootstrap error.
        if not window.evaluate_js("!!document.querySelector('[data-example]')"):
            raise SystemExit(13)  # Script did not execute.
        raise SystemExit(exit_code)

    if sys.platform == "win32" and not bridge._hwnd:
        raise SystemExit(3)
    expect("document.documentElement.dataset.ready === 'true'", 4)
    window.evaluate_js("""
        document.getElementById('input-raw-task').value = '跨平台自检';
        document.getElementById('btn-analyze').click();
    """)
    expect("!document.getElementById('stage-2').hidden && !document.querySelector('dialog[open]')", 5)
    window.evaluate_js("document.getElementById('btn-generate').click()")
    expect("""!document.getElementById('stage-3').hidden &&
        document.getElementById('prompt-view-raw').value === 'Jennie smoke test'""", 6)
    if len(list_history()) != 1 or list_history()[0]["raw_task_preview"] != "跨平台自检":
        raise SystemExit(7)
    if sys.platform == "win32" and os.environ.get("RUNNER_ENVIRONMENT") == "github-hosted":
        # Check the packaged credential provider and STA clipboard on disposable
        # runners only. Never touch the Jennie account or the user's clipboard.
        import uuid
        from backend.windows import on_ui_thread
        from System.Threading import ApartmentState, Thread

        if not on_ui_thread(window, lambda: Thread.CurrentThread.GetApartmentState() == ApartmentState.STA):
            raise SystemExit(14)
        if not bridge.copy_text("Jennie 剪贴板自检"):
            raise SystemExit(15)
        store = SystemKeyStore("Jennie-build-" + uuid.uuid4().hex)
        try:
            store.write("offline-test")
            if store.read() != "offline-test":
                raise SystemExit(16)
        finally:
            store.write("")
        if store.read():
            raise SystemExit(17)


def run(smoke_test=False):
    if sys.platform == "win32":
        from backend import windows
        windows.prepare_process(smoke_test)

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
        background_color="#0e1520" if read_appearance()["theme"] == "dark" else "#f4f6fa",
        hidden=smoke_test and sys.platform == "darwin",
    )
    bridge._window = window
    if sys.platform == "darwin":
        window.events.before_show += macos.prepare_window
        window.events.before_load += lambda: macos.install_toolbar(bridge)
    elif sys.platform == "win32":
        def check_runtime(renderer):
            if renderer != "edgechromium":
                windows.runtime_error(smoke_test)
                return False

        window.events.initialized += check_runtime
        window.events.before_show += lambda: windows.prepare_window(window, bridge, smoke_test)

    failure = 8

    def verify():
        nonlocal failure
        try:
            _smoke_flow(window, bridge)
            failure = 0
        except SystemExit as exc:
            failure = exc.code
        finally:
            window.destroy()

    if smoke_test:
        bridge._service.gemini_generate_fn = lambda **kwargs: {
            "data": {"questions": [{"question": "验证什么？", "type": "text"}],
                     "codex_prompt_markdown": "Jennie smoke test"},
            "model": "offline-test", "usage": {},
        }
        window.events.loaded += verify
    webview.start(gui=gui, localization=localization, private_mode=True)
    if smoke_test and failure:
        raise SystemExit(failure)


def main() -> None:
    if "--smoke-test" in sys.argv:
        class EmptyStore:
            def read(self):
                return ""

            def write(self, secret):
                raise AssertionError("Unexpected credential write during smoke test")

        # Ignore inherited settings and never use a person's actual key or history.
        for name in list(os.environ):
            if name.startswith(("AI_", "GEMINI_", "ANTHROPIC_", "OPENAI_")):
                del os.environ[name]
        with tempfile.TemporaryDirectory() as tmp:
            from backend.ai_client import _build_opener
            _build_opener("", "https://example.com")  # Catch broken frozen SSL/CA bundling offline.
            if sys.platform == "darwin":
                # Verify macOS default store stays entirely off macOS Login Keychain.
                import stat
                store = default_key_store()
                if not isinstance(store, LocalKeyStore):
                    raise SystemExit(18)
                secret_file = Path(tmp) / "smoke-secrets.json"
                probe = LocalKeyStore(secret_file)
                probe.write_provider("openai", "offline-secret")
                if probe.read_provider("openai") != "offline-secret":
                    raise SystemExit(19)
                if stat.S_IMODE(secret_file.stat().st_mode) != 0o600:
                    raise SystemExit(20)
                probe.write_provider("openai", "")
                if secret_file.exists():
                    raise SystemExit(21)
            config.use_desktop(EmptyStore(), Path(tmp))
            config.save_config({"provider": "ollama", "base_url": "http://127.0.0.1:11434/v1",
                                "model": "offline-test"})
            run(smoke_test=True)
    else:
        config.use_desktop(default_key_store())
        run()


if __name__ == "__main__":
    main()
