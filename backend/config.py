"""Shared settings with multi-provider AI API support.

The desktop process explicitly selects an OS credential store.
"""

from __future__ import annotations

import json
import os
import sys
import threading
from pathlib import Path
from typing import Any, Dict, List, Optional, Protocol
from urllib.parse import urlsplit

from . import VERSION
from .files import write_json

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
CONFIG_PATH = DATA_DIR / "config.json"

DEFAULT_PROVIDER = "gemini"
DEFAULT_API_FORMAT = "gemini"
DEFAULT_BASE_URL = "https://generativelanguage.googleapis.com"
DEFAULT_MODEL = "gemini-3.8-flash"

API_FORMATS: List[Dict[str, str]] = [
    {"id": "openai", "label": "OpenAI 兼容协议 (/chat/completions)"},
    {"id": "gemini", "label": "Google Gemini 原生协议"},
    {"id": "anthropic", "label": "Anthropic Claude 原生协议 (/v1/messages)"},
]
VALID_API_FORMATS = {item["id"] for item in API_FORMATS}

PROVIDERS: List[Dict[str, Any]] = [
    {
        "id": "gemini",
        "label": "Google Gemini",
        "short_label": "Gemini",
        "api_format": "gemini",
        "base_url": "https://generativelanguage.googleapis.com",
        "default_model": "gemini-3.8-flash",
        "requires_api_key": True,
        "key_placeholder": "输入 Google AI Studio API Key",
        "models": [
            {"id": "gemini-3.8-flash", "label": "Gemini 3.8 Flash"},
            {"id": "gemini-4-neon", "label": "Gemini 4 Neon"},
            {"id": "gemini-4-carbon", "label": "Gemini 4 Carbon"},
            {"id": "gemini-3.1-pro-preview", "label": "Gemini 3.1 Pro Preview"},
            {"id": "gemini-2.5-pro", "label": "Gemini 2.5 Pro"},
            {"id": "gemini-2.5-flash", "label": "Gemini 2.5 Flash"},
        ],
    },
    {
        "id": "openai",
        "label": "OpenAI",
        "short_label": "OpenAI",
        "api_format": "openai",
        "base_url": "https://api.openai.com/v1",
        "default_model": "gpt-4.1",
        "requires_api_key": True,
        "key_placeholder": "输入 OpenAI API Key (sk-...)",
        "models": [
            {"id": "gpt-4.1", "label": "GPT-4.1"},
            {"id": "gpt-4.1-mini", "label": "GPT-4.1 Mini"},
            {"id": "gpt-4o", "label": "GPT-4o"},
            {"id": "o4-mini", "label": "o4-mini"},
            {"id": "o3", "label": "o3"},
        ],
    },
    {
        "id": "anthropic",
        "label": "Anthropic Claude",
        "short_label": "Claude",
        "api_format": "anthropic",
        "base_url": "https://api.anthropic.com",
        "default_model": "claude-sonnet-4-5",
        "requires_api_key": True,
        "key_placeholder": "输入 Anthropic API Key (sk-ant-...)",
        "models": [
            {"id": "claude-sonnet-4-5", "label": "Claude Sonnet 4.5"},
            {"id": "claude-opus-4-1", "label": "Claude Opus 4.1"},
            {"id": "claude-3-7-sonnet-latest", "label": "Claude 3.7 Sonnet"},
            {"id": "claude-3-5-haiku-latest", "label": "Claude 3.5 Haiku"},
        ],
    },
    {
        "id": "deepseek",
        "label": "DeepSeek",
        "short_label": "DeepSeek",
        "api_format": "openai",
        "base_url": "https://api.deepseek.com/v1",
        "default_model": "deepseek-chat",
        "requires_api_key": True,
        "key_placeholder": "输入 DeepSeek API Key (sk-...)",
        "models": [
            {"id": "deepseek-chat", "label": "DeepSeek-V3 (deepseek-chat)"},
            {"id": "deepseek-reasoner", "label": "DeepSeek-R1 (deepseek-reasoner)"},
        ],
    },
    {
        "id": "openrouter",
        "label": "OpenRouter",
        "short_label": "OpenRouter",
        "api_format": "openai",
        "base_url": "https://openrouter.ai/api/v1",
        "default_model": "openai/gpt-4.1",
        "requires_api_key": True,
        "key_placeholder": "输入 OpenRouter API Key (sk-or-...)",
        "models": [
            {"id": "openai/gpt-4.1", "label": "OpenAI GPT-4.1"},
            {"id": "anthropic/claude-sonnet-4.5", "label": "Claude Sonnet 4.5"},
            {"id": "google/gemini-2.5-pro", "label": "Gemini 2.5 Pro"},
            {"id": "deepseek/deepseek-chat-v3-0324", "label": "DeepSeek V3"},
        ],
    },
    {
        "id": "xai",
        "label": "xAI Grok",
        "short_label": "Grok",
        "api_format": "openai",
        "base_url": "https://api.x.ai/v1",
        "default_model": "grok-3",
        "requires_api_key": True,
        "key_placeholder": "输入 xAI API Key",
        "models": [
            {"id": "grok-3", "label": "Grok 3"},
            {"id": "grok-3-mini", "label": "Grok 3 Mini"},
        ],
    },
    {
        "id": "qwen",
        "label": "阿里通义千问 (DashScope)",
        "short_label": "Qwen",
        "api_format": "openai",
        "base_url": "https://dashscope.aliyuncs.com/compatible-mode/v1",
        "default_model": "qwen-max",
        "requires_api_key": True,
        "key_placeholder": "输入 DashScope API Key (sk-...)",
        "models": [
            {"id": "qwen-max", "label": "Qwen Max"},
            {"id": "qwen-plus", "label": "Qwen Plus"},
            {"id": "qwq-plus", "label": "QwQ Plus"},
            {"id": "qwen-turbo", "label": "Qwen Turbo"},
        ],
    },
    {
        "id": "moonshot",
        "label": "Moonshot Kimi",
        "short_label": "Kimi",
        "api_format": "openai",
        "base_url": "https://api.moonshot.cn/v1",
        "default_model": "kimi-latest",
        "requires_api_key": True,
        "key_placeholder": "输入 Moonshot API Key (sk-...)",
        "models": [
            {"id": "kimi-latest", "label": "Kimi Latest"},
            {"id": "moonshot-v1-auto", "label": "Moonshot v1 Auto"},
            {"id": "moonshot-v1-32k", "label": "Moonshot v1 32K"},
        ],
    },
    {
        "id": "zhipu",
        "label": "智谱 GLM",
        "short_label": "GLM",
        "api_format": "openai",
        "base_url": "https://open.bigmodel.cn/api/paas/v4",
        "default_model": "glm-4-plus",
        "requires_api_key": True,
        "key_placeholder": "输入智谱 API Key",
        "models": [
            {"id": "glm-4-plus", "label": "GLM-4 Plus"},
            {"id": "glm-4-air", "label": "GLM-4 Air"},
            {"id": "glm-z1-air", "label": "GLM-Z1 Air"},
        ],
    },
    {
        "id": "siliconflow",
        "label": "硅基流动 (SiliconFlow)",
        "short_label": "SiliconFlow",
        "api_format": "openai",
        "base_url": "https://api.siliconflow.cn/v1",
        "default_model": "deepseek-ai/DeepSeek-V3",
        "requires_api_key": True,
        "key_placeholder": "输入 SiliconFlow API Key (sk-...)",
        "models": [
            {"id": "deepseek-ai/DeepSeek-V3", "label": "DeepSeek-V3"},
            {"id": "deepseek-ai/DeepSeek-R1", "label": "DeepSeek-R1"},
            {"id": "Qwen/Qwen2.5-72B-Instruct", "label": "Qwen 2.5 72B"},
        ],
    },
    {
        "id": "ollama",
        "label": "Ollama / 本地模型",
        "short_label": "Ollama",
        "api_format": "openai",
        "base_url": "http://127.0.0.1:11434/v1",
        "default_model": "qwen2.5:14b",
        "requires_api_key": False,
        "key_placeholder": "本地模型可留空，或填写自定义 Token",
        "models": [
            {"id": "qwen2.5:14b", "label": "Qwen 2.5 14B"},
            {"id": "qwen2.5-coder:14b", "label": "Qwen 2.5 Coder 14B"},
            {"id": "llama3.3", "label": "Llama 3.3"},
            {"id": "deepseek-r1:14b", "label": "DeepSeek-R1 14B"},
        ],
    },
    {
        "id": "custom",
        "label": "自定义 / 中转站（任意 AI API）",
        "short_label": "自定义",
        "api_format": "openai",
        "base_url": "",
        "default_model": "",
        "requires_api_key": False,
        "key_placeholder": "输入 API Key（本地服务可留空）",
        "models": [],
    },
]

