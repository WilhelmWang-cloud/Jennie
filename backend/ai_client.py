"""Zero-dependency universal AI REST API client (OpenAI-compatible, Gemini, Anthropic)."""

from __future__ import annotations

import http.client
import json
import os
import re
import socket
import ssl
import sys
import urllib.error
import urllib.parse
import urllib.request
from typing import Any, Dict, List, Optional, Tuple

from . import APP_NAME, VERSION


class AIAPIError(Exception):
    """Structured error raised when calling any AI provider API fails."""

    def __init__(self, message: str, status_code: int = 500, detail: str = "") -> None:
        super().__init__(message)
        self.message = message
        self.status_code = status_code
        self.detail = detail


# Backward-compatible alias
GeminiAPIError = AIAPIError

_USER_AGENT = f"{APP_NAME}/{VERSION}"


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        # API credentials must never be forwarded to a redirected host.
        return None


def _sanitize_error(text: str, api_key: str = "") -> str:
    cleaned = str(text or "").strip()
    if api_key:
        cleaned = cleaned.replace(api_key, "[已隐藏]")
    return cleaned[:240]


def _resolve_proxies(proxy_url: str, target_url: str = "") -> Optional[Dict[str, str]]:
    if target_url and _is_loopback(target_url):
        # Never route local loopback services (e.g. Ollama) through an HTTP proxy.
        return {}
    if proxy_url:
        return {"http": proxy_url, "https": proxy_url}
    # Filter OS/env proxies so unsupported schemes (e.g. socks5:// on macOS) cannot crash urllib.
    try:
        system_proxies = urllib.request.getproxies()
    except Exception:
        return {}
    filtered: Dict[str, str] = {}
    for scheme in ("http", "https"):
        candidate = str(system_proxies.get(scheme) or "").strip()
        if candidate.lower().startswith(("http://", "https://")):
            filtered[scheme] = candidate
    return filtered


def _create_ssl_context() -> ssl.SSLContext:
    try:
        ssl_context = ssl.create_default_context()
    except FileNotFoundError:
        # Some patched Python runtimes (e.g. Codex Python) read an auxiliary PEM next to
        # ssl.py inside SSLContext.__new__, which PyInstaller does not bundle into PYZ.
        ssl_context = ssl._SSLContext.__new__(ssl.SSLContext, ssl.PROTOCOL_TLS_CLIENT)
        ssl_context.verify_mode = ssl.CERT_REQUIRED
        ssl_context.check_hostname = True
        ssl_context.load_default_certs(ssl.Purpose.SERVER_AUTH)
    if getattr(sys, "frozen", False):
        try:
            import certifi
            cafile = certifi.where()
            if cafile and os.path.isfile(cafile):
                ssl_context.load_verify_locations(cafile=cafile)
        except Exception:
            pass
    return ssl_context


def _build_opener(proxy_url: str = "", target_url: str = "") -> urllib.request.OpenerDirector:
    handlers: List[Any] = [_NoRedirect()]
    proxies = _resolve_proxies(proxy_url, target_url)
    handlers.append(urllib.request.ProxyHandler(proxies))
    handlers.append(urllib.request.HTTPSHandler(context=_create_ssl_context()))
    return urllib.request.build_opener(*handlers)


def _strip_thinking_tags(text: str) -> str:
    """Remove <think>...</think> reasoning blocks emitted by some reasoning models."""
    cleaned = re.sub(r"<think>.*?</think>", "", text, flags=re.DOTALL | re.IGNORECASE)
    return cleaned.strip()


