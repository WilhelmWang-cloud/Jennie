"""Playwright integration test and optional README screenshots, entirely offline."""

from __future__ import annotations

import argparse
import json
import os
import sys
import tempfile
import threading
from pathlib import Path
from unittest.mock import patch

from playwright.sync_api import expect, sync_playwright

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from backend import VERSION, config
from backend.prompts import ANALYZE_SYSTEM_PROMPT, FOLLOWUP_SYSTEM_PROMPT, REFINE_SYSTEM_PROMPT
from backend.server import DispatcherHandler, create_server

BRIEF = "给笔记应用加一个搜索框，输入时就能筛选笔记。\n希望标题和正文都能搜到，匹配的文字在列表里高亮显示。"
PROMPT = """## Goal

Add live search to the notes list. Search both titles and body text, and highlight matching text in the results.

## Implementation

1. Reuse the existing search field and list components.
2. Filter notes locally, ignoring case and surrounding whitespace.
3. Highlight matches using text nodes. Preserve the original note content and order.

## Acceptance criteria

- Clearing the query restores every note.
- An empty result shows a clear message.
- Test Chinese input, mixed case and special characters."""


def offline_model(*, system_prompt, model, **kwargs):
    if system_prompt == ANALYZE_SYSTEM_PROMPT:
        data = {
            "understanding": "在笔记列表中实时搜索标题和正文，高亮匹配文字。",
            "supervisor_note": "确认搜索范围和匹配方式后，就可以生成提示词。",
            "questions": [
                {"category": "搜索范围", "question": "在哪里搜索笔记？", "type": "single",
                 "options": [{"label": "本机笔记", "recommended": True}, "云端笔记"]},
                {"category": "匹配规则", "question": "如何处理大小写和空格？", "type": "multi",
                 "options": [{"label": "忽略大小写", "recommended": True},
                             {"label": "去掉首尾空格", "recommended": True}]},
            ]}
    elif system_prompt == FOLLOWUP_SYSTEM_PROMPT:
        data = {"ready_to_dispatch": True, "supervisor_note": "可以生成了。"}
    else:
        refined = system_prompt == REFINE_SYSTEM_PROMPT
        data = {
            "title_cn": "笔记实时搜索与高亮", "title_en": "Live Note Search",
            "readiness_score": 96,
            "supervisor_verdict_cn": "搜索范围和匹配规则已确认，可以开始实现。",
            "cn_summary": {
                "goal": "输入关键词时筛选本机笔记，高亮标题和正文中的匹配文字。",
                "key_decisions": ["忽略大小写和首尾空格", "保持原有的笔记顺序"],
                "deliverables": ["可实时筛选的搜索框", "匹配文字高亮与空结果提示"],
                "guardrails": ["保留笔记原文，不向服务器发送搜索内容"],
                "verification_plan": ["验证中文输入、特殊字符和清空搜索框"],
            },
            "codex_prompt_markdown": PROMPT + ("\n- Support Escape to clear the query." if refined else ""),
            "structured_spec": {"objective": "Live note search", "task_type": "feature"},
        }
    return {"data": data, "model": model, "usage": {}}