PROVIDERS_BY_ID: Dict[str, Dict[str, Any]] = {p["id"]: p for p in PROVIDERS}
RECOMMENDED_MODELS = PROVIDERS_BY_ID[DEFAULT_PROVIDER]["models"]

_LOCK = threading.RLock()


class KeyStore(Protocol):
    def read(self) -> str: ...
    def write(self, secret: str) -> None: ...


_key_store: Optional[KeyStore] = None


def desktop_directory() -> Path:
    if sys.platform == "darwin":
        return Path.home() / "Library" / "Application Support" / "Jennie"
    if sys.platform == "win32":
        return Path(os.getenv("LOCALAPPDATA") or (Path.home() / "AppData" / "Local")) / "Jennie"
    return Path(os.getenv("XDG_CONFIG_HOME") or (Path.home() / ".config")) / "Jennie"


def use_desktop(store: KeyStore, directory: Optional[Path] = None) -> None:
    """Called once, before creating the desktop window or starting any workers."""
    global _key_store, DATA_DIR, CONFIG_PATH
    _key_store = store
    DATA_DIR = directory or desktop_directory()
    CONFIG_PATH = DATA_DIR / "config.json"


def load_dotenv() -> None:
    """Only the optional source web server reads the project's .env file."""
    allowed = {
        "AI_PROVIDER", "AI_API_FORMAT", "AI_API_KEY", "AI_BASE_URL", "AI_MODEL", "AI_PROXY_URL",
        "GEMINI_API_KEY", "GEMINI_BASE_URL", "GEMINI_MODEL", "GEMINI_PROXY_URL",
        "OPENAI_API_KEY", "OPENAI_BASE_URL", "ANTHROPIC_API_KEY", "ANTHROPIC_BASE_URL",
    }
    try:
        lines = (BASE_DIR / ".env").read_text(encoding="utf-8").splitlines()
    except (OSError, UnicodeError):
        return
    for line in lines:
        key, _, value = line.partition("=")
        if key.strip() in allowed:
            os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


