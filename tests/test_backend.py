"""Automated unit & integration tests for Jennie universal AI task dispatcher."""

from __future__ import annotations

import http.client
import io
import json
import ssl
import tempfile
import unittest
from pathlib import Path
from typing import Any, Dict, Optional, Tuple
from unittest import mock

import backend.config as config_mod
from backend.ai_client import (
    AIAPIError,
    _build_anthropic_endpoint,
    _build_anthropic_models_endpoint,
    _build_gemini_endpoint,
    _build_openai_endpoint,
    _build_openai_models_endpoint,
    _create_ssl_context,
    _resolve_proxies,
    generate_json,
    list_available_models,
    parse_json_payload,
)
from backend.gemini_client import GeminiAPIError, _build_endpoint
from backend.native import desktop_html
from backend.prompts import (
    DAILY_CHAT_ANALYZE_SYSTEM_PROMPT,
    DAILY_CHAT_COMPILE_SYSTEM_PROMPT,
    DAILY_CHAT_FOLLOWUP_SYSTEM_PROMPT,
    DAILY_CHAT_REFINE_SYSTEM_PROMPT,
    build_analyze_user_prompt,
    build_compile_user_prompt,
    build_followup_user_prompt,
    format_qa_block,
)
from backend.server import DispatcherHandler


class _FakeSocket:
    """In-memory socket-like object to drive BaseHTTPRequestHandler directly."""

    def __init__(self, raw_request: bytes) -> None:
        self._rfile = io.BytesIO(raw_request)
        self._wfile = io.BytesIO()

    def makefile(self, mode: str, *args: Any, **kwargs: Any) -> io.BytesIO:
        return self._rfile if "r" in mode else self._wfile

    def sendall(self, data: bytes) -> None:
        self._wfile.write(data)

    def close(self) -> None:
        pass

    def get_response_bytes(self) -> bytes:
        return self._wfile.getvalue()


class _FakeServer:
    quiet = True


class _FakeHTTPResponse:
    def __init__(self, payload: Dict[str, Any]) -> None:
        self._raw = json.dumps(payload).encode("utf-8")

    def read(self) -> bytes:
        return self._raw

    def __enter__(self) -> "_FakeHTTPResponse":
        return self

    def __exit__(self, *args: Any) -> None:
        pass


def _dispatch_request(
    path: str,
    method: str = "GET",
    payload: Optional[Dict[str, Any]] = None,
) -> Tuple[int, Dict[str, str], Any]:
    """Invoke DispatcherHandler over an in-memory HTTP request/response."""
    body_bytes = json.dumps(payload).encode("utf-8") if payload is not None else b""
    headers = [f"{method} {path} HTTP/1.1", "Host: 127.0.0.1"]
    if payload is not None:
        headers.append("Content-Type: application/json")
        headers.append(f"Content-Length: {len(body_bytes)}")
    raw_req = ("\r\n".join(headers) + "\r\n\r\n").encode("utf-8") + body_bytes

    sock = _FakeSocket(raw_req)
    DispatcherHandler(sock, ("127.0.0.1", 0), _FakeServer())

    raw_resp = sock.get_response_bytes()
    head_bytes, _, body_part = raw_resp.partition(b"\r\n\r\n")
    head_lines = head_bytes.decode("utf-8", errors="replace").split("\r\n")
    status_code = int(head_lines[0].split(" ")[1])
    resp_headers: Dict[str, str] = {}
    for line in head_lines[1:]:
        if ":" in line:
            k, v = line.split(":", 1)
            resp_headers[k.strip().lower()] = v.strip()

    body_text = body_part.decode("utf-8", errors="replace")
    if "application/json" in resp_headers.get("content-type", ""):
        return status_code, resp_headers, json.loads(body_text)
    return status_code, resp_headers, body_text


