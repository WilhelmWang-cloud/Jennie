"""Local JSON history. Always resolve the active profile at call time."""

from __future__ import annotations

import json
import threading
import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from . import config
from .files import write_json

MAX_HISTORY_ITEMS = 50
_LOCK = threading.RLock()


def _read_all() -> List[Dict[str, Any]]:
    path = config.DATA_DIR / "history.json"
    try:
        items = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(items, list) and all(isinstance(i, dict) and isinstance(i.get("result"), dict) for i in items):
            return items
    except FileNotFoundError:
        return []
    except (OSError, ValueError):
        pass
    raise config.SettingsError("无法读取 history.json。为保护历史记录，已停止写入，请先备份并检查这个文件。")


def _write_all(items: List[Dict[str, Any]]) -> None:
    write_json(config.DATA_DIR / "history.json", items[:MAX_HISTORY_ITEMS])


def list_history() -> List[Dict[str, Any]]:
    with _LOCK:
        items = _read_all()
    summaries = []
    for item in items:
        result = item["result"]
        summaries.append({
            "id": item.get("id"),
            "created_at": item.get("created_at"),
            "updated_at": item.get("updated_at"),
            "task_type": item.get("task_type", ""),
            "codex_target": item.get("codex_target", ""),
            "title_cn": result.get("title_cn") or item.get("raw_task", "")[:48],
            "title_en": result.get("title_en") or "",
            "raw_task_preview": (item.get("raw_task") or "")[:120],
        })
    return summaries


def get_history_item(item_id: str) -> Optional[Dict[str, Any]]:
    with _LOCK:
        return next((item for item in _read_all() if item.get("id") == item_id), None)


def save_history_item(record: Dict[str, Any], item_id: Optional[str] = None) -> Dict[str, Any]:
    now = datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")
    with _LOCK:
        items = _read_all()
        previous = next((item for item in items if item.get("id") == item_id), None) if item_id else None
        if previous:
            items.remove(previous)
        saved = {
            **(previous or {}), **record,
            "id": previous["id"] if previous else uuid.uuid4().hex[:12],
            "created_at": previous["created_at"] if previous else now,
            "updated_at": now,
        }
        _write_all([saved, *items])
        return saved


def edit_prompt(item_id: str, markdown: str) -> bool:
    with _LOCK:
        item = get_history_item(item_id)
        if item is None:
            return False
        item["result"]["codex_prompt_markdown"] = markdown
        save_history_item(item, item_id)
        return True


def delete_history_item(item_id: str) -> bool:
    with _LOCK:
        items = _read_all()
        filtered = [item for item in items if item.get("id") != item_id]
        if len(filtered) == len(items):
            return False
        _write_all(filtered)
        return True