def parse_json_payload(raw_text: str) -> Dict[str, Any]:
    """Robustly parse a JSON object from AI output (handles think tags & code fences)."""
    text = _strip_thinking_tags(raw_text)
    try:
        parsed = json.loads(text)
        if isinstance(parsed, dict):
            return parsed
    except json.JSONDecodeError:
        pass

    fence_match = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", text, flags=re.DOTALL)
    if fence_match:
        try:
            parsed = json.loads(fence_match.group(1))
            if isinstance(parsed, dict):
                return parsed
        except json.JSONDecodeError:
            pass

    start = text.find("{")
    end = text.rfind("}")
    if start != -1 and end > start:
        try:
            parsed = json.loads(text[start : end + 1])
            if isinstance(parsed, dict):
                return parsed
        except json.JSONDecodeError:
            pass

    raise AIAPIError(
        "模型返回格式不是有效的 JSON，请重试或切换其他模型。",
        status_code=502,
        detail=text[:500],
    )


def _friendly_http_error(code: int, err_body: str, provider_label: str = "AI API") -> str:
    extracted_msg = ""
    try:
        err_json = json.loads(err_body)
        if isinstance(err_json.get("error"), dict):
            extracted_msg = str(err_json["error"].get("message") or "")
        elif isinstance(err_json.get("error"), str):
            extracted_msg = err_json["error"]
        elif isinstance(err_json.get("message"), str):
            extracted_msg = err_json["message"]
    except Exception:
        pass

    if 300 <= code < 400:
        return "API 地址发生重定向，已停止请求。请直接填写最终的 API 地址。"
    if code == 400:
        return f"请求参数错误（400）：{extracted_msg or '请检查模型名称、协议类型或请求参数。'}"
    if code in (401, 403):
        return f"API Key 鉴权失败（{code}）：{extracted_msg or '请确认 API Key 正确且具备该模型的调用权限。'}"
    if code == 404:
        return f"模型或接口路径不存在（404）：{extracted_msg or '请检查 API 地址、协议类型与模型 ID，或点击「拉取可用模型」。'}"
    if code == 429:
        return f"触发频率/配额限制（429）：{extracted_msg or '请稍后再试，或切换到其他可用模型。'}"
    return f"{provider_label} 返回错误（HTTP {code}）{('：' + extracted_msg[:240]) if extracted_msg else ''}"


def _send_json_request(
    *,
    url: str,
    method: str,
    headers: Dict[str, str],
    body: Optional[Dict[str, Any]],
    api_key: str,
    proxy_url: str,
    timeout_sec: int,
    provider_label: str,
) -> Dict[str, Any]:
    encoded = json.dumps(body, ensure_ascii=False).encode("utf-8") if body is not None else None
    req_headers = {"User-Agent": _USER_AGENT, **headers}
    if encoded is not None:
        req_headers.setdefault("Content-Type", "application/json; charset=utf-8")

    req = urllib.request.Request(url=url, data=encoded, method=method, headers=req_headers)

    try:
        opener = _build_opener(proxy_url, url)
        with opener.open(req, timeout=timeout_sec) as resp:
            resp_bytes = resp.read()
            payload = json.loads(resp_bytes.decode("utf-8"))
            if not isinstance(payload, dict):
                raise AIAPIError(f"{provider_label} 返回了意料之外的数据格式，请检查 API 地址。", 502)
            return payload
    except AIAPIError:
        raise
    except urllib.error.HTTPError as exc:
        err_body = ""
        try:
            err_body = exc.read(4096).decode("utf-8", errors="replace")
            if api_key:
                err_body = err_body.replace(api_key, "[已隐藏]")
        except Exception:
            pass
        friendly = _friendly_http_error(exc.code, err_body, provider_label)
        raise AIAPIError(friendly, status_code=exc.code, detail=err_body[:600]) from exc
    except (TimeoutError, socket.timeout) as exc:
        raise AIAPIError(
            f"请求 {provider_label} 超时（>{timeout_sec}s）。建议重试、调大超时时间或检查代理节点。",
            status_code=504,
        ) from exc
    except ssl.SSLError as exc:
        reason = _sanitize_error(str(exc), api_key)
        raise AIAPIError(
            f"与 {provider_label} 建立 HTTPS/TLS 连接失败（{reason}）。如使用代理，请确认代理运行正常且在高级设置中填写 HTTP 代理地址（如 http://127.0.0.1:7890），或更换节点后重试。",
            status_code=503,
            detail=reason,
        ) from exc
    except (http.client.RemoteDisconnected, ConnectionResetError, BrokenPipeError, ConnectionAbortedError) as exc:
        reason = _sanitize_error(str(exc) or exc.__class__.__name__, api_key)
        raise AIAPIError(
            f"与 {provider_label} 的网络连接被中断（{reason}）。通常由代理节点断开或网络波动引起，请在高级设置中检查 HTTP 代理地址或更换节点后重试。",
            status_code=503,
            detail=reason,
        ) from exc
    except urllib.error.URLError as exc:
        reason = _sanitize_error(str(exc.reason), api_key)
        raise AIAPIError(
            f"无法连接到 {provider_label}（{reason}）。请检查 API 地址、网络连接，或在高级设置中配置本地 HTTP 代理。",
            status_code=503,
            detail=reason,
        ) from exc
    except (http.client.HTTPException, OSError) as exc:
        reason = _sanitize_error(str(exc) or exc.__class__.__name__, api_key)
        raise AIAPIError(
            f"连接 {provider_label} 时发生网络异常（{reason}）。请检查 API 地址、网络连接或本地 HTTP 代理配置。",
            status_code=503,
            detail=reason,
        ) from exc
    except (json.JSONDecodeError, UnicodeDecodeError) as exc:
        raise AIAPIError(
            f"{provider_label} 返回了非 JSON 响应，请检查 API 地址与接口协议是否匹配。",
            status_code=502,
            detail=str(exc),
        ) from exc