class TestAIClientAndPrompts(unittest.TestCase):
    def test_build_endpoint_variants(self) -> None:
        self.assertEqual(
            _build_endpoint("https://generativelanguage.googleapis.com", "gemini-2.5-pro"),
            "https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-pro:generateContent",
        )
        self.assertEqual(
            _build_gemini_endpoint("https://proxy.example.com/v1beta/", "models/gemini-2.5-flash"),
            "https://proxy.example.com/v1beta/models/gemini-2.5-flash:generateContent",
        )
        self.assertEqual(
            _build_openai_endpoint("https://api.openai.com/v1"),
            "https://api.openai.com/v1/chat/completions",
        )
        self.assertEqual(
            _build_openai_endpoint("https://api.deepseek.com"),
            "https://api.deepseek.com/v1/chat/completions",
        )
        self.assertEqual(
            _build_openai_endpoint("https://open.bigmodel.cn/api/paas/v4"),
            "https://open.bigmodel.cn/api/paas/v4/chat/completions",
        )
        self.assertEqual(
            _build_openai_models_endpoint("https://openrouter.ai/api/v1"),
            "https://openrouter.ai/api/v1/models",
        )
        self.assertEqual(
            _build_anthropic_endpoint("https://api.anthropic.com"),
            "https://api.anthropic.com/v1/messages",
        )
        self.assertEqual(
            _build_anthropic_models_endpoint("https://api.anthropic.com/v1"),
            "https://api.anthropic.com/v1/models",
        )

    def test_parse_json_payload_plain_fenced_and_think_tags(self) -> None:
        self.assertEqual(parse_json_payload('{"ok": true, "n": 1}'), {"ok": True, "n": 1})
        fenced = 'Sure! Here is JSON:\n```json\n{"title": "test"}\n```\n'
        self.assertEqual(parse_json_payload(fenced), {"title": "test"})
        thought = '<think>Let me analyze this carefully...</think>\n{"ready": true}'
        self.assertEqual(parse_json_payload(thought), {"ready": True})
        with self.assertRaises(GeminiAPIError):
            parse_json_payload("not json at all")

    def test_openai_protocol_generate_and_models(self) -> None:
        captured = {}

        class _FakeOpener:
            def open(self, req: Any, timeout: int = 90) -> _FakeHTTPResponse:
                captured["url"] = req.full_url
                captured["headers"] = dict(req.header_items())
                captured["body"] = json.loads(req.data.decode("utf-8")) if req.data else None
                if req.get_method() == "GET":
                    return _FakeHTTPResponse({
                        "data": [
                            {"id": "gpt-4.1"},
                            {"id": "text-embedding-3-large"},
                            {"id": "o4-mini"},
                        ]
                    })
                return _FakeHTTPResponse({
                    "choices": [{"message": {"content": '{"ok": true, "via": "openai"}'}}],
                    "usage": {"prompt_tokens": 12, "completion_tokens": 8, "total_tokens": 20},
                })

        with mock.patch("backend.ai_client._build_opener", return_value=_FakeOpener()):
            res = generate_json(
                api_key="sk-test-123",
                base_url="https://api.openai.com/v1",
                model="gpt-4.1",
                api_format="openai",
                system_prompt="Return JSON",
                user_prompt="Ping",
            )
            self.assertEqual(res["data"], {"ok": True, "via": "openai"})
            self.assertEqual(res["usage"]["total_tokens"], 20)
            self.assertEqual(captured["url"], "https://api.openai.com/v1/chat/completions")
            self.assertEqual(captured["headers"]["Authorization"], "Bearer sk-test-123")

            models = list_available_models(
                api_key="sk-test-123",
                base_url="https://api.openai.com/v1",
                api_format="openai",
            )
            ids = [m["id"] for m in models]
            self.assertIn("gpt-4.1", ids)
            self.assertIn("o4-mini", ids)
            self.assertNotIn("text-embedding-3-large", ids)

    def test_anthropic_protocol_generate_and_models(self) -> None:
        captured = {}

        class _FakeOpener:
            def open(self, req: Any, timeout: int = 90) -> _FakeHTTPResponse:
                captured["url"] = req.full_url
                captured["headers"] = {k.lower(): v for k, v in req.header_items()}
                if req.get_method() == "GET":
                    return _FakeHTTPResponse({
                        "data": [{"id": "claude-sonnet-4-5", "display_name": "Claude Sonnet 4.5"}]
                    })
                return _FakeHTTPResponse({
                    "content": [
                        {"type": "thinking", "thinking": "hidden"},
                        {"type": "text", "text": '{"ok": true, "via": "claude"}'},
                    ],
                    "usage": {"input_tokens": 15, "output_tokens": 10},
                })

        with mock.patch("backend.ai_client._build_opener", return_value=_FakeOpener()):
            res = generate_json(
                api_key="sk-ant-test",
                base_url="https://api.anthropic.com",
                model="claude-sonnet-4-5",
                api_format="anthropic",
                system_prompt="Return JSON",
                user_prompt="Ping",
            )
            self.assertEqual(res["data"], {"ok": True, "via": "claude"})
            self.assertEqual(res["usage"]["total_tokens"], 25)
            self.assertEqual(captured["url"], "https://api.anthropic.com/v1/messages")
            self.assertEqual(captured["headers"]["x-api-key"], "sk-ant-test")
            self.assertEqual(captured["headers"]["anthropic-version"], "2023-06-01")

            models = list_available_models(
                api_key="sk-ant-test",
                base_url="https://api.anthropic.com",
                api_format="anthropic",
            )
            self.assertEqual(models[0]["id"], "claude-sonnet-4-5")

    def test_local_keyless_ollama_allowed(self) -> None:
        class _FakeOpener:
            def open(self, req: Any, timeout: int = 90) -> _FakeHTTPResponse:
                headers = {k.lower(): v for k, v in req.header_items()}
                assert "authorization" not in headers
                return _FakeHTTPResponse({
                    "choices": [{"message": {"content": '{"ok": true, "local": true}'}}],
                    "usage": {},
                })

        with mock.patch("backend.ai_client._build_opener", return_value=_FakeOpener()):
            res = generate_json(
                api_key="",
                base_url="http://127.0.0.1:11434/v1",
                model="qwen2.5:14b",
                api_format="openai",
                system_prompt="Return JSON",
                user_prompt="Ping",
            )
            self.assertTrue(res["data"]["local"])

    def test_proxy_resolution_bypasses_loopback_and_filters_socks(self) -> None:
        self.assertEqual(
            _resolve_proxies("http://127.0.0.1:7890", "http://127.0.0.1:11434/v1/models"),
            {},
        )
        with mock.patch(
            "urllib.request.getproxies",
            return_value={
                "http": "http://127.0.0.1:7890",
                "https": "socks5://127.0.0.1:7891",
                "socks": "socks5://127.0.0.1:7891",
            },
        ):
            self.assertEqual(
                _resolve_proxies("", "https://generativelanguage.googleapis.com/v1beta/models"),
                {"http": "http://127.0.0.1:7890"},
            )

    def test_ssl_context_recovers_from_missing_auxiliary_pem(self) -> None:
        with mock.patch("ssl.create_default_context", side_effect=FileNotFoundError(2, "No such file or directory")):
            ctx = _create_ssl_context()
            self.assertIsInstance(ctx, ssl.SSLContext)
            self.assertEqual(ctx.verify_mode, ssl.CERT_REQUIRED)
            self.assertTrue(ctx.check_hostname)

    def test_prompt_builders(self) -> None:
        qa_text = format_qa_block(
            [
                {
                    "category": "边界",
                    "question": "是否递归子目录？",
                    "selected": ["仅顶层"],
                    "custom": "忽略隐藏文件",
                }
            ]
        )
        self.assertIn("仅顶层", qa_text)
        self.assertIn("忽略隐藏文件", qa_text)

        analyze_prompt = build_analyze_user_prompt(
            raw_task="自动整理下载文件夹",
            task_type="automation",
            codex_target="codex_cli",
        )
        self.assertIn("自动整理下载文件夹", analyze_prompt)
        self.assertIn("Jennie", analyze_prompt)

        compile_prompt = build_compile_user_prompt(
            raw_task="自动整理下载文件夹",
            task_type="automation",
            codex_target="codex_cli",
            project_context="Python 3.9",
            qa_pairs=[],
        )
        self.assertIn("Python 3.9", compile_prompt)


