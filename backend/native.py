"""Minimal, typed entry points exposed to the bundled WebView page."""

from __future__ import annotations

import base64
import hashlib
import json
import re
import sys
import threading
from pathlib import Path
from typing import Any

from . import APP_NAME, VERSION, config
from .files import write_json, write_private
from .service import MAX_REQUEST_BYTES, Service

WEB_DIR = config.BASE_DIR / "web"

_KEYRING_ACCOUNT = "APIKey"
DEFAULT_GLASS_OPACITY = 42
MIN_GLASS_OPACITY = 10
MAX_GLASS_OPACITY = 95


def _clamp_opacity(value: Any, default: int = DEFAULT_GLASS_OPACITY) -> int:
    try:
        return max(MIN_GLASS_OPACITY, min(MAX_GLASS_OPACITY, int(round(float(value)))))
    except (TypeError, ValueError, OverflowError):
        return default


class SystemKeyStore:
    """Use the native backend explicitly. Never silently fall back to plaintext."""

    storage_type = "system"

    def __init__(self, service: str = APP_NAME) -> None:
        self._service = service
        if sys.platform == "darwin":
            from keyring.backends.macOS import Keyring
            self._vault = Keyring()
        elif sys.platform == "win32":
            from keyring.backends.Windows import WinVaultKeyring
            self._vault = WinVaultKeyring()
            self._vault.persist = "local machine"
        else:
            raise RuntimeError("桌面版目前支持 macOS 和 Windows。")

    def read(self, account: str = _KEYRING_ACCOUNT) -> str:
        try:
            return self._vault.get_password(self._service, account) or ""
        except Exception:
            raise config.SettingsError("系统凭据存储无法读取，请解锁钥匙串或凭据管理器后重试。") from None

    def write(self, secret: str, account: str = _KEYRING_ACCOUNT) -> None:
        try:
            if secret:
                self._vault.set_password(self._service, account, secret)
            elif self.read(account):
                self._vault.delete_password(self._service, account)
        except Exception:
            raise config.SettingsError("系统无法更新密钥，已取消保存。请检查凭据存储权限。") from None

    def read_provider(self, provider: str) -> str:
        return self.read(f"{_KEYRING_ACCOUNT}:{provider}")

    def write_provider(self, provider: str, secret: str) -> None:
        self.write(secret, f"{_KEYRING_ACCOUNT}:{provider}")


class LocalKeyStore:
    """Per-user 0600 private file store used on macOS to avoid ad-hoc Keychain ACL prompts."""

    storage_type = "local_private"

    def __init__(self, path: Path | None = None) -> None:
        self._path = path
        self._lock = threading.RLock()

    def _store_path(self) -> Path:
        return self._path if self._path is not None else config.DATA_DIR / "secrets.json"

    def _load_map(self) -> dict[str, str]:
        path = self._store_path()
        try:
            raw = json.loads(path.read_text(encoding="utf-8"))
        except FileNotFoundError:
            return {}
        except (OSError, ValueError):
            raise config.SettingsError("本地私密密钥文件无法读取，请检查用户目录权限后重试。") from None
        if not isinstance(raw, dict):
            raise config.SettingsError("本地私密密钥文件格式异常，请检查后重试。")
        return {k: v for k, v in raw.items() if isinstance(k, str) and isinstance(v, str) and v}

    def read(self, account: str = _KEYRING_ACCOUNT) -> str:
        with self._lock:
            return self._load_map().get(account, "")

    def write(self, secret: str, account: str = _KEYRING_ACCOUNT) -> None:
        with self._lock:
            path = self._store_path()
            data = self._load_map()
            if secret:
                data[account] = secret
            elif account in data:
                del data[account]
            else:
                return
            try:
                if data:
                    write_json(path, data)
                else:
                    path.unlink(missing_ok=True)
            except OSError:
                raise config.SettingsError("无法更新本地私密密钥文件，已取消保存。请检查用户目录权限。") from None

    def read_provider(self, provider: str) -> str:
        return self.read(f"{_KEYRING_ACCOUNT}:{provider}")

    def write_provider(self, provider: str, secret: str) -> None:
        self.write(secret, f"{_KEYRING_ACCOUNT}:{provider}")


def default_key_store() -> config.KeyStore:
    if sys.platform == "darwin":
        return LocalKeyStore()
    if sys.platform == "win32":
        return SystemKeyStore()
    raise RuntimeError("桌面版目前支持 macOS 和 Windows。")


