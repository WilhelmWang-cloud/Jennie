<p align="center">
  <img src="web/assets/app-icon.png" width="96" height="96" alt="Jennie 灯泡图标">
</p>
<h1 align="center">Jennie · AI 提示词编织器</h1>
<p align="center"><strong>用中文说清想法，既能编织交给 Codex 的英文工程提示词，也能把日常问题打磨成发给 ChatGPT 的高质量提问提示词。</strong></p>
<p align="center">
  <a href="https://github.com/WilhelmWang-cloud/Jennie/releases/tag/v1.5.1">下载 v1.5.1</a> ·
  <a href="#第一次使用">第一次使用</a> ·
  <a href="#模型与接口">模型与接口</a> ·
  <a href="docs/development.md">开发与打包</a>
</p>
<p align="center">
  <a href="https://github.com/WilhelmWang-cloud/Jennie/actions/workflows/desktop.yml"><img src="https://github.com/WilhelmWang-cloud/Jennie/actions/workflows/desktop.yml/badge.svg?branch=main" alt="桌面版构建状态"></a>
</p>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/home-dark.png">
  <img src="docs/images/home-light.png" alt="Jennie 主界面，输入一段笔记搜索需求、添加项目上下文并选择 Codex CLI">
</picture>

Jennie 的名字来自珍妮纺纱机（Spinning Jenny）。输入一个想法，它会先找出需要你决定的细节，再把回答、背景信息和要求编织成一份结构清晰的提示词。在任务类型中选择开发类任务可生成英文工程任务单交给 Codex CLI、ChatGPT / Codex 或 IDE 插件；选择 **「日常聊天」** 则可按日常沟通视角追问细节，编织出更懂你处境的通用提问提示词交给 ChatGPT。

## 下载桌面版

