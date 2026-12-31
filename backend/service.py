"""Transport-neutral AI task actions shared by the native bridge and web server."""

from __future__ import annotations

from typing import Any, Callable, Dict, Tuple
from urllib.parse import unquote

from .ai_client import AIAPIError, generate_json, list_available_models, test_connection
from .config import (
    SettingsError,
    config_is_ready,
    load_config,
    public_config,
    resolve_config_for_request,
    save_config,
    switch_profile,
    updated_config,
)
from .prompts import (
    ANALYZE_SYSTEM_PROMPT,
    COMPILE_SYSTEM_PROMPT,
    DAILY_CHAT_ANALYZE_SYSTEM_PROMPT,
    DAILY_CHAT_COMPILE_SYSTEM_PROMPT,
    DAILY_CHAT_FOLLOWUP_SYSTEM_PROMPT,
    DAILY_CHAT_REFINE_SYSTEM_PROMPT,
    FOLLOWUP_SYSTEM_PROMPT,
    REFINE_SYSTEM_PROMPT,
    build_analyze_user_prompt,
    build_compile_user_prompt,
    build_followup_user_prompt,
    build_refine_user_prompt,
)
from .storage import delete_history_item, edit_prompt, get_history_item, list_history, save_history_item

MAX_REQUEST_BYTES = 2 * 1024 * 1024


def _normalize_questions(raw_questions: Any) -> list:
    """Ensure every question object conforms cleanly to UI expectations."""
    if not isinstance(raw_questions, list):
        return []
    normalized = []
    for idx, q in enumerate(raw_questions, start=1):
        if not isinstance(q, dict):
            continue
        q_type = str(q.get("type") or "single").strip().lower()
        if q_type not in ("single", "multi", "text"):
            q_type = "single"
        raw_opts = q.get("options") or []
        options = []
        if isinstance(raw_opts, list) and q_type != "text":
            for opt in raw_opts:
                if isinstance(opt, dict):
                    label = str(opt.get("label") or opt.get("value") or "").strip()
                    value = str(opt.get("value") or label).strip()
                    if label:
                        options.append(
                            {
                                "value": value,
                                "label": label,
                                "recommended": bool(opt.get("recommended", False)),
                            }
                        )
                elif isinstance(opt, str) and opt.strip():
                    options.append(
                        {"value": opt.strip(), "label": opt.strip(), "recommended": False}
                    )
        if q_type != "text" and not options:
            q_type = "text"

        question_text = str(q.get("question") or "").strip()
        if not question_text:
            continue
        normalized.append(
            {
                "id": str(q.get("id") or f"q{idx}"),
                "category": str(q.get("category") or "需求澄清").strip(),
                "question": question_text,
                "why": str(q.get("why") or "").strip(),
                "type": q_type,
                "options": options,
                "placeholder": str(q.get("placeholder") or "如有补充细节或自定义方案，请在此输入…").strip(),
            }
        )
    return normalized


def _normalize_compiled_result(data: Dict[str, Any]) -> Dict[str, Any]:
    """Normalize Stage 3 / Stage 4 AI response so frontend always has clean fields."""
    cn_summary = data.get("cn_summary") if isinstance(data.get("cn_summary"), dict) else {}
    structured = data.get("structured_spec") if isinstance(data.get("structured_spec"), dict) else {}

    def _as_list(val: Any) -> list:
        if isinstance(val, list):
            return [str(x).strip() for x in val if str(x).strip()]
        if isinstance(val, str) and val.strip():
            return [val.strip()]
        return []

    if not isinstance(data.get("codex_prompt_markdown"), str) or not data["codex_prompt_markdown"].strip():
        raise AIAPIError("模型没有返回有效的提示词，请重试或更换模型。", 502)

    score_raw = data.get("readiness_score", 90)
    try:
        readiness_score = max(0, min(100, int(score_raw)))
    except (TypeError, ValueError):
        readiness_score = 90

    result = {
        "title_cn": str(data.get("title_cn") or "工程任务单").strip(),
        "title_en": str(data.get("title_en") or "Engineering Task").strip(),
        "readiness_score": readiness_score,
        "supervisor_verdict_cn": str(data.get("supervisor_verdict_cn") or "任务单已就绪，可直接派发执行。").strip(),
        "cn_summary": {
            "goal": str(cn_summary.get("goal") or "").strip(),
            "key_decisions": _as_list(cn_summary.get("key_decisions")),
            "deliverables": _as_list(cn_summary.get("deliverables")),
            "guardrails": _as_list(cn_summary.get("guardrails")),
            "verification_plan": _as_list(cn_summary.get("verification_plan")),
        },
        "codex_prompt_markdown": str(data.get("codex_prompt_markdown") or "").strip(),
        "structured_spec": {
            "objective": str(structured.get("objective") or "").strip(),
            "task_type": str(structured.get("task_type") or "").strip(),
            "target_environment": str(structured.get("target_environment") or "").strip(),
            "tech_stack": _as_list(structured.get("tech_stack")),
            "requirements": _as_list(structured.get("requirements")),
            "non_goals": _as_list(structured.get("non_goals")),
            "edge_cases": _as_list(structured.get("edge_cases")),
            "deliverables": _as_list(structured.get("deliverables")),
            "acceptance_criteria": _as_list(structured.get("acceptance_criteria")),
            "verification_commands": _as_list(structured.get("verification_commands")),
        },
    }
    if "change_log_cn" in data:
        result["change_log_cn"] = _as_list(data.get("change_log_cn"))
    return result


