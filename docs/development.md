# 开发与打包说明

本文档说明如何从源码运行 Jennie、配置环境变量、运行离线测试，以及在 Windows 和 macOS 上构建桌面安装包。

## 环境要求

- **Python 3.12**（浏览器版仅依赖 Python 标准库，无需安装第三方包）
- 桌面版依赖见 [requirements-desktop.txt](../requirements-desktop.txt)：`pywebview`、`keyring`、`certifi`
- 打包依赖见 [requirements-build.txt](../requirements-build.txt)：额外包含 `pyinstaller`、`pillow`
- **Windows x64 打包** 另需 [Inno Setup 6.7+](https://jrsoftware.org/isinfo.php) 与 [Microsoft Edge WebView2 Runtime](https://developer.microsoft.com/microsoft-edge/webview2/#download)

## 从源码运行

### 浏览器版（零依赖）

```bash
python3 app.py
```

默认监听 `http://127.0.0.1:8765` 并自动打开浏览器；若端口占用会自动顺延。常用参数：

```bash
python3 app.py --port 9000 --no-browser
```

macOS 也可直接双击根目录的 [start.command](../start.command)。

### 桌面版（内置 WebView 窗口）

```bash
python3 -m venv .venv
# macOS / Linux
source .venv/bin/activate
# Windows PowerShell
# .\.venv\Scripts\Activate.ps1

python -m pip install -r requirements-desktop.txt
python desktop.py
```

## 环境变量与 `.env`（仅浏览器版读取 `.env`）

项目根目录支持 `.env` 文件或系统环境变量作为只读回退（不会把环境变量中的密钥写回磁盘）：

| 变量名 | 说明 |
| --- | --- |
| `AI_PROVIDER` | 服务商 ID（如 `gemini`、`openai`、`anthropic`、`deepseek`、`openrouter`、`ollama`、`custom`） |
| `AI_API_FORMAT` | 协议格式：`openai`、`gemini` 或 `anthropic` |
| `AI_API_KEY` | 通用 API Key（也可使用对应厂商的 `GEMINI_API_KEY`、`OPENAI_API_KEY`、`ANTHROPIC_API_KEY`） |
| `AI_BASE_URL` | 自定义 API 地址（远程地址须使用 HTTPS，本机回环可用 HTTP） |
| `AI_MODEL` | 默认模型 ID |
| `AI_PROXY_URL` | 可选 HTTP(S) 代理地址，如 `http://127.0.0.1:7890` |

## 离线测试与桌面自检

所有单元测试均完全离线运行，不访问外部网络，也不读写本机用户的真实配置与密钥：

```bash
python -m unittest discover -s tests -v
node --check web/app.js
```

桌面端也支持隔离环境下的端到端自检（使用临时目录、空密钥存储与内置 mock 模型）：

```bash
python desktop.py --smoke-test
```

## 本地打包桌面安装包

构建必须在对应目标操作系统上运行（Windows 上构建 Windows 版，macOS 上构建 macOS 版），且构建脚本会自动校验打包产物中不含任何 `config.json`、`history.json`、`secrets.json`、`.env` 等私有文件。

```bash
python -m pip install -r requirements-build.txt
python scripts/build.py
```

可选参数：

- `--app-only`：仅生成 `dist/Jennie.app`（macOS）或 `dist/Jennie/`（Windows），不打包 DMG / ZIP / EXE 安装程序；
- `--skip-smoke`：在无图形界面的环境中跳过 `--smoke-test`。

### Windows x64 构建细节

- [scripts/windows-build-tools.ps1](../scripts/windows-build-tools.ps1)：在 CI 临时目录下载并校验固定版本的 Inno Setup 与简体中文语言包，检查或安装 WebView2 Runtime。
- [scripts/windows.iss](../scripts/windows.iss)：Inno Setup 安装脚本，生成 `release/Jennie-<version>-Windows-x64-Setup.exe`；同时 [scripts/build.py](../scripts/build.py) 生成免安装压缩包 `release/Jennie-<version>-Windows-x64-portable.zip`。
- [scripts/test-windows.ps1](../scripts/test-windows.ps1)：在 GitHub Actions 临时 Windows 虚拟机中对免安装 ZIP、中文路径静默安装、启动自检与卸载进行全流程验证。

### macOS Apple Silicon 构建细节

- [Jennie.spec](../Jennie.spec) 生成 `dist/Jennie.app` 并执行 `codesign --verify --deep --strict`；
- [scripts/build.py](../scripts/build.py) 使用 `hdiutil` 生成并校验 `release/Jennie-<version>-macOS-arm64.dmg`。

## GitHub Actions 自动构建

[.github/workflows/desktop.yml](../.github/workflows/desktop.yml) 会在推送到 `main` 或 `release/**` 分支、发起 PR 或手动触发时，自动在 `windows-2025`（x64）与 `macos-15`（arm64）上完成离线测试、打包、实机自检，并上传安装包 Artifact。

另见 [视觉资源说明](artwork.md)。
