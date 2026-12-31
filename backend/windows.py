"""Windows host integration. Imported only when starting the Windows desktop app."""

from __future__ import annotations

import ctypes
import sys
import webbrowser

APP_ID = "WilhelmWangCloud.Jennie"
WEBVIEW_DOWNLOAD = "https://developer.microsoft.com/microsoft-edge/webview2/#download"
RUNTIME_CLIENT = r"SOFTWARE\Microsoft\EdgeUpdate\Clients\{F3017226-FE2A-4295-8BDF-00C3A9A7E4C5}"


def runtime_version() -> str:
    """Check both per-user and 32-bit per-machine Evergreen registrations."""
    import winreg

    for hive, view in ((winreg.HKEY_CURRENT_USER, 0),
                       (winreg.HKEY_LOCAL_MACHINE, winreg.KEY_WOW64_32KEY)):
        try:
            with winreg.OpenKey(hive, RUNTIME_CLIENT, 0, winreg.KEY_READ | view) as key:
                version = str(winreg.QueryValueEx(key, "pv")[0])
            if int(version.partition(".")[0]) >= 109:
                return version
        except (OSError, ValueError):
            continue
    return ""


def runtime_error(smoke_test: bool) -> None:
    if smoke_test:
        return
    message = ("Jennie 需要 Microsoft Edge WebView2 运行时。\n\n"
               "是否打开微软官方下载页？请选择 Evergreen 版本，安装或更新后重新打开 Jennie。")
    if ctypes.windll.user32.MessageBoxW(None, message, "Jennie", 0x34) == 6:
        webbrowser.open(WEBVIEW_DOWNLOAD)


def prepare_process(smoke_test: bool) -> None:
    if not runtime_version():
        runtime_error(smoke_test)
        raise SystemExit(2)
    ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(APP_ID)
    # Declare awareness before WinForms creates its first window. The frozen exe
    # also declares PerMonitorV2 in its manifest. Repeated calls are safe.
    try:
        ctypes.windll.user32.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4))
    except AttributeError:
        ctypes.windll.user32.SetProcessDPIAware()


def set_chrome(hwnd: int, theme: str) -> None:
    """Use the OS title bar and preserve Snap, system menu and window controls."""
    if not hwnd:
        return
    build = sys.getwindowsversion().build
    dark = theme == "dark"
    dwm = ctypes.windll.dwmapi.DwmSetWindowAttribute

    def apply(attribute: int, value: int) -> None:
        data = ctypes.c_uint32(value)
        dwm(ctypes.c_void_p(hwnd), attribute, ctypes.byref(data), ctypes.sizeof(data))

    if build >= 17763:
        apply(20 if build >= 18985 else 19, int(dark))
    if build >= 22000:
        # COLORREF uses 0x00bbggrr. Restore system colors for high contrast.
        caption = {"light": 0xFFFAF7, "dark": 0x291800}.get(theme, 0xFFFFFFFF)
        apply(35, caption)


def prepare_window(window, bridge, smoke_test: bool) -> None:
    """Runs on the WinForms STA, before the window is shown."""
    from System.Drawing import Size
    from System.Windows.Forms import Screen

    form = window.native
    bridge._hwnd = form.Handle.ToInt64()
    area = Screen.FromHandle(form.Handle).WorkingArea
    # The requested 1200 x 800 points may exceed a scaled laptop screen.
    form.MinimumSize = Size(min(form.MinimumSize.Width, area.Width),
                            min(form.MinimumSize.Height, area.Height))
    form.Size = Size(min(form.Width, area.Width), min(form.Height, area.Height))

    initial_document = True

    def navigation_starting(sender, args):
        nonlocal initial_document
        # NavigateToString may report a data: URI during navigation, then expose
        # about:blank in the document. Only our first, host-initiated load is valid.
        uri = str(args.Uri)
        allowed = (initial_document and not args.IsUserInitiated and not args.IsRedirected
                   and (uri == "about:blank" or uri.startswith("data:text/html")))
        initial_document = False
        if not allowed:
            args.Cancel = True

    def initialized(sender, args):
        if not args.IsSuccess:
            runtime_error(smoke_test)
            form.Close()

    form.webview.NavigationStarting += navigation_starting
    form.webview.CoreWebView2InitializationCompleted += initialized
    form.webview.AllowExternalDrop = False


def on_ui_thread(window, callback):
    """JS calls run on workers. WinForms dialogs and clipboard require the STA."""
    from System import Action

    if not window.native.InvokeRequired:
        return callback()
    result = []

    def invoke():
        result.append(callback())

    window.native.Invoke(Action(invoke))
    return result[0]


def copy_text(window, text: str) -> bool:
    """The WebView2 about:blank origin may lack navigator.clipboard."""
    from System.Windows.Forms import Clipboard

    try:
        on_ui_thread(window, lambda: Clipboard.SetText(text))
        return True
    except Exception:
        return False  # A busy clipboard can still be handled by the JS fallback.