# ==================== Endpoint Builders ====================

def _build_gemini_endpoint(base_url: str, model: str) -> str:
    clean_base = (base_url or "https://generativelanguage.googleapis.com").strip().rstrip("/")
    clean_model = model.strip()
    if clean_model.startswith("models/"):
        clean_model = clean_model[len("models/") :]
    if clean_base.endswith("/v1beta") or clean_base.endswith("/v1"):
        return f"{clean_base}/models/{urllib.parse.quote(clean_model, safe='')}:generateContent"
    return f"{clean_base}/v1beta/models/{urllib.parse.quote(clean_model, safe='')}:generateContent"


# Backward-compatible export name
_build_endpoint = _build_gemini_endpoint


def _build_gemini_models_endpoint(base_url: str) -> str:
    clean_base = (base_url or "https://generativelanguage.googleapis.com").strip().rstrip("/")
    if clean_base.endswith("/v1beta") or clean_base.endswith("/v1"):
        return f"{clean_base}/models?pageSize=100"
    return f"{clean_base}/v1beta/models?pageSize=100"


def _openai_api_root(base_url: str) -> str:
    clean = (base_url or "https://api.openai.com/v1").strip().rstrip("/")
    if clean.endswith("/chat/completions"):
        return clean[: -len("/chat/completions")]
    parsed = urllib.parse.urlsplit(clean)
    path = parsed.path.rstrip("/")
    if not path:
        return f"{clean}/v1"
    # If the user already included a version or explicit API subpath (e.g. /v1, /v4, /openai, /api/v1), keep it.
    if re.search(r"/(?:v\d+(?:beta\d*)?|openai|api|compatible-mode/v\d+)$", path, flags=re.IGNORECASE):
        return clean
    return clean


def _build_openai_endpoint(base_url: str) -> str:
    clean = (base_url or "https://api.openai.com/v1").strip().rstrip("/")
    if clean.endswith("/chat/completions"):
        return clean
    return f"{_openai_api_root(clean)}/chat/completions"


def _build_openai_models_endpoint(base_url: str) -> str:
    return f"{_openai_api_root(base_url)}/models"