def _inline_hash(source: str) -> str:
    digest = hashlib.sha256(source.encode()).digest()
    return "'sha256-" + base64.b64encode(digest).decode() + "'"


def desktop_html() -> str:
    """Inline only the app's public assets. No local HTTP server or file:// permission."""
    page = (WEB_DIR / "index.html").read_text(encoding="utf-8")
    css = (WEB_DIR / "styles.css").read_text(encoding="utf-8")
    js = (WEB_DIR / "app.js").read_text(encoding="utf-8")
    for name in ("app-icon.png",):
        mime = "image/jpeg" if name.endswith(".jpg") else "image/png"
        data = base64.b64encode((WEB_DIR / "assets" / name).read_bytes()).decode("ascii")
        url = f"data:{mime};base64,{data}"
        page = page.replace("/assets/" + name, url)
        css = css.replace("/assets/" + name, url)
    # Full-resolution 4K wallpaper is streamed via Bridge.wallpaper_chunk so desktop_html
    # stays far below WebView2's 2 MiB NavigateToString limit regardless of image size.
    css = css.replace('url("/assets/wallpaper.png")', "none")
    # pywebview creates its bridge functions with new Function. Only our hashed
    # startup script can run on the page. No remote script, image or fetch sources.
    csp = ("default-src 'none'; base-uri 'none'; form-action 'none'; img-src data: blob:; "
           f"style-src {_inline_hash(css)}; script-src {_inline_hash(js)} 'unsafe-eval'")
    page = page.replace('<html lang="zh-CN"', f'<html lang="zh-CN" data-platform="{sys.platform}"')
    page = page.replace("<head>", f'<head><meta http-equiv="Content-Security-Policy" content="{csp}">')
    page = page.replace('<link rel="stylesheet" href="/styles.css">', f"<style>{css}</style>")
    page = page.replace('<script src="/app.js"></script>', f"<script>{js}</script>")
    # WebView2 NavigateToString has a 2 MiB input limit.
    if len(page.encode("utf-16-le")) >= 2 * 1024 * 1024:
        raise ValueError("桌面页体积超出 WebView2 限制，请检查资源大小。")
    return page


def read_appearance() -> dict:
    try:
        data = json.loads((config.DATA_DIR / "appearance.json").read_text(encoding="utf-8"))
        if isinstance(data, dict) and data.get("theme") in ("system", "light", "dark"):
            return {
                "theme": data["theme"],
                "opaque": bool(data.get("opaque")),
                "glass_opacity": _clamp_opacity(data.get("glass_opacity")),
            }
    except (OSError, ValueError):
        pass
    return {"theme": "system", "opaque": False, "glass_opacity": DEFAULT_GLASS_OPACITY}