class TestDispatcherEndToEnd(unittest.TestCase):
    def setUp(self) -> None:
        self.tmpdir = tempfile.TemporaryDirectory()
        tmp_path = Path(self.tmpdir.name)
        self.orig_data_dir = config_mod.DATA_DIR
        self.orig_config_path = config_mod.CONFIG_PATH

        config_mod.DATA_DIR = tmp_path
        config_mod.CONFIG_PATH = tmp_path / "config.json"

    def tearDown(self) -> None:
        config_mod.DATA_DIR = self.orig_data_dir
        config_mod.CONFIG_PATH = self.orig_config_path
        self.tmpdir.cleanup()

    def test_static_assets_and_desktop_bundle_html(self) -> None:
        status, _, html = _dispatch_request("/")
        self.assertEqual(status, 200)
        self.assertIn("Jennie", html)
        self.assertIn("cfg-provider", html)

        status_js, _, js = _dispatch_request("/app.js")
        self.assertEqual(status_js, 200)
        self.assertIn("handleProviderChange", js)

        status_css, _, css = _dispatch_request("/styles.css")
        self.assertEqual(status_css, 200)
        self.assertIn("wallpaper.png", css)

        bundled = desktop_html()
        self.assertIn("Jennie", bundled)
        self.assertNotIn("/assets/wallpaper.png", bundled)
        self.assertNotIn("plane.png", bundled)

        # Path traversal protection
        status_bad, _, _ = _dispatch_request("/../app.py")
        self.assertIn(status_bad, (403, 404))

    def test_config_persistence_provider_switch_and_masking(self) -> None:
        status, _, data = _dispatch_request(
            "/api/config",
            method="POST",
            payload={
                "provider": "gemini",
                "api_format": "gemini",
                "api_key": "AIzaSyTestSecretKey1234",
                "base_url": "https://generativelanguage.googleapis.com/",
                "model": "gemini-2.5-pro",
                "proxy_url": "http://127.0.0.1:7890",
            },
        )
        self.assertEqual(status, 200)
        self.assertTrue(data["config"]["has_api_key"])
        self.assertTrue(data["config"]["is_ready"])
        self.assertEqual(data["config"]["api_key_masked"], "••••1234")
        self.assertEqual(data["config"]["proxy_url"], "http://127.0.0.1:7890")
        self.assertGreaterEqual(len(data["config"]["providers"]), 10)

        # Updating model with masked key preserves existing real key
        status2, _, data2 = _dispatch_request(
            "/api/config",
            method="POST",
            payload={"api_key": "••••1234", "model": "gemini-2.5-flash"},
        )
        self.assertEqual(status2, 200)
        self.assertEqual(data2["config"]["model"], "gemini-2.5-flash")
        self.assertEqual(config_mod.load_config()["api_key"], "AIzaSyTestSecretKey1234")

        # Switching to another remote provider without providing a new key is blocked (no secret leak)
        status_block, _, block_data = _dispatch_request(
            "/api/config",
            method="POST",
            payload={"provider": "openai", "base_url": "https://api.openai.com/v1", "model": "gpt-4.1"},
        )
        self.assertEqual(status_block, 400)
        self.assertFalse(block_data["ok"])

        # Switching to OpenAI with its own key succeeds
        status_oai, _, oai_data = _dispatch_request(
            "/api/config",
            method="POST",
            payload={
                "provider": "openai",
                "api_format": "openai",
                "api_key": "sk-openai-newkey9876",
                "base_url": "https://api.openai.com/v1",
                "model": "gpt-4.1",
            },
        )
        self.assertEqual(status_oai, 200)
        self.assertEqual(oai_data["config"]["provider"], "openai")
        self.assertEqual(oai_data["config"]["api_format"], "openai")
        self.assertEqual(oai_data["config"]["api_key_masked"], "••••9876")

        # Switching to keyless local Ollama clears active secret and stays ready, while preserving saved remote profiles
        status_local, _, local_data = _dispatch_request(
            "/api/config",
            method="POST",
            payload={
                "provider": "ollama",
                "api_format": "openai",
                "base_url": "http://127.0.0.1:11434/v1",
                "model": "qwen2.5:14b",
            },
        )
        self.assertEqual(status_local, 200)
        self.assertFalse(local_data["config"]["has_api_key"])
        self.assertTrue(local_data["config"]["is_ready"])

        # One-click switching back to previously saved OpenAI or Gemini restores each provider's own isolated key
        st_sw1, _, sw1 = _dispatch_request(
            "/api/config/switch",
            method="POST",
            payload={"provider": "openai", "model": "o4-mini"},
        )
        self.assertEqual(st_sw1, 200)
        self.assertEqual(sw1["config"]["provider"], "openai")
        self.assertEqual(sw1["config"]["model"], "o4-mini")
        self.assertEqual(sw1["config"]["api_key_masked"], "••••9876")
        self.assertEqual(config_mod.load_config()["api_key"], "sk-openai-newkey9876")

        st_sw2, _, sw2 = _dispatch_request(
            "/api/config/switch",
            method="POST",
            payload={"provider": "gemini"},
        )
        self.assertEqual(st_sw2, 200)
        self.assertEqual(sw2["config"]["provider"], "gemini")
        self.assertEqual(sw2["config"]["api_key_masked"], "••••1234")
        self.assertEqual(config_mod.load_config()["api_key"], "AIzaSyTestSecretKey1234")

        # Switching to an unconfigured remote provider without a key is still blocked
        st_unconf, _, unconf = _dispatch_request(
            "/api/config/switch",
            method="POST",
            payload={"provider": "anthropic"},
        )
        self.assertEqual(st_unconf, 400)
        self.assertFalse(unconf["ok"])

    def test_validation_errors(self) -> None:
        status, _, data = _dispatch_request(
            "/api/tasks/analyze",
            method="POST",
            payload={"raw_task": "   "},
        )
        self.assertEqual(status, 400)
        self.assertFalse(data["ok"])

    def test_list_models_endpoint(self) -> None:
        fake_models = [{"id": "gpt-4.1", "label": "GPT-4.1 (gpt-4.1)"}]
        with mock.patch.object(
            DispatcherHandler,
            "gemini_list_models_fn",
            return_value=fake_models,
        ):
            status, _, data = _dispatch_request(
                "/api/models",
                method="POST",
                payload={
                    "provider": "openai",
                    "api_format": "openai",
                    "base_url": "https://api.openai.com/v1",
                    "api_key": "sk-FakeKey9999",
                },
            )
            self.assertEqual(status, 200)
            self.assertTrue(data["ok"])
            self.assertEqual(data["models"], fake_models)

    def test_full_analyze_followup_generate_refine_and_history_flow(self) -> None:
        _dispatch_request("/api/config", method="POST", payload={"api_key": "AIzaSyFakeKey9999"})

        fake_analyze = {
            "model": "gpt-4.1",
            "usage": {"total_tokens": 300},
            "data": {
                "understanding": "做一个自动整理下载目录的 Python CLI 工具。",
                "supervisor_note": "思路很实用，先确认几个关键边界避免误删文件。",
                "ambiguities": ["是否递归子目录未明确", "日志输出位置未明确"],
                "questions": [
                    {
                        "id": "q1",
                        "category": "功能边界",
                        "question": "是否需要递归整理子文件夹？",
                        "why": "避免误动已有项目文件夹",
                        "type": "single",
                        "options": [
                            {"value": "top_only", "label": "仅整理根目录文件", "recommended": True},
                            {"value": "recursive", "label": "递归所有子目录", "recommended": False},
                        ],
                    }
                ],
            },
        }
        fake_followup = {
            "model": "gpt-4.1",
            "usage": {"total_tokens": 180},
            "data": {
                "ready_to_dispatch": True,
                "supervisor_note": "边界已经非常清晰，可以直接派发。",
                "questions": [],
            },
        }
        fake_compile = {
            "model": "gpt-4.1",
            "usage": {"total_tokens": 900},
            "data": {
                "title_cn": "Downloads 自动归档 CLI",
                "title_en": "Downloads Directory Auto-Organizer CLI",
                "readiness_score": 96,
                "supervisor_verdict_cn": "约束清晰，支持 dry-run 防误操作，可直接交给 Codex。",
                "cn_summary": {
                    "goal": "构建零依赖 Python CLI 自动整理下载目录。",
                    "key_decisions": ["仅整理顶层文件，不递归子目录"],
                    "deliverables": ["organize_downloads.py", "tests/test_organizer.py"],
                    "guardrails": ["绝不覆盖同名文件", "默认安全模式支持 --dry-run"],
                    "verification_plan": ["运行 python3 -m unittest 覆盖命名冲突与 dry-run"],
                },
                "codex_prompt_markdown": "# Task: Downloads Directory Auto-Organizer CLI\n\n## Objective\nBuild a safe Python 3.9+ CLI.",
                "structured_spec": {
                    "objective": "Build a safe Python 3.9+ CLI.",
                    "task_type": "automation",
                    "target_environment": "codex_cli",
                    "tech_stack": ["Python 3.9+ stdlib"],
                    "requirements": ["Support --dry-run"],
                    "non_goals": ["Do not recurse subdirectories"],
                    "edge_cases": ["Filename collisions"],
                    "deliverables": ["organize_downloads.py"],
                    "acceptance_criteria": ["All unit tests pass"],
                    "verification_commands": ["python3 -m unittest -v"],
                },
            },
        }
        fake_refine = {
            "model": "gpt-4.1",
            "usage": {"total_tokens": 850},
            "data": {
                **fake_compile["data"],
                "readiness_score": 98,
                "change_log_cn": ["增加了 --undo 回滚支持要求"],
                "codex_prompt_markdown": "# Task: Downloads Directory Auto-Organizer CLI\n\n## Objective\nBuild a safe Python 3.9+ CLI with --undo.",
            },
        }

        with mock.patch.object(
            DispatcherHandler,
            "gemini_generate_fn",
            side_effect=[fake_analyze, fake_followup, fake_compile, fake_refine],
        ):
            st, _, analyze_res = _dispatch_request(
                "/api/tasks/analyze",
                method="POST",
                payload={"raw_task": "帮我写一个自动整理 Downloads 的脚本", "task_type": "automation"},
            )
            self.assertEqual(st, 200)
            self.assertEqual(len(analyze_res["analysis"]["questions"]), 1)

            st, _, fu_res = _dispatch_request(
                "/api/tasks/followup",
                method="POST",
                payload={
                    "raw_task": "帮我写一个自动整理 Downloads 的脚本",
                    "qa_pairs": [{"id": "q1", "question": "是否递归？", "selected": ["仅整理根目录文件"]}],
                },
            )
            self.assertEqual(st, 200)
            self.assertTrue(fu_res["followup"]["ready_to_dispatch"])

            st, _, gen_res = _dispatch_request(
                "/api/tasks/generate",
                method="POST",
                payload={
                    "raw_task": "帮我写一个自动整理 Downloads 的脚本",
                    "task_type": "automation",
                    "codex_target": "codex_cli",
                    "qa_pairs": [{"id": "q1", "question": "是否递归？", "selected": ["仅整理根目录文件"]}],
                },
            )
            self.assertEqual(st, 200)
            history_id = gen_res["history_id"]
            self.assertTrue(history_id)
            self.assertEqual(gen_res["result"]["readiness_score"], 96)

            st, _, ref_res = _dispatch_request(
                "/api/tasks/refine",
                method="POST",
                payload={
                    "raw_task": "帮我写一个自动整理 Downloads 的脚本",
                    "current_result": gen_res["result"],
                    "instruction": "增加 --undo 回滚支持",
                    "history_id": history_id,
                },
            )
            self.assertEqual(st, 200)
            self.assertIn("--undo", ref_res["result"]["codex_prompt_markdown"])
            self.assertEqual(ref_res["result"]["change_log_cn"], ["增加了 --undo 回滚支持要求"])

        st, _, hist_list = _dispatch_request("/api/history")
        self.assertEqual(st, 200)
        self.assertEqual(len(hist_list["items"]), 1)

        st, _, hist_detail = _dispatch_request(f"/api/history/{history_id}")
        self.assertEqual(st, 200)
        self.assertEqual(hist_detail["item"]["result"]["readiness_score"], 98)

        st, _, del_res = _dispatch_request(f"/api/history/{history_id}", method="DELETE")
        self.assertEqual(st, 200)
        self.assertEqual(del_res["deleted_id"], history_id)

        st, _, hist_after = _dispatch_request("/api/history")
        self.assertEqual(len(hist_after["items"]), 0)

    def test_daily_chat_prompt_weaving_uses_everyday_templates(self) -> None:
        _dispatch_request(
            "/api/config",
            method="POST",
            payload={
                "provider": "deepseek",
                "api_format": "openai",
                "api_key": "sk-daily-test-key",
                "base_url": "https://api.deepseek.com/v1",
                "model": "deepseek-chat",
            },
        )
        fake_analyze = {
            "model": "deepseek-chat",
            "usage": {},
            "data": {
                "understanding": "想请 ChatGPT 规划轻松不赶路的京都 3 日游。",
                "supervisor_note": "确认预算和饮食偏好后即可编织提问提示词。",
                "ambiguities": ["预算区间", "是否偏好小众街区"],
                "questions": [
                    {
                        "id": "q1",
                        "category": "节奏偏好",
                        "question": "每天希望安排几个主要地点？",
                        "type": "single",
                        "options": [{"value": "2-3", "label": "每天 2-3 个轻松逛", "recommended": True}],
                    }
                ],
            },
        }
        fake_followup = {
            "model": "deepseek-chat",
            "usage": {},
            "data": {"ready_to_dispatch": True, "supervisor_note": "信息已足够充分。", "questions": []},
        }
        fake_compile = {
            "model": "deepseek-chat",
            "usage": {},
            "data": {
                "title_cn": "京都 3 日慢旅行规划提问",
                "title_en": "Kyoto 3-Day Slow Travel Prompt",
                "readiness_score": 95,
                "supervisor_verdict_cn": "背景和偏好清晰，可直接发给 ChatGPT。",
                "cn_summary": {
                    "goal": "规划轻松不赶路的京都 3 天 2 晚行程。",
                    "key_decisions": ["每天 2-3 个点", "避开特种兵打卡"],
                    "deliverables": ["分日建议与餐厅清单"],
                    "guardrails": ["不安排清晨排队景点"],
                    "verification_plan": ["路线顺路且留有自由放空时间"],
                },
                "codex_prompt_markdown": "# 请帮我规划京都 3 天 2 晚慢旅行\n\n## 背景与现状\n两个人出行，喜欢安静街区与咖啡馆。",
                "structured_spec": {"objective": "Plan Kyoto slow trip", "task_type": "daily_chat"},
            },
        }
        fake_refine = {
            "model": "deepseek-chat",
            "usage": {},
            "data": {
                **fake_compile["data"],
                "change_log_cn": ["增加了人均 5000 元预算限制"],
                "codex_prompt_markdown": "# 请帮我规划京都 3 天 2 晚慢旅行\n\n预算控制在人均 5000 元以内。",
            },
        }
        with mock.patch.object(
            DispatcherHandler,
            "gemini_generate_fn",
            side_effect=[fake_analyze, fake_followup, fake_compile, fake_refine],
        ) as mocked:
            st1, _, _ = _dispatch_request(
                "/api/tasks/analyze",
                method="POST",
                payload={"raw_task": "帮我规划京都 3 日游", "task_type": "daily_chat", "codex_target": "chatgpt_general"},
            )
            self.assertEqual(st1, 200)
            self.assertEqual(mocked.call_args_list[0].kwargs["system_prompt"], DAILY_CHAT_ANALYZE_SYSTEM_PROMPT)

            st2, _, _ = _dispatch_request(
                "/api/tasks/followup",
                method="POST",
                payload={"raw_task": "帮我规划京都 3 日游", "task_type": "daily_chat", "codex_target": "chatgpt_general", "qa_pairs": []},
            )
            self.assertEqual(st2, 200)
            self.assertEqual(mocked.call_args_list[1].kwargs["system_prompt"], DAILY_CHAT_FOLLOWUP_SYSTEM_PROMPT)

            st3, _, gen = _dispatch_request(
                "/api/tasks/generate",
                method="POST",
                payload={"raw_task": "帮我规划京都 3 日游", "task_type": "daily_chat", "codex_target": "chatgpt_general", "qa_pairs": []},
            )
            self.assertEqual(st3, 200)
            self.assertEqual(mocked.call_args_list[2].kwargs["system_prompt"], DAILY_CHAT_COMPILE_SYSTEM_PROMPT)
            self.assertIn("京都", gen["result"]["codex_prompt_markdown"])

            st4, _, ref = _dispatch_request(
                "/api/tasks/refine",
                method="POST",
                payload={
                    "raw_task": "帮我规划京都 3 日游",
                    "task_type": "daily_chat",
                    "current_result": gen["result"],
                    "instruction": "增加人均 5000 元预算限制",
                    "history_id": gen["history_id"],
                },
            )
            self.assertEqual(st4, 200)
            self.assertEqual(mocked.call_args_list[3].kwargs["system_prompt"], DAILY_CHAT_REFINE_SYSTEM_PROMPT)
            self.assertIn("5000", ref["result"]["codex_prompt_markdown"])

    def test_network_ssl_and_disconnect_errors_are_not_mislabeled_as_disk_io(self) -> None:
        class _RaisingOpener:
            def __init__(self, exc: Exception) -> None:
                self._exc = exc

            def open(self, req: Any, timeout: int = 90) -> Any:
                raise self._exc

        for exc, expected_phrase in (
            (ssl.SSLEOFError("EOF occurred in violation of protocol"), "HTTPS/TLS"),
            (http.client.RemoteDisconnected("Remote end closed connection"), "网络连接被中断"),
            (ConnectionResetError(54, "Connection reset by peer"), "网络连接被中断"),
        ):
            with mock.patch("backend.ai_client._build_opener", return_value=_RaisingOpener(exc)):
                status, _, data = _dispatch_request(
                    "/api/models",
                    method="POST",
                    payload={
                        "provider": "gemini",
                        "api_format": "gemini",
                        "base_url": "https://generativelanguage.googleapis.com",
                        "api_key": "AIzaSyFakeKey9999",
                    },
                )
                self.assertEqual(status, 503)
                self.assertFalse(data["ok"])
                self.assertIn(expected_phrase, data["error"])
                self.assertNotIn("本地文件读写失败", data["error"])
                self.assertNotIn("AIzaSyFakeKey9999", data["error"])


if __name__ == "__main__":
    unittest.main()