class SettingsError(Exception):
    """A readable recovery instruction, never the credentials themselves."""


def is_loopback_url(url: str) -> bool:
    try:
        host = urlsplit(url).hostname
    except ValueError:
        return False
    return host in ("127.0.0.1", "::1", "localhost")


def validate_url(value: str, *, proxy: bool = False, default_url: str = DEFAULT_BASE_URL) -> str:
    label = "代理地址" if proxy else "API 地址"
    value = value.strip().rstrip("/")
    if not value:
        if proxy:
            return ""
        if default_url:
            return default_url.rstrip("/")
        raise SettingsError("请填写完整的 API 地址。")
    try:
        parts = urlsplit(value)
        host = parts.hostname
        port = parts.port
    except ValueError:
        raise SettingsError(f"{label}的主机名或端口无效。") from None
    if (not host or parts.scheme not in ("https", "http") or port == 0
            or parts.username is not None or parts.query or parts.fragment
            or any(c.isspace() or c == "\\" for c in value)):
        raise SettingsError(f"{label}需要完整的 HTTP(S) 地址，不能包含凭据、空格、查询或锚点。")
    if not proxy and parts.scheme == "http" and host not in ("127.0.0.1", "::1", "localhost"):
        raise SettingsError("远程 API 地址请使用 HTTPS。本机服务可使用 http://127.0.0.1。")
    return value