def _build_anthropic_endpoint(base_url: str) -> str:
    clean = (base_url or "https://api.anthropic.com").strip().rstrip("/")
    if clean.endswith("/messages"):
        return clean
    if clean.endswith("/v1"):
        return f"{clean}/messages"
    return f"{clean}/v1/messages"


def _build_anthropic_models_endpoint(base_url: str) -> str:
    clean = (base_url or "https://api.anthropic.com").strip().rstrip("/")
    if clean.endswith("/messages"):
        clean = clean[: -len("/messages")]
    if clean.endswith("/v1"):
        return f"{clean}/models"
    return f"{clean}/v1/models"


def _infer_format(base_url: str, api_format: str = "") -> str:
    if api_format in ("openai", "gemini", "anthropic"):
        return api_format
    lower = (base_url or "").lower()
    if "generativelanguage.googleapis.com" in lower:
        return "gemini"
    if "anthropic.com" in lower:
        return "anthropic"
    return "openai"


def _is_loopback(url: str) -> bool:
    try:
        return urllib.parse.urlsplit(url).hostname in ("127.0.0.1", "::1", "localhost")
    except ValueError:
        return False


# ==================== Response Extractors ====================

def _extract_gemini_text(payload: Dict[str, Any]) -> str:
    candidates = payload.get("candidates")
    if not candidates or not isinstance(candidates, list) or not isinstance(candidates[0], dict):
        prompt_feedback = payload.get("promptFeedback")
        if prompt_feedback:
            raise AIAPIError(
                "Gemini 拒绝了本次请求或未返回有效候选结果，请调整描述后重试。",
                status_code=422,
                detail=json.dumps(prompt_feedback, ensure_ascii=False),
            )
        raise AIAPIError(
            "Gemini 返回内容为空，请检查模型名称或中转站配置。",
            status_code=502,
            detail=json.dumps(payload, ensure_ascii=False)[:400],
        )

    parts = ((candidates[0].get("content") or {}).get("parts")) or []
    texts = [
        part.get("text", "")
        for part in parts
        if isinstance(part, dict) and isinstance(part.get("text"), str) and not part.get("thought")
    ]
    joined = "".join(texts).strip()
    if not joined:
        finish_reason = candidates[0].get("finishReason", "UNKNOWN")
        raise AIAPIError(f"Gemini 未生成文本内容（finishReason: {finish_reason}）。", status_code=502)
    return joined


def _extract_openai_text(payload: Dict[str, Any]) -> str:
    choices = payload.get("choices")
    if not choices or not isinstance(choices, list) or not isinstance(choices[0], dict):
        raise AIAPIError(
            "模型返回内容为空，请检查 API 地址、协议类型与模型 ID。",
            status_code=502,
            detail=json.dumps(payload, ensure_ascii=False)[:400],
        )
    message = choices[0].get("message") or {}
    content = message.get("content")
    if isinstance(content, list):
        parts = [
            str(block.get("text") or "")
            for block in content
            if isinstance(block, dict) and block.get("type") in (None, "text", "output_text")
        ]
        joined = "".join(parts).strip()
    elif isinstance(content, str):
        joined = content.strip()
    else:
        joined = ""

    if not joined:
        finish_reason = choices[0].get("finish_reason", "unknown")
        raise AIAPIError(f"模型未生成有效文本内容（finish_reason: {finish_reason}）。", status_code=502)
    return joined


def _extract_anthropic_text(payload: Dict[str, Any]) -> str:
    blocks = payload.get("content")
    if not blocks or not isinstance(blocks, list):
        raise AIAPIError(
            "Anthropic API 返回内容为空，请检查模型名称或中转站配置。",
            status_code=502,
            detail=json.dumps(payload, ensure_ascii=False)[:400],
        )
    texts = [
        block.get("text", "")
        for block in blocks
        if isinstance(block, dict) and block.get("type") == "text" and isinstance(block.get("text"), str)
    ]
    joined = "".join(texts).strip()
    if not joined:
        stop_reason = payload.get("stop_reason", "unknown")
        raise AIAPIError(f"Anthropic 未生成文本内容（stop_reason: {stop_reason}）。", status_code=502)
    return joined


