#!/usr/bin/env python3
"""Entry point for the optional Jennie web server."""

from __future__ import annotations

import argparse
import threading
import webbrowser

from backend.config import load_config, load_dotenv
from backend.server import create_server


def main() -> None:
    load_dotenv()
    parser = argparse.ArgumentParser(
        description="Jennie 浏览器版"
    )
    parser.add_argument("--host", default="127.0.0.1", choices=("127.0.0.1", "localhost"), help="监听地址（默认 127.0.0.1）")
    parser.add_argument("--port", type=int, default=8765, help="监听端口（默认 8765）")
    parser.add_argument(
        "--no-browser",
        action="store_true",
        help="启动后不自动打开浏览器",
    )
    args = parser.parse_args()

    server, actual_port = create_server(host=args.host, port=args.port)
    url = f"http://{args.host}:{actual_port}"
    cfg = load_config()

    print("=" * 60)
    print("  Jennie · AI 提示词编织器")
    print("=" * 60)
    print(f"  访问地址 : {url}")
    print(f"  当前服务 : {cfg['provider']} ({cfg['api_format']})")
    print(f"  当前模型 : {cfg['model']}")
    print(f"  API Key  : {'已配置' if cfg['api_key'] else '未配置（本地模型可留空，远程模型请在「设置」里填写）'}")
    print("  退出方式 : 按 Ctrl+C 停止服务")
    print("=" * 60)

    if not args.no_browser:
        threading.Timer(0.6, lambda: webbrowser.open(url)).start()

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n服务已停止。")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