def _timeout(value: Any) -> int:
    try:
        return min(300, max(15, int(value)))
    except (TypeError, ValueError, OverflowError):
        return 90


def get_provider_meta(provider_id: str) -> Dict[str, Any]:
    return PROVIDERS_BY_ID.get(provider_id, PROVIDERS_BY_ID["custom"])


def infer_provider(base_url: str, api_format: str = "") -> str:
    if not base_url.strip():
        return api_format if api_format in VALID_API_FORMATS else DEFAULT_PROVIDER
    try:
        address = urlsplit(base_url.strip())
        if is_loopback_url(base_url) and address.port == 11434:
            return "ollama"
        for preset in PROVIDERS:
            if preset["id"] not in ("custom", "ollama") and address.hostname == urlsplit(preset["base_url"]).hostname:
                return preset["id"]
    except ValueError:
        pass
    return "custom"


def _disk() -> Dict[str, Any]:
    try:
        config = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
        if isinstance(config, dict):
            return config
    except FileNotFoundError:
        return {}
    except (OSError, ValueError):
        pass
    raise SettingsError("无法读取本机 config.json，请先备份并检查文件格式和权限。")


def _sanitize_models_list(raw: Any) -> List[Dict[str, str]]:
    if not isinstance(raw, list):
        return []
    cleaned: List[Dict[str, str]] = []
    seen: set[str] = set()
    for item in raw:
        if not isinstance(item, dict):
            continue
        mid = str(item.get("id") or "").strip()
        if not mid or mid in seen or len(mid) > 200:
            continue
        seen.add(mid)
        label = str(item.get("label") or mid).strip()[:200]
        cleaned.append({"id": mid, "label": label})
        if len(cleaned) >= 80:
            break
    return cleaned


def _disk_profiles(disk: Dict[str, Any]) -> Dict[str, Dict[str, Any]]:
    raw = disk.get("profiles")
    if not isinstance(raw, dict):
        return {}
    out: Dict[str, Dict[str, Any]] = {}
    for pid, entry in raw.items():
        if pid in PROVIDERS_BY_ID and isinstance(entry, dict):
            out[pid] = dict(entry)
    return out


def _read_provider_secret(provider: str, entry: Dict[str, Any], *, allow_legacy: bool = False) -> str:
    if _key_store is not None:
        if not entry.get("base_url") or entry.get("uses_system_key") is False:
            return ""
        if hasattr(_key_store, "read_provider"):
            secret = _key_store.read_provider(provider)
            if secret:
                return secret
            return _key_store.read() if allow_legacy else ""
        return _key_store.read() if allow_legacy else ""
    return str(entry.get("api_key") or "").strip()


def _write_provider_secret(provider: str, secret: str) -> None:
    if _key_store is None:
        return
    if hasattr(_key_store, "write_provider"):
        _key_store.write_provider(provider, secret)
    else:
        _key_store.write(secret)


def _secret(disk: Dict[str, Any]) -> str:
    provider = str(disk.get("provider") or "").strip().lower()
    if provider not in PROVIDERS_BY_ID:
        disk_base = str(disk.get("base_url") or "").strip().rstrip("/")
        provider = infer_provider(disk_base) if disk_base else _environment_target()[0]
    return _read_provider_secret(provider, disk, allow_legacy=True)


def _env(name: str) -> str:
    return os.environ.get(name, "").strip()


def _environment_target() -> tuple[str, str]:
    """Bind a generic environment key to its original provider and URL."""
    provider = _env("AI_PROVIDER").lower()
    base = _env("AI_BASE_URL")
    if provider not in PROVIDERS_BY_ID:
        if base:
            provider = infer_provider(base, _env("AI_API_FORMAT").lower())
        else:
            provider = next((p for p in ("gemini", "openai", "anthropic")
                             if _env(p.upper() + "_API_KEY") or _env(p.upper() + "_BASE_URL")),
                            DEFAULT_PROVIDER)
    return provider, (base or _provider_url(provider)).rstrip("/")