# ==================== Protocol Implementations ====================

def _generate_gemini(
    *,
    api_key: str,
    base_url: str,
    model: str,
    system_prompt: str,
    user_prompt: str,
    proxy_url: str,
    temperature: float,
    timeout_sec: int,
) -> Tuple[str, Dict[str, Any]]:
    if not api_key and not _is_loopback(base_url):
        raise AIAPIError("尚未配置 API Key，请在设置中填写密钥。", status_code=400)
    url = _build_gemini_endpoint(base_url, model)
    headers = {"x-goog-api-key": api_key} if api_key else {}
    body: Dict[str, Any] = {
        "system_instruction": {"parts": [{"text": system_prompt}]},
        "contents": [{"role": "user", "parts": [{"text": user_prompt}]}],
        "generationConfig": {
            "temperature": temperature,
            "responseMimeType": "application/json",
        },
    }
    try:
        payload = _send_json_request(
            url=url, method="POST", headers=headers, body=body,
            api_key=api_key, proxy_url=proxy_url, timeout_sec=timeout_sec,
            provider_label="Gemini API",
        )
    except AIAPIError as exc:
        if exc.status_code in (400, 422) and "responseMimeType" in exc.detail:
            body["generationConfig"].pop("responseMimeType", None)
            payload = _send_json_request(
                url=url, method="POST", headers=headers, body=body,
                api_key=api_key, proxy_url=proxy_url, timeout_sec=timeout_sec,
                provider_label="Gemini API",
            )
        else:
            raise

    usage = payload.get("usageMetadata") or {}
    return _extract_gemini_text(payload), {
        "prompt_tokens": usage.get("promptTokenCount"),
        "output_tokens": usage.get("candidatesTokenCount"),
        "total_tokens": usage.get("totalTokenCount"),
    }


def _is_reasoning_model(model: str) -> bool:
    base = model.rsplit("/", 1)[-1].lower()
    return bool(re.match(r"^(o1|o3|o4)(?:$|[-.])", base)) or "reasoner" in base


def _generate_openai(
    *,
    api_key: str,
    base_url: str,
    model: str,
    system_prompt: str,
    user_prompt: str,
    proxy_url: str,
    temperature: float,
    timeout_sec: int,
) -> Tuple[str, Dict[str, Any]]:
    if not api_key and not _is_loopback(base_url):
        raise AIAPIError("尚未配置 API Key，请在设置中填写密钥（本地模型服务可留空）。", status_code=400)
    url = _build_openai_endpoint(base_url)
    headers: Dict[str, str] = {}
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"

    json_hint = "\n\nIMPORTANT: Return ONLY a single valid JSON object with no markdown fences or extra commentary."
    body: Dict[str, Any] = {
        "model": model,
        "messages": [
            {"role": "system", "content": system_prompt + json_hint},
            {"role": "user", "content": user_prompt},
        ],
    }
    if not _is_reasoning_model(model):
        body["temperature"] = temperature
        body["response_format"] = {"type": "json_object"}

    try:
        payload = _send_json_request(
            url=url, method="POST", headers=headers, body=body,
            api_key=api_key, proxy_url=proxy_url, timeout_sec=timeout_sec,
            provider_label="OpenAI 兼容 API",
        )
    except AIAPIError as exc:
        detail_lower = (exc.detail + " " + exc.message).lower()
        retriable = exc.status_code in (400, 422) and any(
            kw in detail_lower for kw in ("response_format", "json_object", "temperature", "unsupported")
        )
        if retriable and ("response_format" in body or "temperature" in body):
            body.pop("response_format", None)
            if "temperature" in detail_lower:
                body.pop("temperature", None)
            payload = _send_json_request(
                url=url, method="POST", headers=headers, body=body,
                api_key=api_key, proxy_url=proxy_url, timeout_sec=timeout_sec,
                provider_label="OpenAI 兼容 API",
            )
        else:
            raise

    usage = payload.get("usage") or {}
    return _extract_openai_text(payload), {
        "prompt_tokens": usage.get("prompt_tokens"),
        "output_tokens": usage.get("completion_tokens"),
        "total_tokens": usage.get("total_tokens"),
    }


