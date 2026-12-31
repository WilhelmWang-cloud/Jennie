"""Optional loopback-only server for running Jennie in a browser."""

from __future__ import annotations

import json
import mimetypes
import errno
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any, Dict, Tuple
from urllib.parse import urlsplit

from . import APP_NAME, VERSION
from .config import BASE_DIR
from .service import MAX_REQUEST_BYTES, Service

WEB_DIR = BASE_DIR / "web"


class DispatcherHandler(BaseHTTPRequestHandler, Service):
    server_version = f"{APP_NAME}/{VERSION}"

    def log_message(self, format: str, *args: Any) -> None:
        if not getattr(self.server, "quiet", False):
            super().log_message(format, *args)

    def _send(self, status: int, raw: bytes, mime: str) -> None:
        self.send_response(status)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(len(raw)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Cross-Origin-Resource-Policy", "same-origin")
        self.send_header("Content-Security-Policy",
                         "default-src 'self'; object-src 'none'; base-uri 'none'; "
                         "frame-ancestors 'none'; form-action 'none'; img-src 'self' data:")
        self.end_headers()
        self.wfile.write(raw)

    def _send_json(self, status: int, payload: Dict[str, Any]) -> None:
        self._send(status, json.dumps(payload, ensure_ascii=False).encode(), "application/json; charset=utf-8")

    def _allowed_origin(self) -> bool:
        port = getattr(self.server, "server_port", 80)
        hosts = {f"127.0.0.1:{port}", f"localhost:{port}"}
        if port == 80:
            hosts.update(("127.0.0.1", "localhost"))
        host = self.headers.get("Host", "")
        origin = self.headers.get("Origin")
        return (host in hosts and (origin is None or origin == f"http://{host}")
                and self.headers.get("Sec-Fetch-Site") not in {"cross-site", "same-site"})

    def _handle(self) -> None:
        if not self._allowed_origin():
            self._send_json(403, {"ok": False, "error": "仅允许本机同源请求。"})
            return
        path = urlsplit(self.path).path
        if self.command == "GET" and not path.startswith("/api/"):
            self._serve_static(path)
            return
        body = {}
        if self.command == "POST":
            if self.headers.get_content_type() != "application/json":
                self._send_json(415, {"ok": False, "error": "请使用 JSON 请求。"})
                return
            try:
                length = int(self.headers.get("Content-Length", "0"))
                if length < 0 or length > MAX_REQUEST_BYTES:
                    self._send_json(413, {"ok": False, "error": "请求过大，请缩短内容后重试。"})
                    return
                body = json.loads(self.rfile.read(length).decode("utf-8")) if length else {}
            except (ValueError, RecursionError):
                self._send_json(400, {"ok": False, "error": "请求格式无效。"})
                return
        self._send_json(*self.execute(self.command, path, body))

    do_GET = _handle
    do_DELETE = _handle
    do_POST = _handle

    def _serve_static(self, path: str) -> None:
        target = (WEB_DIR / (path.lstrip("/") or "index.html")).resolve()
        if not target.is_relative_to(WEB_DIR.resolve()) or not target.is_file():
            self.send_error(404)
            return
        types = {".js": "application/javascript", ".css": "text/css", ".html": "text/html"}
        mime = types.get(target.suffix) or mimetypes.guess_type(target.name)[0] or "application/octet-stream"
        self._send(200, target.read_bytes(), mime + ("; charset=utf-8" if target.suffix in types else ""))


def create_server(host: str = "127.0.0.1", port: int = 8765, quiet: bool = False) -> Tuple[ThreadingHTTPServer, int]:
    if host not in {"127.0.0.1", "localhost"}:
        raise ValueError("Jennie 的浏览器版仅允许绑定本机回环地址。")
    if not 0 <= port <= 65535:
        raise ValueError("无效的端口号。")
    # Bind directly. Checking for availability first can race a second process.
    for candidate in list(range(port, min(port + 20, 65536))) + [0]:
        try:
            server = ThreadingHTTPServer(("127.0.0.1", candidate), DispatcherHandler)
        except OSError as exc:
            if candidate and exc.errno == errno.EADDRINUSE:
                continue
            raise
        server.quiet = quiet
        return server, server.server_port
    raise OSError("未找到可用端口。")
