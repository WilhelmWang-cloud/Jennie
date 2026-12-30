# Jennie · AI 提示词编织器

> 灵感来自珍妮纺纱机（Spinning Jenny）——将零散口语化的中文想法，高效编织成零歧义、可直接执行的英文工程提示词。

**Jennie** 是一个采用黑白灰液态玻璃（Liquid Glass）视觉风格的本地桌面与 Web 应用，支持接入**几乎所有主流及本地 AI 大模型 API**，帮助你完成需求澄清、细节把关与英文执行提示词生成：

1. **理解与拆解**：复述核心目标，指出容易让编程 Agent 写偏或过度设计的模糊点；
2. **精准追问**：给出 3~5 个可点选（带推荐项）的高价值问题，也支持自由补充与多轮追问；
3. **编织派发**：生成**中文核对摘要** + **零歧义英文执行 Prompt**（含目标、约束、红线、实施步骤与自检验收标准），支持一键复制、导出 `.md` / `.json` 以及二次微调。

---

## 支持的 AI API

Jennie 内置零依赖通用客户端，覆盖三大主流协议与 12 个预设服务商：

- **OpenAI 兼容协议 (`/chat/completions`)**：OpenAI（GPT-4.1 / GPT-4o / o3 / o4-mini）、DeepSeek、OpenRouter、xAI Grok、阿里通义千问（DashScope）、Moonshot Kimi、智谱 GLM、硅基流动（SiliconFlow）、Ollama / LM Studio / vLLM 等本地模型，以及任意中转站（One API / New API 等）；
- **Google Gemini 原生协议**：Google AI Studio 官方及兼容反代；
- **Anthropic Claude 原生协议 (`/v1/messages`)**：Claude Sonnet / Opus / Haiku 及兼容网关。

---

## 快速开始

### 方式一：运行桌面版
- 直接打开打包好的 `dist/Jennie.app`（macOS），或运行：
```bash
python3 desktop.py
```

### 方式二：零依赖浏览器版（仅需 Python 3 标准库）
```bash
python3 app.py
```
启动后会自动打开 `http://127.0.0.1:8765`（端口占用会自动顺延）。也支持双击 `start.command` 启动。

---

## 配置 AI 模型

打开右上角 **「设置」 → 「AI 模型」**：
- 选择任意 **AI 服务商**（或选择 **「自定义 / 中转站」** 手动指定接口协议与 API 地址）；
- 填写对应的 **API Key**（桌面版安全存入 macOS 钥匙串 / Windows 凭据管理器；Ollama 等本地服务可留空）；
- 点击 **「拉取可用模型」** 实时获取模型列表，或输入任意自定义模型 ID；
- 点击 **「测试连接」** 验证通过后保存即可使用。

> 浏览器版也支持 `.env` 或环境变量配置：`AI_PROVIDER`、`AI_API_FORMAT`、`AI_API_KEY`、`AI_BASE_URL`、`AI_MODEL`、`AI_PROXY_URL`（同时兼容 `GEMINI_API_KEY`、`OPENAI_API_KEY`、`ANTHROPIC_API_KEY`）。

---

## 运行测试与打包

```bash
python3 -m unittest discover -s tests -v
python3 scripts/build.py --app-only
```