def _generate_anthropic(
    *,
    api_key: str,
    base_url: str,
    model: str,
    system_prompt: str,
    user_prompt: str,
    proxy_url: str,
    temperature: float,
    timeout_sec: int,
) -> Tuple[str, Dict[str, Any]]:
    if not api_key and not _is_loopback(base_url):
        raise AIAPIError("尚未配置 Anthropic API Key，请在设置中填写密钥。", status_code=400)
    url = _build_anthropic_endpoint(base_url)
    headers: Dict[str, str] = {"anthropic-version": "2023-06-01"}
    if api_key:
        headers["x-api-key"] = api_key

    json_hint = "\n\nIMPORTANT: Output ONLY a single valid JSON object. Do not wrap in markdown fences or add commentary."
    body: Dict[str, Any] = {
        "model": model,
        "max_tokens": 8192,
        "temperature": temperature,
        "system": system_prompt + json_hint,
        "messages": [{"role": "user", "content": user_prompt}],
    }
    payload = _send_json_request(
        url=url, method="POST", headers=headers, body=body,
        api_key=api_key, proxy_url=proxy_url, timeout_sec=timeout_sec,
        provider_label="Anthropic API",
    )
    usage = payload.get("usage") or {}
    in_tok = usage.get("input_tokens")
    out_tok = usage.get("output_tokens")
    total = (in_tok + out_tok) if isinstance(in_tok, int) and isinstance(out_tok, int) else None
    return _extract_anthropic_text(payload), {
        "prompt_tokens": in_tok,
        "output_tokens": out_tok,
        "total_tokens": total,
    }


# ==================== Public API ====================

def generate_json(
    *,
    api_key: str,
    base_url: str,
    model: str,
    system_prompt: str,
    user_prompt: str,
    api_format: str = "",
    provider: str = "",
    proxy_url: str = "",
    temperature: float = 0.35,
    timeout_sec: int = 90,
) -> Dict[str, Any]:
    """Invoke any supported AI API expecting a JSON object response."""
    fmt = _infer_format(base_url, api_format)
    kwargs = dict(
        api_key=api_key,
        base_url=base_url,
        model=model,
        system_prompt=system_prompt,
        user_prompt=user_prompt,
        proxy_url=proxy_url,
        temperature=temperature,
        timeout_sec=timeout_sec,
    )
    if fmt == "gemini":
        raw_text, usage = _generate_gemini(**kwargs)
    elif fmt == "anthropic":
        raw_text, usage = _generate_anthropic(**kwargs)
    else:
        raw_text, usage = _generate_openai(**kwargs)

    parsed = parse_json_payload(raw_text)
    return {
        "data": parsed,
        "usage": usage,
        "model": model,
    }


_NON_CHAT_MODEL_RE = re.compile(
    r"(embedding|whisper|tts-|dall-e|moderation|rerank|bge-|transcribe|realtime|sora|imagen|veo|speech|audio-preview)",
    flags=re.IGNORECASE,
)