| 系统 | 下载 v1.5.1 | 安装方式 |
| --- | --- | --- |
| Windows 10 / 11 x64 | **[安装版 EXE](https://github.com/WilhelmWang-cloud/Jennie/releases/download/v1.5.1/Jennie-1.5.1-Windows-x64-Setup.exe)** | 推荐日常使用。运行安装向导，从开始菜单打开 Jennie。 |
| Windows 10 / 11 x64 | [免安装版 ZIP](https://github.com/WilhelmWang-cloud/Jennie/releases/download/v1.5.1/Jennie-1.5.1-Windows-x64-portable.zip) | 完整解压，打开 `Jennie` 文件夹中的 `Jennie.exe`。请保留旁边的 `_internal` 文件夹。 |
| macOS 13 及以上 · Apple 芯片 | **[下载 DMG](https://github.com/WilhelmWang-cloud/Jennie/releases/download/v1.5.1/Jennie-1.5.1-macOS-arm64.dmg)** | 打开磁盘映像，将 Jennie 拖入「应用程序」。 |

桌面版已包含 Python 环境。首次使用需要连接一个模型服务，可使用自己的 API Key 或本机运行的模型。

- **Windows** 支持 Windows 10 1809 及以上的 x64 系统。若提示缺少 WebView2，请从 [微软官网](https://developer.microsoft.com/microsoft-edge/webview2/#download) 安装 Evergreen Runtime。安装版默认放在 `%LOCALAPPDATA%\Programs\Jennie`，免安装版和安装版共用同一用户的设置与历史。
- **Mac** 可在「关于本机」中查看芯片。已有旧版的用户可以退出旧版后替换应用，原有 Jennie 设置和历史保留。
- **下载校验** 可对照 [SHA256SUMS.txt](https://github.com/WilhelmWang-cloud/Jennie/releases/download/v1.5.1/SHA256SUMS.txt) 检查文件。Windows 版未做发布者代码签名，Mac 版使用本地签名，未经过 Apple 公证。系统可能提示无法验证开发者，请先核对来源和校验值。

### macOS 首次打开弹出安全警告怎么办

由于 Mac 版采用本地签名、未经过 Apple 付费公证，首次打开时系统可能提示「无法打开“Jennie”，因为 Apple 无法检查其是否包含恶意软件」或「已损坏，无法打开」。请先确认安装包来自本仓库官方 Release 且与 `SHA256SUMS.txt` 校验值一致，然后按以下任一方法放行（仅首次需要）：

1. **通过系统设置放行（推荐）**：
   - 先双击打开一次 Jennie，看到安全警告后点击「完成」或「好」。
   - 打开 **系统设置 → 隐私与安全性**，向下滚动到「安全性」区域。
   - 点击提示旁的 **「仍要打开」**，再次确认并输入开机密码或使用触控 ID 即可正常启动。
2. **如果提示「已损坏，无法打开」或设置中未出现「仍要打开」**：
   - 先将 `Jennie.app` 拖入「应用程序」文件夹，然后打开「终端」运行以下命令移除下载隔离标记，再重新打开即可：

   ```bash
   xattr -dr com.apple.quarantine /Applications/Jennie.app
   ```

<details>
<summary>如何核对 SHA-256</summary>

在下载目录中运行对应命令，将输出与校验文件中同名文件的值逐位比较。

```powershell
Get-FileHash .\Jennie-1.5.1-Windows-x64-Setup.exe -Algorithm SHA256
Get-FileHash .\Jennie-1.5.1-Windows-x64-portable.zip -Algorithm SHA256
```

```bash
shasum -a 256 Jennie-1.5.1-macOS-arm64.dmg
```

</details>

## 第一次使用

1. 打开右上角的 **设置 → AI 模型**，选择服务商。使用云端服务时填入 API Key，使用本机 Ollama 时可留空。
2. 点击 **拉取可用模型**，或手动输入模型 ID。点击 **测试连接**，确认可用后保存。测试和生成可能消耗服务商额度。后续可随时点击顶部栏的模型胶囊一键切换同服务商下的不同模型，或快速切换已配置的其他服务商（各服务商密钥独立保存在本机私密存储或 Windows 凭据管理器中）。
3. 输入需求，按需添加项目上下文，选择任务类型和使用环境。点击 **分析需求**，回答问题或采用推荐选项。需求已经明确时，可选 **直接生成**。
4. 对照中文摘要检查英文提示词。点击 **继续微调** 补充要求，或直接编辑英文文本。可复制全文，也可导出 Markdown 或 JSON。

### 试试这条需求

> 给笔记应用加一个搜索框，输入时就能筛选笔记。希望标题和正文都能搜到，匹配的文字在列表里高亮显示。

例如，先确定只搜索本机笔记、忽略大小写，再让 Jennie 把清空搜索框、空结果和中文输入的预期行为写进验收标准。

![笔记搜索示例的结果页，左侧是中文摘要，右侧是可编辑的英文提示词](docs/images/result.png)

截图使用内置测试样例演示。实际输出取决于所选模型、项目背景和回答。

## 模型与接口

| 协议 | 可选服务 |
| --- | --- |
| OpenAI 兼容 `/chat/completions` | OpenAI、DeepSeek、OpenRouter、xAI、通义千问、Moonshot、智谱、硅基流动、Ollama |
| Gemini 原生 | Google Gemini |
| Anthropic 原生 `/v1/messages` | Anthropic Claude |
| 自定义 / 中转站 | 在「高级设置」里选择上述任一协议并填写 API 地址 |

**本地模型**　先启动 Ollama 并确保已安装可用的对话模型。在 Jennie 里选择「Ollama / 本地模型」，默认地址为 `http://127.0.0.1:11434/v1`，模型 ID 以本机实际安装的名称为准。使用其他本机服务时，选择自定义服务并填入对应的地址和协议。

**更换服务商**　请核对目标地址并输入对应密钥。远程接口需使用 HTTPS，本机回环地址可以使用 HTTP。部分服务不开放模型列表，可手动填写模型 ID。生成结果依赖模型按要求返回 JSON。

## 数据存在哪里

| 运行方式 | API Key | 设置与历史 |
| --- | --- | --- |
| Windows 桌面版 | Windows 凭据管理器 | `%LOCALAPPDATA%\Jennie` |
| macOS 桌面版 | `~/Library/Application Support/Jennie/secrets.json`（仅当前用户可读，`0600` 权限，无需解锁系统钥匙串） | `~/Library/Application Support/Jennie` |
| 源码浏览器版 | 设置界面保存的密钥以明文写入 `data/config.json` | 项目中的 `data/` 目录 |

- 桌面版使用内置窗口，不启动本地 HTTP 服务。分析、生成和微调时，相关需求、项目上下文和回答会发送给你选择的模型服务。请先移除敏感信息。
- 历史记录以本机 JSON 文件保存，最多 50 条。手动编辑英文提示词后，请保存编辑。中文摘要和结构化字段不会随手动编辑自动改写。
- 需要清除密钥时，请在「设置 → AI 模型」中选择「移除密钥」。卸载或删除程序文件会保留个人设置和历史。
- 从旧浏览器版迁移时，在桌面版中选择「导入旧版配置」，打开原来的 `data/config.json` 并核对地址。只导入连接设置，原文件和历史留在原处。

## 快捷键与外观

| 操作 | Windows | macOS |
| --- | --- | --- |
| 分析需求、生成提示词或微调 | `Ctrl + Enter` | `⌘ + Enter` |
| 新建任务 | `Ctrl + N` | `⌘ + N` |
| 历史记录 | `Ctrl + Shift + H` | `⌘ + Shift + H` |
| 保存英文编辑 | `Ctrl + S` | `⌘ + S` |
| 打开设置 | `Ctrl + ,` | `⌘ + ,` |

在顶部玻璃材质按钮或「设置 → 外观与快捷键」中可选择跟随系统、浅色或深色，并在 10%–95% 之间实时调节玻璃不透明度（支持通透、标准、厚磨砂预设），也可开启「降低透明度」。界面参考 [Apple 的材质设计指南](https://developer.apple.com/design/human-interface-guidelines/materials)，以 4K 落日金门大桥壁纸配合全透明无色液态玻璃面板与控件。macOS 26 的工具栏可使用原生玻璃材质，Windows 使用 WebView2 渲染界面并保留系统窗口控件。

## 从源码运行

安装 Python 3.12，在项目根目录运行 `python app.py` 即可体验浏览器版。macOS 可以使用 `python3 app.py`。程序默认打开 `http://127.0.0.1:8765`，端口被占用时会顺延。

查看 [开发与打包说明](docs/development.md) 了解桌面依赖、环境变量、离线测试和安装包构建。遇到问题可以[提交 Issue](https://github.com/WilhelmWang-cloud/Jennie/issues)，请写明系统、版本和复现步骤，记得遮住密钥与私有内容。