class Service:
    """The desktop bridge only exposes these operations, never arbitrary file paths."""

    gemini_generate_fn: Callable[..., Dict[str, Any]] = staticmethod(generate_json)
    gemini_test_fn: Callable[..., Dict[str, Any]] = staticmethod(test_connection)
    gemini_list_models_fn: Callable[..., list] = staticmethod(list_available_models)

    def execute(self, method: str, path: str, body: Dict[str, Any]) -> Tuple[int, Dict[str, Any]]:
        try:
            if not isinstance(body, dict):
                raise SettingsError("请求格式无效。")
            return 200, {"ok": True, **self._dispatch(method, path, body)}
        except AIAPIError as exc:
            status = exc.status_code if 400 <= exc.status_code < 600 else 502
            return status, {"ok": False, "error": exc.message}
        except SettingsError as exc:
            return 400, {"ok": False, "error": str(exc)}
        except OSError:
            return 500, {"ok": False, "error": "本地文件读写失败，请检查磁盘空间和用户目录权限。"}
        except Exception:
            # Do not forward exception reprs: library errors can include request headers.
            return 500, {"ok": False, "error": "操作未完成。请检查模型返回格式或本机配置后重试。"}

    def _dispatch(self, method: str, path: str, body: Dict[str, Any]) -> Dict[str, Any]:
        if method == "GET" and path == "/api/health":
            cfg = load_config()
            return {
                "has_api_key": bool(cfg["api_key"]),
                "is_ready": config_is_ready(cfg),
                "provider": cfg["provider"],
                "api_format": cfg["api_format"],
                "model": cfg["model"],
            }
        if method == "GET" and path == "/api/config":
            return {"config": public_config(load_config())}
        if method == "GET" and path == "/api/history":
            return {"items": list_history()}
        if path.startswith("/api/history/"):
            item_id = unquote(path[len("/api/history/"):]).strip("/")
            if method == "GET":
                item = get_history_item(item_id)
                if item:
                    return {"item": item}
            if method == "DELETE" and delete_history_item(item_id):
                return {"deleted_id": item_id}
            if method == "POST":
                markdown = body.get("codex_prompt_markdown")
                if not isinstance(markdown, str) or not markdown.strip():
                    raise SettingsError("提示词不能为空。")
                if edit_prompt(item_id, markdown):
                    return {"history_id": item_id}
            raise AIAPIError("未找到该历史记录。", 404)
        if method == "POST":
            if path == "/api/config":
                return {"config": public_config(save_config(body))}
            if path == "/api/config/switch":
                return {
                    "config": public_config(
                        switch_profile(
                            str(body.get("provider") or ""),
                            str(body.get("model") or ""),
                        )
                    )
                }
            if path in ("/api/test-connection", "/api/models"):
                cfg = resolve_config_for_request(body)
                if path == "/api/models":
                    cfg.pop("model")
                    return {"models": self.gemini_list_models_fn(**cfg)}
                result = self.gemini_test_fn(**cfg)
                return {"message": f"连接成功，{cfg['model']} 可用。", **result}
            if path in ("/api/tasks/analyze", "/api/tasks/followup", "/api/tasks/generate", "/api/tasks/refine"):
                return self._task(path.rsplit("/", 1)[1], body)
        raise AIAPIError("未找到该功能。", 404)

    def _task(self, action: str, body: Dict[str, Any]) -> Dict[str, Any]:
        task = {
            "raw_task": str(body.get("raw_task") or "").strip(),
            "task_type": str(body.get("task_type") or "feature").strip(),
            "codex_target": str(body.get("codex_target") or "codex_cli").strip(),
            "project_context": str(body.get("project_context") or "").strip(),
        }
        if not task["raw_task"] and action != "refine":
            raise SettingsError("请先描述你想完成的任务。")
        pairs = body.get("qa_pairs") or []
        if not isinstance(pairs, list) or not all(isinstance(q, dict) for q in pairs):
            raise SettingsError("问答记录格式无效。")
        understanding = str(body.get("understanding") or "").strip()
        is_daily = task["task_type"] == "daily_chat"
        if action == "analyze":
            system = DAILY_CHAT_ANALYZE_SYSTEM_PROMPT if is_daily else ANALYZE_SYSTEM_PROMPT
            prompt = build_analyze_user_prompt(**task)
        elif action == "followup":
            system = DAILY_CHAT_FOLLOWUP_SYSTEM_PROMPT if is_daily else FOLLOWUP_SYSTEM_PROMPT
            prompt = build_followup_user_prompt(**task, qa_pairs=pairs)
        elif action == "generate":
            system = DAILY_CHAT_COMPILE_SYSTEM_PROMPT if is_daily else COMPILE_SYSTEM_PROMPT
            prompt = build_compile_user_prompt(**task, qa_pairs=pairs, understanding=understanding)
        else:
            current = body.get("current_result")
            instruction = str(body.get("instruction") or "").strip()
            if not isinstance(current, dict) or not instruction:
                raise SettingsError("请提供当前提示词和修改意见。")
            spec_type = str((current.get("structured_spec") or {}).get("task_type") or "").strip()
            refine_daily = is_daily or spec_type == "daily_chat"
            system = DAILY_CHAT_REFINE_SYSTEM_PROMPT if refine_daily else REFINE_SYSTEM_PROMPT
            prompt = build_refine_user_prompt(
                current_result=current,
                instruction=instruction,
                raw_task=task["raw_task"],
                task_type="daily_chat" if refine_daily else task["task_type"],
            )
        res = self.gemini_generate_fn(
            **updated_config(load_config(), {}),
            system_prompt=system,
            user_prompt=prompt,
            temperature=0.35 if action in ("analyze", "followup") else 0.25,
        )
        data = res["data"]
        result = {"model": res["model"], "usage": res["usage"]}
        if action in ("analyze", "followup"):
            questions = _normalize_questions(data.get("questions"))
            note = str(data.get("supervisor_note") or "").strip()
            if action == "analyze":
                ambiguities = data.get("ambiguities")
                result["analysis"] = {
                    "understanding": str(data.get("understanding") or "").strip(),
                    "supervisor_note": note,
                    "ambiguities": [str(a).strip() for a in ambiguities if str(a).strip()]
                    if isinstance(ambiguities, list) else [],
                    "questions": questions,
                }
            else:
                result["followup"] = {
                    "ready_to_dispatch": data.get("ready_to_dispatch") is True or not questions,
                    "supervisor_note": note,
                    "questions": questions,
                }
            return result

        compiled = _normalize_compiled_result(data)
        record = {
            **task, "understanding": understanding, "qa_pairs": pairs,
            "model": res["model"], "result": compiled,
        }
        # Keep the question options so reopened tasks are fully editable.
        if "questions" in body:
            record["questions"] = _normalize_questions(body["questions"])
        if isinstance(body.get("ambiguities"), list):
            record["ambiguities"] = [str(v) for v in body["ambiguities"]]
        try:
            saved = save_history_item(record, item_id=str(body.get("history_id") or "").strip() or None)
        except (OSError, SettingsError):
            # A successful (potentially billable) result must survive a storage failure.
            return {**result, "result": compiled, "history_id": None,
                    "warning": "无法写入历史记录，请先复制或导出提示词。"}
        return {**result, "result": compiled, "history_id": saved["id"]}