def list_available_models(
    *,
    api_key: str,
    base_url: str,
    api_format: str = "",
    provider: str = "",
    proxy_url: str = "",
    timeout_sec: int = 25,
) -> List[Dict[str, str]]:
    """Fetch live available text/chat models from Gemini, OpenAI-compatible, or Anthropic endpoints."""
    fmt = _infer_format(base_url, api_format)
    if not api_key and not _is_loopback(base_url):
        raise AIAPIError("请先填入 API Key 再拉取可用模型列表（本地模型服务可留空）。", status_code=400)

    if fmt == "gemini":
        url = _build_gemini_models_endpoint(base_url)
        headers = {"x-goog-api-key": api_key} if api_key else {}
        payload = _send_json_request(
            url=url, method="GET", headers=headers, body=None,
            api_key=api_key, proxy_url=proxy_url, timeout_sec=timeout_sec,
            provider_label="Gemini API",
        )
        models: List[Dict[str, str]] = []
        for item in payload.get("models") or []:
            if not isinstance(item, dict):
                continue
            methods = item.get("supportedGenerationMethods") or []
            if "generateContent" not in methods:
                continue
            raw_name = str(item.get("name") or "")
            model_id = raw_name[len("models/") :] if raw_name.startswith("models/") else raw_name
            if not model_id or _NON_CHAT_MODEL_RE.search(model_id):
                continue
            display = str(item.get("displayName") or model_id).strip()
            label = f"{display} ({model_id})" if display != model_id else model_id
            models.append({"id": model_id, "label": label})
        models.sort(key=lambda m: (0 if m["id"].startswith("gemini-") else 1, m["id"]))
        return models

    if fmt == "anthropic":
        url = _build_anthropic_models_endpoint(base_url)
        headers = {"anthropic-version": "2023-06-01"}
        if api_key:
            headers["x-api-key"] = api_key
        payload = _send_json_request(
            url=url, method="GET", headers=headers, body=None,
            api_key=api_key, proxy_url=proxy_url, timeout_sec=timeout_sec,
            provider_label="Anthropic API",
        )
        models = []
        for item in payload.get("data") or []:
            if not isinstance(item, dict):
                continue
            model_id = str(item.get("id") or "").strip()
            if not model_id:
                continue
            display = str(item.get("display_name") or model_id).strip()
            label = f"{display} ({model_id})" if display != model_id else model_id
            models.append({"id": model_id, "label": label})
        return models

    # OpenAI-compatible (/models)
    url = _build_openai_models_endpoint(base_url)
    headers = {"Authorization": f"Bearer {api_key}"} if api_key else {}
    payload = _send_json_request(
        url=url, method="GET", headers=headers, body=None,
        api_key=api_key, proxy_url=proxy_url, timeout_sec=timeout_sec,
        provider_label="OpenAI 兼容 API",
    )
    raw_items = payload.get("data")
    if not isinstance(raw_items, list):
        raw_items = payload.get("models") if isinstance(payload.get("models"), list) else []
    models = []
    seen = set()
    for item in raw_items:
        if isinstance(item, str):
            model_id = item.strip()
            display = model_id
        elif isinstance(item, dict):
            model_id = str(item.get("id") or item.get("name") or "").strip()
            display = str(item.get("name") or item.get("display_name") or model_id).strip()
        else:
            continue
        if not model_id or model_id in seen or _NON_CHAT_MODEL_RE.search(model_id):
            continue
        seen.add(model_id)
        label = f"{display} ({model_id})" if display != model_id else model_id
        models.append({"id": model_id, "label": label})
    models.sort(key=lambda m: m["id"].lower())
    return models


def test_connection(
    *,
    api_key: str,
    base_url: str,
    model: str,
    api_format: str = "",
    provider: str = "",
    proxy_url: str = "",
    timeout_sec: int = 60,
) -> Dict[str, Any]:
    """Quick connectivity check against any configured AI API."""
    effective_timeout = max(15, min(int(timeout_sec or 60), 300))
    result = generate_json(
        api_key=api_key,
        base_url=base_url,
        model=model,
        api_format=api_format,
        provider=provider,
        system_prompt='You are a health check responder. Reply immediately and strictly with JSON: {"ok": true, "greeting": "ready"}',
        user_prompt="Ping",
        proxy_url=proxy_url,
        temperature=0.0,
        timeout_sec=effective_timeout,
    )
    return {
        "ok": True,
        "model": model,
        "response": result.get("data"),
        "usage": result.get("usage"),
    }