def _provider_url(provider: str) -> str:
    if provider in ("gemini", "openai", "anthropic"):
        override = _env(provider.upper() + "_BASE_URL")
        if override:
            return override.rstrip("/")
    return get_provider_meta(provider)["base_url"]


def _env_fallback_key(provider: str, base_url: str) -> str:
    if not base_url:
        return ""
    if (provider, base_url) == _environment_target() and _env("AI_API_KEY"):
        return _env("AI_API_KEY")
    if provider in ("gemini", "openai", "anthropic") and base_url == _provider_url(provider):
        return _env(provider.upper() + "_API_KEY")
    return ""


def _configured(disk: Dict[str, Any], secret: str) -> Dict[str, Any]:
    env_provider, env_base = _environment_target()
    provider = str(disk.get("provider") or "").strip().lower()
    disk_base = str(disk.get("base_url") or "").strip().rstrip("/")
    if provider not in PROVIDERS_BY_ID:
        provider = infer_provider(disk_base) if disk_base else env_provider
    meta = get_provider_meta(provider)
    base_url = disk_base or (env_base if provider == env_provider else _provider_url(provider))
    matches_env = (provider, base_url) == (env_provider, env_base)
    raw_format = str(disk.get("api_format") or (_env("AI_API_FORMAT") if matches_env else "")).strip().lower()
    api_format = raw_format if raw_format in VALID_API_FORMATS else meta["api_format"]
    raw_model = str(disk.get("model") or (_env("AI_MODEL") if matches_env else "")
                    or (_env("GEMINI_MODEL") if provider == "gemini" else "")
                    or meta["default_model"]).strip()
    if api_format == "gemini":
        raw_model = raw_model.removeprefix("models/")
    proxy = _env("AI_PROXY_URL") or (_env("GEMINI_PROXY_URL") if provider == "gemini" else "")
    return {
        "provider": provider,
        "api_format": api_format,
        "api_key": secret or _env_fallback_key(provider, base_url),
        "base_url": base_url,
        "model": raw_model,
        "proxy_url": str(disk.get("proxy_url", proxy) or "").strip().rstrip("/"),
        "timeout_sec": _timeout(disk.get("timeout_sec")),
    }


def load_config() -> Dict[str, Any]:
    with _LOCK:
        disk = _disk()
        return _configured(disk, _secret(disk))


def updated_config(current: Dict[str, Any], updates: Dict[str, Any]) -> Dict[str, Any]:
    """Validate the very same settings for fetching, testing, importing and saving."""
    cfg = dict(current)

    if "provider" in updates:
        provider = str(updates.get("provider") or "").strip().lower()
        if provider not in PROVIDERS_BY_ID:
            raise SettingsError("不支持的 AI 服务商选项。")
        cfg["provider"] = provider
        if "api_format" not in updates:
            cfg["api_format"] = PROVIDERS_BY_ID[provider]["api_format"]
    elif cfg.get("provider") not in PROVIDERS_BY_ID:
        cfg["provider"] = infer_provider(str(cfg.get("base_url") or ""), str(cfg.get("api_format") or ""))

    meta = get_provider_meta(cfg["provider"])

    if cfg["provider"] != current.get("provider"):
        cfg["base_url"] = meta["base_url"]
        cfg["model"] = meta["default_model"]

    if "api_format" in updates and str(updates.get("api_format") or "").strip():
        api_format = str(updates["api_format"]).strip().lower()
        if api_format not in VALID_API_FORMATS:
            raise SettingsError("不支持的接口协议类型。")
        cfg["api_format"] = api_format
    elif cfg.get("api_format") not in VALID_API_FORMATS:
        cfg["api_format"] = meta["api_format"]

    for field in ("base_url", "model", "proxy_url", "timeout_sec"):
        if field in updates:
            cfg[field] = updates[field]

    default_url = meta["base_url"]
    cfg["base_url"] = validate_url(str(cfg.get("base_url") or ""), default_url=default_url)
    cfg["proxy_url"] = validate_url(str(cfg.get("proxy_url") or ""), proxy=True)

    raw_model = str(cfg.get("model") or "").strip()
    if cfg["api_format"] == "gemini":
        raw_model = raw_model.removeprefix("models/")
    cfg["model"] = raw_model or meta["default_model"] or DEFAULT_MODEL
    cfg["timeout_sec"] = _timeout(cfg.get("timeout_sec"))

    key = str(updates.get("api_key") or "").strip()
    if updates.get("clear_api_key"):
        cfg["api_key"] = ""
    elif key and not key.startswith("••••"):
        if not key.isascii() or not key.isprintable() or len(key) > 1024:
            raise SettingsError("API Key 格式不正确，请检查是否包含空白或特殊字符。")
        cfg["api_key"] = key
    elif cfg["api_key"] and (cfg["provider"] != current.get("provider")
                             or cfg["base_url"] != str(current.get("base_url") or "").rstrip("/")):
        # Never forward an existing user's secret when switching API endpoints.
        if is_loopback_url(cfg["base_url"]):
            cfg["api_key"] = ""
        else:
            raise SettingsError("更换 API 地址或服务商时，请重新输入对应的 API Key，或先移除已保存的密钥。")
    return cfg