class Bridge:
    """Only public methods are visible in JS. Paths are chosen by native dialogs."""

    def __init__(self) -> None:
        self._service = Service()
        self._window = None
        self._glass = None
        self._hwnd = None

    def request(self, method: str, path: str, body: dict) -> dict:
        if len(json.dumps(body, ensure_ascii=False).encode("utf-8")) > MAX_REQUEST_BYTES:
            return {"ok": False, "error": "请求过大，请缩短内容后重试。"}
        return self._service.execute(method, path, body)[1]

    def appearance(self, preferences: Any = None) -> dict:
        if isinstance(preferences, dict) and preferences.get("theme") in ("system", "light", "dark"):
            current = read_appearance()
            opacity = _clamp_opacity(
                preferences.get("glass_opacity"),
                default=current["glass_opacity"],
            ) if "glass_opacity" in preferences else current["glass_opacity"]
            try:
                write_json(config.DATA_DIR / "appearance.json", {
                    "theme": preferences["theme"],
                    "opaque": bool(preferences.get("opaque")),
                    "glass_opacity": opacity,
                })
            except OSError:
                return {"ok": False, "error": "外观偏好写入失败。"}
        return {"ok": True, **read_appearance(), "native_glass": self._glass is not None}

    def wallpaper_chunk(self, offset: int = 0, size: int = 768 * 1024) -> dict:
        """Stream the full-resolution wallpaper in chunks without bloating desktop_html."""
        path = WEB_DIR / "assets" / "wallpaper.png"
        try:
            total = path.stat().st_size
            start = max(0, min(total, int(offset)))
            limit = max(65536, min(1024 * 1024, int(size)))
            with path.open("rb") as fh:
                fh.seek(start)
                chunk = fh.read(limit)
        except OSError:
            return {"ok": False, "error": "无法读取壁纸资源。"}
        next_offset = start + len(chunk)
        return {
            "ok": True,
            "mime": "image/png",
            "total": total,
            "next_offset": next_offset,
            "done": next_offset >= total or not chunk,
            "data": base64.b64encode(chunk).decode("ascii"),
        }

    def set_chrome(self, theme: str, visible: bool) -> None:
        if sys.platform == "darwin":
            import AppKit
            from PyObjCTools import AppHelper

            def apply() -> None:
                name = {"dark": AppKit.NSAppearanceNameDarkAqua, "light": AppKit.NSAppearanceNameAqua}.get(theme)
                self._window.native.setAppearance_(AppKit.NSAppearance.appearanceNamed_(name) if name else None)
                if self._glass:
                    self._glass.setHidden_(not visible)
            AppHelper.callAfter(apply)
        elif sys.platform == "win32":
            from .windows import set_chrome
            set_chrome(self._hwnd, theme)

    def copy_text(self, content: str) -> bool:
        if sys.platform != "win32" or not isinstance(content, str) or not 0 < len(content) <= MAX_REQUEST_BYTES:
            return False
        from .windows import copy_text
        return copy_text(self._window, content)

    def _file_dialog(self, dialog_type, **kwargs):
        if sys.platform == "win32":
            from .windows import on_ui_thread
            documents = Path.home() / "Documents"
            kwargs["directory"] = str(documents if documents.is_dir() else Path.home())
            return on_ui_thread(self._window, lambda: self._window.create_file_dialog(dialog_type, **kwargs))
        return self._window.create_file_dialog(dialog_type, **kwargs)

    def export_file(self, filename: str, content: str) -> dict:
        from webview import FileDialog
        if (not isinstance(content, str) or not isinstance(filename, str) or
                not re.fullmatch(r"[\w-]{1,72}\.(md|json)", filename)):
            return {"ok": False, "error": "请输入有效的导出文件名。"}
        suffix = Path(filename).suffix
        label = "Markdown" if suffix == ".md" else "JSON"
        files = self._file_dialog(
            FileDialog.SAVE, save_filename=filename, file_types=(f"{label} (*{suffix})",)
        )
        if not files:
            return {"ok": True, "cancelled": True}
        path = Path(files[0] if isinstance(files, (tuple, list)) else files)
        if not path.suffix:
            path = path.with_suffix(suffix)
            if path.exists() and not self._window.create_confirmation_dialog("替换文件", "同名文件已存在，要替换吗？"):
                return {"ok": True, "cancelled": True}
        if path.suffix.lower() != suffix:
            return {"ok": False, "error": f"请将文件保存为 {suffix} 格式。"}
        try:
            write_private(path, content)
            return {"ok": True, "name": path.name}
        except OSError:
            return {"ok": False, "error": "无法写入文件，请检查目录权限或更换位置。"}

    def import_legacy(self) -> dict:
        """Explicit one-time import via a file picker. Never return the key to JS."""
        from webview import FileDialog
        files = self._file_dialog(FileDialog.OPEN, file_types=("JSON (*.json)",))
        if not files:
            return {"ok": True, "cancelled": True}
        path = Path(files[0] if isinstance(files, (tuple, list)) else files)
        try:
            if path.suffix.lower() != ".json" or path.stat().st_size > 65536:
                raise ValueError
            data = json.loads(path.read_text(encoding="utf-8-sig"))
            if not isinstance(data, dict):
                raise ValueError
            allowed_keys = ("provider", "api_format", "api_key", "model", "base_url", "proxy_url", "timeout_sec")
            settings = {k: data[k] for k in allowed_keys if k in data}
            if not settings:
                raise ValueError
            candidate = config.updated_config(config.load_config(), settings)
            if not self._window.create_confirmation_dialog(
                "导入旧版配置",
                f"导入后将替换本机的 AI 设置，原文件保留。\n\nAPI 地址  {candidate['base_url']}\n模型  {candidate['model']}"
            ):
                return {"ok": True, "cancelled": True}
            return {"ok": True, "config": config.public_config(config.save_config(settings))}
        except config.SettingsError as exc:
            return {"ok": False, "error": str(exc)}
        except (ValueError, OSError, RecursionError):
            return {"ok": False, "error": "请选择旧版 data 目录下有效的 config.json。"}