def exercise(page, screenshots):
    errors = []
    page.on("pageerror", lambda err: errors.append(str(err)))
    page.set_default_timeout(6500)
    page.wait_for_selector("html[data-ready=true]")
    page.evaluate("document.fonts.ready")
    get = page.locator

    def capture(name):
        if screenshots:
            expect(get("#toast")).not_to_be_visible()
            page.evaluate("""async () => {
                const image = new Image();
                image.src = '/assets/wallpaper.png';
                await image.decode();
                await new Promise(done => requestAnimationFrame(() => requestAnimationFrame(done)));
            }""")
            screenshots.mkdir(parents=True, exist_ok=True)
            page.screenshot(path=screenshots / (name + ".png"), animations="disabled")

    def layout(width, height):
        page.set_viewport_size({"width": width, "height": height})
        assert page.evaluate("""() => ['.topbar', '#workspace', '.stage:not([hidden])']
            .every(s => { const node = document.querySelector(s);
                          return node.scrollWidth <= node.clientWidth + 1; })"""), (width, height)

    for size in ((390, 844), (804, 561), (820, 600), (1024, 640), (1440, 900), (1280, 820)):
        layout(*size)
    page.keyboard.press("Control+,")
    expect(get("#settings-modal")).to_be_visible()
    get("#cfg-api-key").fill("fake-reset-on-switch")
    get("#btn-toggle-key").click()
    get("#cfg-provider").select_option("ollama")
    expect(get("#cfg-api-key")).to_have_value("")
    expect(get("#cfg-api-key")).to_have_attribute("type", "password")
    get("#btn-fetch-models").click()
    expect(get("#test-conn-result")).to_contain_text("已获取")
    get("#btn-test-conn").click()
    expect(get("#test-conn-result")).to_contain_text("连接成功")
    get("[data-preference=appearance]").click()
    expect(get("#app-version")).to_have_text("Jennie " + VERSION)
    get("#cfg-opaque").check()
    expect(get("html")).to_have_attribute("data-opaque", "")
    expect(get("#cfg-glass-opacity")).to_be_disabled()
    get("#cfg-opaque").uncheck()
    expect(get("#cfg-glass-opacity")).to_be_enabled()
    get("[data-settings-opacity='22']").click()
    expect(get("#cfg-opacity-value")).to_have_text("22%")
    get("[data-settings-opacity='42']").click()
    expect(get("#cfg-opacity-value")).to_have_text("42%")
    get("#btn-save-settings").click()
    expect(get("#settings-modal")).not_to_be_visible()
    get("#btn-glass-control").click()
    expect(get("#glass-popover")).to_be_visible()
    get("[data-opacity-preset='22']").click()
    expect(get("#popover-opacity-value")).to_have_text("22%")
    assert page.evaluate("getComputedStyle(document.documentElement).getPropertyValue('--glass-opacity').trim()") == "0.22"
    get("[data-opacity-preset='42']").click()
    expect(get("#popover-opacity-value")).to_have_text("42%")
    page.keyboard.press("Escape")
    expect(get("#glass-popover")).not_to_be_visible()
    get("#btn-status-pill").click()
    expect(get("#model-popover")).to_be_visible()
    get("[data-switch-model='qwen2.5-coder:14b']").click()
    expect(get("#model-popover")).not_to_be_visible()
    expect(get("#status-text")).to_have_text("Qwen 2.5 Coder 14B")
    get("#btn-status-pill").click()
    get("[data-switch-model='qwen2.5:14b']").click()
    expect(get("#status-text")).to_have_text("Qwen 2.5 14B")
    expect(get("#status-dot")).to_have_class("ready")
    get("#select-task-type").select_option("daily_chat")
    expect(get("#select-codex-target")).to_have_value("chatgpt_general")
    expect(get("#brief-title")).to_have_text("你想和 ChatGPT 聊什么？")
    expect(get("#example-list .example")).to_have_count(3)
    get("#select-task-type").select_option("feature")
    expect(get("#select-codex-target")).to_have_value("codex_cli")
    expect(get("#brief-title")).to_have_text("你想让 Codex 做什么？")
    get("#input-raw-task").fill(BRIEF)
    get("#btn-context").click()
    get("#input-project-context").fill("已有搜索框和笔记列表，请复用现有组件。")
    get("#btn-save-context").click()
    get("#input-raw-task").blur()
    for mode in ("light", "dark"):
        page.emulate_media(color_scheme=mode)
        expect(get("html")).to_have_attribute("data-mode", mode)
        capture("home-" + mode)
    page.emulate_media(color_scheme="light")
    page.keyboard.press("Control+Enter")
    expect(get(".question")).to_have_count(2)
    get("#btn-apply-recommended").click()
    expect(get(".q-option[aria-pressed=true]")).to_have_count(3)
    get("#btn-followup").click()
    expect(get("#followup-ready-banner")).to_be_visible()
    page.keyboard.press("Control+Enter")
    expect(get("#edit-state")).to_have_text("已保存到本机")
    expect(get("#prompt-view-raw")).to_have_value(PROMPT)
    for size in ((804, 561), (1024, 640), (1280, 820)):
        layout(*size)
    capture("result")
    get("#btn-back-stage2").click()
    get(".q-custom-input").first.fill("只处理本机数据")
    expect(get('[data-step="3"]')).to_be_disabled()
    get(".q-custom-input").first.fill("")
    get('[data-step="3"]').click()
    get("#btn-open-refine").click()
    get("#input-refine").fill("增加 Esc 键清空搜索框。")
    get("#btn-refine").click()
    expect(get("#prompt-view-preview")).to_contain_text("Support Escape")
    get("[data-view=raw]").click()
    edited = PROMPT + "\n- Keep keyboard focus after clearing."
    get("#prompt-view-raw").fill(edited)
    page.keyboard.press("Control+s")
    expect(get("#edit-state")).to_have_text("已保存到本机")
    for ext in ("md", "json"):
        with page.expect_download() as download:
            get("#btn-export-" + ext).click()
        value = download.value.path().read_text(encoding="utf-8")
        assert (value.strip() if ext == "md" else json.loads(value)["codex_prompt_markdown"]) == edited
    page.keyboard.press("Control+n")
    expect(get("#input-raw-task")).to_have_value("")
    page.keyboard.press("Control+Shift+h")
    get("#history-search").fill("搜索")
    expect(get(".restore")).to_have_count(1)
    get(".restore").click()
    expect(get("#prompt-view-raw")).to_have_value(edited)
    get("#btn-history").click()
    get(".history-item .icon-button").click()
    get("#btn-confirm").click()
    expect(get(".history-item")).to_have_count(0)
    assert not errors, errors
    print("Passed: layout, preferences, credentials, models, task, Q&A, refine, edit, exports, history")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--channel", help="Use an installed browser, e.g. chrome")
    parser.add_argument("--screenshots", type=Path)
    args = parser.parse_args()
    for key in list(os.environ):
        if key.startswith(("GEMINI_", "AI_", "OPENAI_", "ANTHROPIC_")):
            del os.environ[key]
    with tempfile.TemporaryDirectory() as tmp, sync_playwright() as p:
        config.DATA_DIR = Path(tmp)
        config.CONFIG_PATH = config.DATA_DIR / "config.json"
        DispatcherHandler.gemini_generate_fn = staticmethod(offline_model)
        DispatcherHandler.gemini_test_fn = staticmethod(lambda **kwargs: {})
        DispatcherHandler.gemini_list_models_fn = staticmethod(lambda **kwargs: config.get_provider_meta("ollama")["models"])
        server, port = create_server(port=0, quiet=True)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            browser = p.chromium.launch(channel=args.channel, headless=True)
            page = browser.new_page(reduced_motion="reduce", color_scheme="light", locale="zh-CN")
            with patch("backend.ai_client._build_opener", side_effect=AssertionError("Unexpected network call")):
                page.goto(f"http://127.0.0.1:{port}")
                exercise(page, args.screenshots)
            browser.close()
        finally:
            server.shutdown()
            server.server_close()


if __name__ == "__main__":
    main()