def resolve_config_for_request(updates: Dict[str, Any]) -> Dict[str, Any]:
    """Resolve config for testing/fetching models, using a provider's own saved profile if switching."""
    with _LOCK:
        disk = _disk()
        active_secret = _secret(disk)
        current = _configured(disk, active_secret)
        target_provider = str(updates.get("provider") or "").strip().lower()
        if target_provider and target_provider != current.get("provider") and target_provider in PROVIDERS_BY_ID:
            profiles = _disk_profiles(disk)
            if target_provider in profiles:
                entry = profiles[target_provider]
                entry_with_provider = {**entry, "provider": target_provider}
                saved_secret = _read_provider_secret(target_provider, entry_with_provider, allow_legacy=False)
                current = _configured(entry_with_provider, saved_secret)
        return updated_config(current, updates)


def save_config(updates: Dict[str, Any]) -> Dict[str, Any]:
    with _LOCK:
        disk = _disk()
        profiles = _disk_profiles(disk)
        active_provider = str(disk.get("provider") or "").strip().lower()
        if active_provider not in PROVIDERS_BY_ID:
            disk_base = str(disk.get("base_url") or "").strip().rstrip("/")
            active_provider = infer_provider(disk_base) if disk_base else _environment_target()[0]

        # Preserve existing active config as a profile entry before updating.
        if disk.get("base_url") and active_provider in PROVIDERS_BY_ID and active_provider not in profiles:
            existing_entry = {k: v for k, v in disk.items() if k != "profiles"}
            profiles[active_provider] = existing_entry

        target_provider = str(updates.get("provider") or "").strip().lower()
        switching_to_saved = (
            bool(target_provider)
            and target_provider != active_provider
            and target_provider in profiles
        )
        if switching_to_saved:
            base_disk = {**profiles[target_provider], "provider": target_provider}
            previous_secret = _read_provider_secret(target_provider, base_disk, allow_legacy=False)
        else:
            base_disk = disk
            previous_secret = _secret(disk)

        current = _configured(base_disk, previous_secret)
        cfg = updated_config(current, updates)
        final_provider = cfg["provider"]
        incoming = str(updates.get("api_key") or "").strip()
        # Environment credentials are read-only fallbacks, never copied to disk.
        secret = previous_secret
        if updates.get("clear_api_key"):
            secret = ""
        elif incoming and not incoming.startswith("••••"):
            secret = cfg["api_key"]
        elif not cfg["api_key"] and previous_secret:
            # Switched to a keyless local endpoint: clear stored secret to avoid mismatch.
            secret = ""

        fetched_models = _sanitize_models_list(updates.get("models")) if "models" in updates else _sanitize_models_list(
            profiles.get(final_provider, {}).get("models")
        )
        profile_entry: Dict[str, Any] = {k: v for k, v in cfg.items() if k != "api_key"}
        if fetched_models:
            profile_entry["models"] = fetched_models
        if _key_store is None:
            profile_entry["api_key"] = secret
        else:
            profile_entry["uses_system_key"] = bool(secret)

        profiles[final_provider] = profile_entry
        to_write: Dict[str, Any] = {k: v for k, v in profile_entry.items() if k != "models"}
        to_write["profiles"] = profiles

        prev_provider_secret = _read_provider_secret(
            final_provider,
            profiles.get(final_provider, {}),
            allow_legacy=(final_provider == active_provider),
        ) if not switching_to_saved else previous_secret
        wrote_key = False
        if _key_store is not None:
            if secret != prev_provider_secret or (updates.get("clear_api_key") and previous_secret):
                _write_provider_secret(final_provider, secret)
                if updates.get("clear_api_key") and hasattr(_key_store, "write_provider") and final_provider == active_provider:
                    _key_store.write("")
                wrote_key = True
        try:
            write_json(CONFIG_PATH, to_write)
        except OSError:
            if _key_store is not None and wrote_key:
                _write_provider_secret(final_provider, prev_provider_secret)
            raise SettingsError("配置写入失败，请检查磁盘空间和用户目录权限。") from None
        return _configured(to_write, secret)


def switch_profile(provider: str, model: str = "") -> Dict[str, Any]:
    """Switch active provider/model using that provider's own saved profile (or keyless/env defaults)."""
    provider_id = str(provider or "").strip().lower()
    if provider_id not in PROVIDERS_BY_ID:
        raise SettingsError("不支持的 AI 服务商选项。")
    with _LOCK:
        disk = _disk()
        profiles = _disk_profiles(disk)
        active_provider = str(disk.get("provider") or "").strip().lower()
        if disk.get("base_url") and active_provider in PROVIDERS_BY_ID and active_provider not in profiles:
            profiles[active_provider] = {k: v for k, v in disk.items() if k != "profiles"}

        meta = get_provider_meta(provider_id)
        if provider_id in profiles:
            entry = {**profiles[provider_id], "provider": provider_id}
            secret = _read_provider_secret(provider_id, entry, allow_legacy=(provider_id == active_provider))
            cfg = _configured(entry, secret)
        else:
            entry = {
                "provider": provider_id,
                "api_format": meta["api_format"],
                "base_url": _provider_url(provider_id),
                "model": meta["default_model"],
            }
            secret = ""
            cfg = _configured(entry, secret)
            if not config_is_ready(cfg):
                raise SettingsError(f"{meta['label']} 尚未配置 API Key，请先在设置中填写并保存。")

        next_model = str(model or "").strip()
        if next_model:
            if cfg["api_format"] == "gemini":
                next_model = next_model.removeprefix("models/")
            cfg["model"] = next_model

        profile_entry: Dict[str, Any] = {k: v for k, v in cfg.items() if k != "api_key"}
        saved_models = _sanitize_models_list(profiles.get(provider_id, {}).get("models"))
        if saved_models:
            profile_entry["models"] = saved_models
        if _key_store is None:
            profile_entry["api_key"] = secret
        else:
            profile_entry["uses_system_key"] = bool(secret)

        profiles[provider_id] = profile_entry
        to_write: Dict[str, Any] = {k: v for k, v in profile_entry.items() if k != "models"}
        to_write["profiles"] = profiles
        try:
            write_json(CONFIG_PATH, to_write)
        except OSError:
            raise SettingsError("配置写入失败，请检查磁盘空间和用户目录权限。") from None
        return _configured(to_write, secret)


def _merge_provider_models(meta: Dict[str, Any], saved_models: List[Dict[str, str]], active_model: str) -> List[Dict[str, str]]:
    merged: List[Dict[str, str]] = []
    seen: set[str] = set()
    for item in list(meta.get("models") or []) + list(saved_models):
        mid = str(item.get("id") or "").strip()
        if not mid or mid in seen:
            continue
        seen.add(mid)
        merged.append({"id": mid, "label": str(item.get("label") or mid)})
    if active_model and active_model not in seen:
        merged.insert(0, {"id": active_model, "label": active_model})
    return merged


def _public_profiles(active_cfg: Dict[str, Any]) -> List[Dict[str, Any]]:
    try:
        disk = _disk()
    except SettingsError:
        disk = {}
    profiles = _disk_profiles(disk)
    active_provider = active_cfg.get("provider", DEFAULT_PROVIDER)
    ordered_ids: List[str] = [active_provider]
    for pid in profiles:
        if pid not in ordered_ids:
            ordered_ids.append(pid)
    # Include any env-configured provider or local Ollama if ready so users can switch quickly.
    for p in PROVIDERS:
        pid = p["id"]
        if pid in ordered_ids:
            continue
        if pid == "ollama" or _env_fallback_key(pid, _provider_url(pid)):
            ordered_ids.append(pid)

    result: List[Dict[str, Any]] = []
    for pid in ordered_ids:
        meta = get_provider_meta(pid)
        if pid == active_provider:
            cfg = active_cfg
            saved_models = _sanitize_models_list(profiles.get(pid, {}).get("models"))
        elif pid in profiles:
            entry = {**profiles[pid], "provider": pid}
            secret = _read_provider_secret(pid, entry, allow_legacy=False)
            cfg = _configured(entry, secret)
            saved_models = _sanitize_models_list(entry.get("models"))
        else:
            cfg = _configured({"provider": pid, "base_url": _provider_url(pid)}, "")
            saved_models = []
        result.append({
            "provider": pid,
            "label": meta["label"],
            "short_label": meta["short_label"],
            "api_format": cfg.get("api_format", meta["api_format"]),
            "base_url": cfg.get("base_url", meta["base_url"]),
            "model": cfg.get("model", meta["default_model"]),
            "proxy_url": cfg.get("proxy_url", ""),
            "timeout_sec": cfg.get("timeout_sec", 90),
            "has_api_key": bool(cfg.get("api_key")),
            "requires_api_key": not is_loopback_url(cfg.get("base_url", "")),
            "is_ready": config_is_ready(cfg),
            "api_key_masked": mask_api_key(cfg.get("api_key", "")),
            "is_active": pid == active_provider,
            "models": _merge_provider_models(meta, saved_models, cfg.get("model", "")),
        })
    return result


def mask_api_key(api_key: str) -> str:
    if not api_key:
        return ""
    return "••••" + (api_key[-4:] if len(api_key) > 8 else "")


def config_is_ready(cfg: Dict[str, Any]) -> bool:
    return bool(cfg.get("model") and cfg.get("base_url")
                and (cfg.get("api_key") or is_loopback_url(cfg["base_url"])))


def public_config(cfg: Dict[str, Any]) -> Dict[str, Any]:
    provider = cfg.get("provider", DEFAULT_PROVIDER)
    meta = get_provider_meta(provider)
    saved_profiles = _public_profiles(cfg)
    active_profile = next((p for p in saved_profiles if p["provider"] == provider), None)
    return {
        "version": VERSION,
        "provider": provider,
        "provider_label": meta["label"],
        "provider_short_label": meta["short_label"],
        "api_format": cfg.get("api_format", meta["api_format"]),
        "requires_api_key": not is_loopback_url(cfg.get("base_url", "")),
        "has_api_key": bool(cfg.get("api_key")),
        "is_ready": config_is_ready(cfg),
        "api_key_masked": mask_api_key(cfg.get("api_key", "")),
        "key_storage": getattr(_key_store, "storage_type", "system") if _key_store is not None else "file",
        "base_url": cfg.get("base_url", DEFAULT_BASE_URL),
        "model": cfg.get("model", DEFAULT_MODEL),
        "proxy_url": cfg.get("proxy_url", ""),
        "timeout_sec": cfg.get("timeout_sec", 90),
        "recommended_models": active_profile["models"] if active_profile else meta["models"],
        "saved_profiles": saved_profiles,
        "providers": PROVIDERS,
        "api_formats": API_FORMATS,
    }
