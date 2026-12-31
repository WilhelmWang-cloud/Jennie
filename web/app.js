(() => {
  "use strict";

  const $ = (selector, root = document) => root.querySelector(selector);
  const $$ = (selector, root = document) => Array.from(root.querySelectorAll(selector));
  const root = document.documentElement;
  const desktop = !!root.dataset.platform;
  const mac = root.dataset.platform === "darwin" || (!desktop && /Mac/.test(navigator.platform));
  const bridge = () => window.pywebview.api;

  const ICONS = {
    down: "M6 9l6 6 6-6",
    right: "m9 6 6 6-6 6",
    left: "m15 6-6 6 6 6",
    arrow: "M4 12h16m-7-7 7 7-7 7",
    eye: "M2 12Q12-3 22 12 12 27 2 12ZM15.5 12a3.5 3.5 0 1 1-7 0 3.5 3.5 0 0 1 7 0Z",
    compose: "M13 4H6a3 3 0 0 0-3 3v11a3 3 0 0 0 3 3h11a3 3 0 0 0 3-3v-7M17.8 3.2a2.1 2.1 0 0 1 3 3L12 15l-4 1 1-4Z",
    history: "M3.4 8.3A9.5 9.5 0 1 1 3 15m0-11v5h5m4-2v5l3.5 2",
    settings: "M9.7 3a1.5 1.5 0 0 1 1.5-1h1.6a1.5 1.5 0 0 1 1.5 1l.5 1.7 1.8 1 1.8-.4a1.5 1.5 0 0 1 1.6.7l.9 1.6a1.5 1.5 0 0 1-.2 1.7L19.5 11v2l1.2 1.7a1.5 1.5 0 0 1 .2 1.7L20 18a1.5 1.5 0 0 1-1.6.7l-1.8-.4-1.8 1-.5 1.7a1.5 1.5 0 0 1-1.5 1h-1.6a1.5 1.5 0 0 1-1.5-1l-.5-1.7-1.8-1-1.8.4A1.5 1.5 0 0 1 4 18l-.9-1.6a1.5 1.5 0 0 1 .2-1.7L4.5 13v-2L3.3 9.3a1.5 1.5 0 0 1-.2-1.7L4 6a1.5 1.5 0 0 1 1.6-.7l1.8.4 1.8-1ZM15.5 12a3.5 3.5 0 1 1-7 0 3.5 3.5 0 0 1 7 0Z",
    "plus-circle": "M22 12a10 10 0 1 1-20 0 10 10 0 0 1 20 0ZM12 7.5v9m-4.5-4.5h9",
    "check-circle": "M22 12a10 10 0 1 1-20 0 10 10 0 0 1 20 0ZM7.5 12l3 3 6-6",
    clear: "M22 12a10 10 0 1 1-20 0 10 10 0 0 1 20 0ZM9 9l6 6m0-6-6 6",
    layers: "m2 7 10-5 10 5-10 5ZM2 12l10 5 10-5M2 17l10 5 10-5",
    terminal: "M5 4h14a2 2 0 0 1 2 2v12a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2ZM7 9l3 3-3 3m6 0h4",
    sparkles: "M9 4.5C10.3 10.5 11.5 12 17.5 13 11.5 14.4 10 15.5 9 21.5 7.5 15.5 6.3 14.3 1 13 6.5 11.7 7.7 10.5 9 4.5ZM18 1.5v7m-3.5-3.5h7m-2 11.5v5m-2.5-2.5h5",
    refresh: "M20.5 9a9 9 0 0 0-15-3L3 9m0-5v5h5m-4.5 6a9 9 0 0 0 15 3l2.5-3m0 5v-5h-5",
    question: "M21 11.5a9 9 0 0 1-9 9c-1.8 0-3.2-.4-4-.8L3 21l1.3-5A9 9 0 1 1 21 11.5ZM9.5 9a2.5 2.5 0 1 1 4 2L12 12.5V13m0 3h.01",
    target: "M21 12a9 9 0 1 1-9-9m4 9a4 4 0 1 1-4-4m0 4 6-6m-1 1V4l3-3v3h3l-3 3Z",
    copy: "M10 8h9a2 2 0 0 1 2 2v10a2 2 0 0 1-2 2h-9a2 2 0 0 1-2-2V10a2 2 0 0 1 2-2ZM4 16H3a1 1 0 0 1-1-1V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1",
    check: "m4.5 12 5 5 10-11",
    download: "M12 2v13m-5-5 5 5 5-5M4 15v4a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2v-4",
    close: "M6 6l12 12m0-12L6 18",
    search: "M18 10.5a7.5 7.5 0 1 1-15 0 7.5 7.5 0 1 1 15 0ZM16 16l5 5",
    trash: "M3 6h18M9 5V3h6v2M5 6l1 14a1 1 0 0 0 1 1h10a1 1 0 0 0 1-1l1-14M10 10v7m4-7v7",
    alert: "M22 12a10 10 0 1 1-20 0 10 10 0 0 1 20 0ZM12 7v6m0 4h.01",
    glass: "M9 3h9a3 3 0 0 1 3 3v9a3 3 0 0 1-3 3H9a3 3 0 0 1-3-3V6a3 3 0 0 1 3-3ZM6 9H5a2 2 0 0 0-2 2v8a2 2 0 0 0 2 2h8a2 2 0 0 0 2-2v-1"
  };

  function icon(name) {
    return `<svg class="icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="${ICONS[name]}"/></svg>`;
  }

  const EXAMPLES = [
    {
      title: "整理下载文件夹", caption: "Python · 脚本自动化", art: "folder", type: "automation",
      task: "写一个 Python 命令行工具，把下载文件夹中的图片、文档、压缩包和安装包按类型、年月归档。先预览移动计划，遇到同名文件自动加序号，记录操作日志，方便回溯。",
      context: "macOS，Python 3.9 及以上，尽量只用标准库。支持 --dry-run，默认不覆盖任何文件。"
    },
    {
      title: "添加登录验证", caption: "FastAPI · 新功能开发", art: "shield", type: "feature",
      task: "为现有 FastAPI 服务增加 JWT 登录鉴权，支持访问令牌和刷新令牌，并为登录和敏感写入接口加上 IP 与用户维度的限流。保留原有公开接口，补齐自动化测试。",
      context: "项目位于 app/，使用 FastAPI、Pydantic v2、SQLAlchemy 2.0 和 pytest。"
    },
    {
      title: "优化表格性能", caption: "React · 重构优化", art: "gauge", type: "refactor", target: "chatgpt_codex",
      task: "订单列表超过 3000 条时，筛选、勾选和滚动明显卡顿。请定位性能瓶颈并优化，保留筛选、排序、批量导出和勾选行为，给出优化前后的性能对比。",
      context: "React 18、TypeScript、Vite。入口文件为 src/pages/Orders/OrderTable.tsx。"
    },
    {
      title: "修复购物车计数", caption: "Vue · Bug 修复", art: "cart", type: "bugfix", target: "ide_agent",
      task: "连续点击两次删除购物车中的同一商品，页面角标会少算一件，刷新后恢复。请还原问题、修复并补上重复操作和失败回滚测试。",
      context: "Vue 3、Pinia、Vitest，保持现有接口不变。"
    },
    {
      title: "补齐订单测试", caption: "pytest · 测试补全", art: "test", type: "testing",
      task: "为订单服务补齐支付状态流转的测试，覆盖重复通知、延迟到达、退款和超时。不要向真实支付服务发起请求。",
      context: "Python 3.12、pytest，使用本地测试数据库和可控时钟。"
    },
    {
      title: "设计离线笔记", caption: "SwiftUI · 架构原型", art: "notes", type: "architecture", target: "chatgpt_codex",
      task: "设计一个离线优先的 Mac 笔记原型，支持新建、全文搜索、标签筛选和 Markdown 导出。给出数据模型和最小可运行的三栏界面。",
      context: "SwiftUI + SwiftData，保留系统快捷键，第一版不接入云同步。"
    }
  ];

  const DAILY_CHAT_EXAMPLES = [
    {
      title: "规划轻松旅行攻略", caption: "ChatGPT · 日常聊天", art: "compass", type: "daily_chat", target: "chatgpt_general",
      task: "我想请 ChatGPT 帮我规划一次 3 天 2 晚的京都慢节奏旅行，不想特种兵打卡，希望兼顾安静街区、当地美食和避开人流的小众去处。",
      context: "两个人出行，预算中等偏舒适，偏好步行和公共交通，不吃生食。"
    },
    {
      title: "润色重要工作邮件", caption: "ChatGPT · 日常聊天", art: "mail", type: "daily_chat", target: "chatgpt_general",
      task: "我想让 ChatGPT 帮我写一封礼貌但立场坚定的邮件，向合作方说明原定交付时间需要顺延 3 天，同时给出稳妥的阶段性进展和补偿方案。",
      context: "对方是长期合作的外部客户，语气要专业真诚、不卑不亢。"
    },
    {
      title: "理性对比做决策", caption: "ChatGPT · 日常聊天", art: "balance", type: "daily_chat", target: "chatgpt_general",
      task: "我想让 ChatGPT 帮我客观分析该不该换一份薪资更高但通勤时间翻倍的工作，希望它从长期发展、生活质量和隐性成本多维度帮我理清思路。",
      context: "目前工作较稳定但成长见顶，新机会是核心业务团队，单程通勤约 55 分钟。"
    }
  ];

  // Monochrome Apple Liquid Glass icons for example cards (zero color tint).
  const artwork = {
    folder: "M3 7a2 2 0 0 1 2-2h4.2l2 2H19a2 2 0 0 1 2 2v8a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2Z",
    shield: "M12 3 5 6v6c0 4.6 3 7.8 7 9 4-1.2 7-4.4 7-9V6l-7-3Zm-2.6 9.3 2 2 3.8-4.2",
    gauge: "M4.6 17.5a8.5 8.5 0 1 1 14.8 0M12 13l4-4M12 13a1.2 1.2 0 1 0 0 .01",
    cart: "M4 5h2.2l2.1 9.5a1.5 1.5 0 0 0 1.5 1.2h7.4a1.5 1.5 0 0 0 1.4-1.1L20 8H7.2M10 19.5a.8.8 0 1 0 0 .01M17 19.5a.8.8 0 1 0 0 .01",
    test: "M9 4h6a1 1 0 0 1 1 1v1H8V5a1 1 0 0 1 1-1ZM6 6h12a2 2 0 0 1 2 2v11a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2Zm3 7.5 2 2 4-4.2",
    notes: "M6 4h12a2 2 0 0 1 2 2v12a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2Zm3 5h6M9 13h6M9 17h4",
    compass: "M12 22a10 10 0 1 1 0-20 10 10 0 0 1 0 20Zm3.6-13.6-2.2 5.4-5.4 2.2 2.2-5.4 5.4-2.2Z",
    mail: "M4 6h16a2 2 0 0 1 2 2v8a2 2 0 0 1-2 2H4a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2Zm0 2 8 5 8-5",
    balance: "M12 4v16M5 8h14M7 8l-3 6h6l-3-6Zm10 0-3 6h6l-3-6ZM8 20h8"
  };

  let activeExamplePool = EXAMPLES;
  function renderExamples(offset = 0, daily = $type?.value === "daily_chat") {
    activeExamplePool = daily ? DAILY_CHAT_EXAMPLES : EXAMPLES;
    const start = daily ? 0 : offset;
    $("#btn-shuffle").hidden = daily;
    $("#example-list").innerHTML = activeExamplePool.slice(start, start + 3).map((item, i) => {
      return `<button class="example glass" data-example="${i + start}">
        <span class="art" aria-hidden="true"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"><path d="${artwork[item.art]}"/></svg></span>
        <span><strong>${item.title}</strong><small>${item.caption}</small></span>
        <span data-icon="right">${icon("right")}</span></button>`;
    }).join("");
  }


  function escapeHtml(str) {
    return String(str ?? "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#39;");
  }

  /* ---------- Safe Lightweight Markdown Renderer ---------- */

  function renderInlineMarkdown(text) {
    let html = escapeHtml(text);
    html = html.replace(/`([^`]+)`/g, "<code>$1</code>");
    html = html.replace(/\*\*([^*]+)\*\*/g, "<strong>$1</strong>");
    html = html.replace(/\*([^*]+)\*/g, "<em>$1</em>");
    return html;
  }

  function renderMarkdown(md) {
    const lines = String(md || "").replace(/\r\n/g, "\n").split("\n");
    const out = [];
    let inCode = false;
    let codeBuf = [];
    let listMode = null; // "ul" | "ol"

    const closeList = () => {
      if (listMode) {
        out.push(`</${listMode}>`);
        listMode = null;
      }
    };

    for (const line of lines) {
      if (line.trim().startsWith("```")) {
        closeList();
        if (!inCode) {
          inCode = true;
          codeBuf = [];
        } else {
          out.push(`<pre><code>${escapeHtml(codeBuf.join("\n"))}</code></pre>`);
          inCode = false;
          codeBuf = [];
        }
        continue;
      }
      if (inCode) {
        codeBuf.push(line);
        continue;
      }

      const trimmed = line.trim();
      if (!trimmed) {
        closeList();
        continue;
      }

      const headingMatch = trimmed.match(/^(#{1,3})\s+(.*)$/);
      if (headingMatch) {
        closeList();
        const level = headingMatch[1].length;
        out.push(`<h${level}>${renderInlineMarkdown(headingMatch[2])}</h${level}>`);
        continue;
      }

      const ulMatch = trimmed.match(/^[-*]\s+(.*)$/);
      if (ulMatch) {
        if (listMode !== "ul") {
          closeList();
          listMode = "ul";
          out.push("<ul>");
        }
        out.push(`<li>${renderInlineMarkdown(ulMatch[1])}</li>`);
        continue;
      }

      const olMatch = trimmed.match(/^\d+\.\s+(.*)$/);
      if (olMatch) {
        if (listMode !== "ol") {
          closeList();
          listMode = "ol";
          out.push("<ol>");
        }
        out.push(`<li>${renderInlineMarkdown(olMatch[1])}</li>`);
        continue;
      }

      closeList();
      out.push(`<p>${renderInlineMarkdown(trimmed)}</p>`);
    }

    closeList();
    if (inCode) {
      out.push(`<pre><code>${escapeHtml(codeBuf.join("\n"))}</code></pre>`);
    }
    return out.join("\n");
  }


  const MIN_GLASS_OPACITY = 10;
  const MAX_GLASS_OPACITY = 95;
  const DEFAULT_GLASS_OPACITY = 42;

  function clampOpacity(value, fallback = DEFAULT_GLASS_OPACITY) {
    const n = Math.round(Number(value));
    return Number.isFinite(n) ? Math.max(MIN_GLASS_OPACITY, Math.min(MAX_GLASS_OPACITY, n)) : fallback;
  }

  const state = {
    step: 1, config: null, context: "", analysis: null, answers: [], result: null,
    historyId: null, dirty: false, promptSaved: "", snapshot: "", resultAnswers: "", busy: false,
    prefs: { theme: "system", opaque: false, glass_opacity: DEFAULT_GLASS_OPACITY }, nativeGlass: false,
  };
  const mediaDark = matchMedia("(prefers-color-scheme: dark)");
  const reduceTransparency = matchMedia("(prefers-reduced-transparency: reduce)");
  const highContrast = matchMedia("(prefers-contrast: more)");
  const forcedColors = matchMedia("(forced-colors: active)");
  const $task = $("#input-raw-task");
  const $type = $("#select-task-type");
  const $target = $("#select-codex-target");
  const $settings = $("#settings-modal");
  const $context = $("#context-modal");
  const $history = $("#history-modal");
  const $refine = $("#refine-modal");
  const $raw = $("#prompt-view-raw");

  function shortcut(key) {
    return (mac ? "⌘" : "Ctrl+") + key.replace("Shift+", mac ? "⇧" : "Shift+").replace("Enter", mac ? "↵" : "Enter");
  }

  function toast(text) {
    const node = $("#toast");
    clearTimeout(toast.timer);
    node.textContent = text;
    node.hidden = false;
    toast.timer = setTimeout(() => { node.hidden = true; }, 2600);
  }

  function errorMessage(message) {
    $("#banner-message").textContent = message;
    $("#global-banner").hidden = false;
  }

  async function api(path, body, method = body === undefined ? "GET" : "POST") {
    let res;
    if (desktop) {
      res = await bridge().request(method, path, body || {});
    } else {
      const options = { method };
      if (body !== undefined) {
        options.headers = { "Content-Type": "application/json" };
        options.body = JSON.stringify(body);
      }
      try {
        const response = await fetch(path, options);
        res = await response.json();
      } catch {
        throw new Error("无法连接本地服务，请检查程序是否仍在运行。");
      }
    }
    if (!res.ok) throw new Error(res.error || "操作未完成，请重试。");
    return res;
  }

  function closeGlassPopover() {
    const popover = $("#glass-popover");
    if (!popover || popover.hidden) return;
    popover.hidden = true;
    $("#btn-glass-control")?.setAttribute("aria-expanded", "false");
  }

  function closeModelPopover() {
    const popover = $("#model-popover");
    if (!popover || popover.hidden) return;
    popover.hidden = true;
    $("#btn-status-pill")?.setAttribute("aria-expanded", "false");
  }

  function closePopovers() {
    closeGlassPopover();
    closeModelPopover();
  }

  function showDialog(dialog) {
    closePopovers();
    $("#global-banner").hidden = true;
    dialog.showModal();
    syncChrome();
  }

  function confirmAction(title, message, label) {
    const dialog = $("#confirm-modal");
    $("#confirm-title").textContent = title;
    $("#confirm-message").textContent = message;
    $("#btn-confirm").textContent = label;
    dialog.returnValue = "cancel";
    showDialog(dialog);
    return new Promise(resolve => {
      dialog.addEventListener("close", () => resolve(dialog.returnValue === "confirm"), { once: true });
    });
  }

  function showLoading(title, hint) {
    state.busy = true;
    $("#loading-title").textContent = title;
    $("#loading-subtitle").textContent = hint;
    showDialog($("#loading-overlay"));
  }

  function hideLoading() {
    $("#loading-overlay").close();
    state.busy = false;
  }

  function syncChrome() {
    if (!desktop || !window.pywebview?.api?.set_chrome) return;
    const useNative = state.nativeGlass && !root.hasAttribute("data-opaque") && innerWidth > 780;
    root.dataset.glass = useNative ? "native" : "web";
    const theme = mac ? root.dataset.theme : (forcedColors.matches ? "system" : root.dataset.mode);
    bridge().set_chrome(theme || "system", useNative && !$("dialog[open]")).catch(() => {
      root.dataset.glass = "web";
    });
  }

  function syncOpacityControls(opacity, isOpaque, theme) {
    const pct = `${((opacity - MIN_GLASS_OPACITY) / (MAX_GLASS_OPACITY - MIN_GLASS_OPACITY)) * 100}%`;
    for (const [sliderSel, outSel] of [
      ["#popover-glass-opacity", "#popover-opacity-value"],
      ["#cfg-glass-opacity", "#cfg-opacity-value"]
    ]) {
      const slider = $(sliderSel);
      const output = $(outSel);
      if (slider) {
        slider.value = String(opacity);
        slider.style.setProperty("--range-pct", pct);
      }
      if (output) output.textContent = `${opacity}%`;
    }
    const cfgSlider = $("#cfg-glass-opacity");
    const cfgGroup = $("#cfg-opacity-group");
    if (cfgSlider) cfgSlider.disabled = !!isOpaque;
    if (cfgGroup) cfgGroup.classList.toggle("is-disabled", !!isOpaque);
    const hint = $("#cfg-opacity-hint");
    if (hint) {
      hint.textContent = isOpaque
        ? "已开启「降低透明度」，关闭后可自由调节玻璃透光程度。"
        : "调节主界面和弹窗玻璃的透光程度，可在顶部玻璃图标处实时预览。";
    }
    $$("[data-opacity-preset]").forEach(btn => {
      btn.setAttribute("aria-pressed", String(!isOpaque && Number(btn.dataset.opacityPreset) === opacity));
    });
    $$("[data-settings-opacity]").forEach(btn => {
      btn.setAttribute("aria-pressed", String(!isOpaque && Number(btn.dataset.settingsOpacity) === opacity));
    });
    $$("[data-theme-quick]").forEach(btn => {
      btn.setAttribute("aria-pressed", String(btn.dataset.themeQuick === theme));
    });
  }

  function applyAppearance({theme, opaque, glass_opacity}) {
    const resolvedTheme = ["light", "dark", "system"].includes(theme) ? theme : "system";
    const opacity = clampOpacity(glass_opacity, state.prefs.glass_opacity);
    const ratio = opacity / 100;
    const effectiveOpaque = !!(opaque || reduceTransparency.matches || highContrast.matches || forcedColors.matches);
    root.dataset.theme = resolvedTheme;
    root.dataset.mode = resolvedTheme === "system" ? (mediaDark.matches ? "dark" : "light") : resolvedTheme;
    root.toggleAttribute("data-opaque", effectiveOpaque);
    root.style.setProperty("--glass-opacity", ratio.toFixed(2));
    root.style.setProperty("--glass-blur", `${Math.round(18 + ratio * 22)}px`);
    root.style.setProperty("--glass-saturate", `${Math.round(205 - ratio * 55)}%`);
    syncOpacityControls(opacity, effectiveOpaque, resolvedTheme);
    syncChrome();
  }

  async function loadAppearance() {
    if (desktop) {
      const data = await bridge().appearance(null);
      state.prefs = {
        theme: data.theme,
        opaque: !!data.opaque,
        glass_opacity: clampOpacity(data.glass_opacity)
      };
      state.nativeGlass = data.native_glass;
    } else {
      try {
        const raw = localStorage.getItem("jennie.appearance") || localStorage.getItem("promptglass.appearance");
        const prefs = JSON.parse(raw);
        if (["light","dark","system"].includes(prefs?.theme)) {
          state.prefs = {
            theme: prefs.theme,
            opaque: !!prefs.opaque,
            glass_opacity: clampOpacity(prefs.glass_opacity)
          };
        }
      } catch { /* Private browsing can turn off localStorage. */ }
    }
    applyAppearance(state.prefs);
  }

  function readPreferences() {
    return {
      theme: $("#cfg-theme").value,
      opaque: $("#cfg-opaque").checked,
      glass_opacity: clampOpacity($("#cfg-glass-opacity")?.value, state.prefs.glass_opacity)
    };
  }

  async function saveAppearance(nextPrefs = readPreferences()) {
    const prefs = {
      theme: ["light", "dark", "system"].includes(nextPrefs.theme) ? nextPrefs.theme : "system",
      opaque: !!nextPrefs.opaque,
      glass_opacity: clampOpacity(nextPrefs.glass_opacity, state.prefs.glass_opacity)
    };
    if (desktop) {
      const data = await bridge().appearance(prefs);
      if (!data.ok) throw new Error(data.error);
    } else {
      try { localStorage.setItem("jennie.appearance", JSON.stringify(prefs)); }
      catch { /* The selection still applies to the current session. */ }
    }
    state.prefs = prefs;
    applyAppearance(prefs);
  }

  function providerMeta(providerId) {
    const list = state.config?.providers || [];
    return list.find(p => p.id === providerId) || list[0] || {
      id: "custom", label: "自定义", short_label: "AI", api_format: "openai",
      base_url: "", default_model: "", requires_api_key: false, key_placeholder: "输入 API Key", models: []
    };
  }

  function savedProfile(providerId) {
    return (state.config?.saved_profiles || []).find(p => p.provider === providerId) || null;
  }

  function modelPopoverMessage(text = "", status = "") {
    const el = $("#model-popover-msg");
    if (!el) return;
    el.textContent = text;
    el.className = "hint" + (status ? " " + status : "");
    el.hidden = !text;
  }

  function renderModelPopover() {
    const cfg = state.config;
    if (!cfg) return;
    const ready = cfg.is_ready ?? cfg.has_api_key;
    $("#model-popover-provider").textContent = cfg.provider_label || cfg.provider_short_label || "AI 模型";
    const badge = $("#model-popover-status");
    badge.textContent = ready ? "已就绪" : "需配置密钥";
    badge.classList.toggle("ready", !!ready);

    const models = cfg.recommended_models || [];
    const list = $("#model-switcher-list");
    list.replaceChildren();
    const seen = new Set();
    const items = [];
    for (const m of models) {
      if (!m?.id || seen.has(m.id)) continue;
      seen.add(m.id);
      items.push(m);
    }
    if (cfg.model && !seen.has(cfg.model)) {
      items.unshift({ id: cfg.model, label: cfg.model });
    }
    for (const item of items) {
      const active = item.id === cfg.model;
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "model-option";
      btn.setAttribute("role", "option");
      btn.setAttribute("aria-selected", String(active));
      btn.dataset.switchModel = item.id;
      const sub = item.label && item.label !== item.id ? `<small>${escapeHtml(item.id)}</small>` : "";
      btn.innerHTML = `<span class="model-option-main"><strong>${escapeHtml(item.label || item.id)}</strong>${sub}</span>${icon("check")}`;
      btn.onclick = () => quickSwitchModel(item.id);
      list.appendChild(btn);
    }
    $("#popover-custom-model").value = "";

    const profiles = (cfg.saved_profiles || []).filter(p => p.provider !== cfg.provider);
    const section = $("#provider-switcher-section");
    const plist = $("#provider-switcher-list");
    plist.replaceChildren();
    section.hidden = !profiles.length;
    for (const prof of profiles) {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "provider-option";
      btn.dataset.switchProvider = prof.provider;
      const detail = prof.is_ready
        ? `${prof.model || "默认模型"}${prof.api_key_masked ? " · " + prof.api_key_masked : " · 本机免密钥"}`
        : "尚未配置密钥";
      btn.innerHTML = `<span class="provider-option-main"><strong>${escapeHtml(prof.label)}</strong><small>${escapeHtml(detail)}</small></span>
        <span class="provider-dot${prof.is_ready ? " ready" : ""}" aria-hidden="true"></span>`;
      btn.onclick = () => quickSwitchProvider(prof);
      plist.appendChild(btn);
    }
  }

  async function quickSwitchModel(modelId) {
    const target = String(modelId || "").trim();
    if (!target || state.busy) return;
    if (target === state.config?.model) {
      closeModelPopover();
      return;
    }
    try {
      const payload = { model: target };
      if (state.fetchedModelsFor === state.config?.provider && state.fetchedModels?.length) {
        payload.models = state.fetchedModels;
      }
      const res = await api("/api/config", payload);
      updateStatus(res.config);
      closeModelPopover();
      const label = (res.config.recommended_models || []).find(m => m.id === res.config.model)?.label || res.config.model;
      toast(`已切换模型：${label}`);
    } catch (err) {
      modelPopoverMessage(err.message, "error");
    }
  }

  async function quickSwitchProvider(prof) {
    if (state.busy) return;
    if (!prof.is_ready) {
      closeModelPopover();
      await openSettings(prof.provider);
      return;
    }
    try {
      const res = await api("/api/config/switch", { provider: prof.provider });
      updateStatus(res.config);
      closeModelPopover();
      const label = (res.config.recommended_models || []).find(m => m.id === res.config.model)?.label || res.config.model;
      toast(`已切换至 ${res.config.provider_short_label} · ${label}`);
    } catch (err) {
      modelPopoverMessage(err.message, "error");
    }
  }

  async function popoverFetchModels() {
    if (!state.config || state.busy) return;
    const btn = $("#btn-popover-fetch-models");
    btn.disabled = true;
    modelPopoverMessage("正在拉取可用模型…");
    try {
      const res = await api("/api/models", { provider: state.config.provider });
      if (!res.models?.length) throw new Error("未获取到可用的对话模型。");
      state.fetchedModels = res.models;
      state.fetchedModelsFor = state.config.provider;
      const saved = await api("/api/config", { models: res.models });
      updateStatus(saved.config);
      renderModelPopover();
      modelPopoverMessage(`已刷新 ${res.models.length} 个可用模型`, "ok");
    } catch (err) {
      modelPopoverMessage(err.message, "error");
    } finally {
      btn.disabled = false;
    }
  }

  function updateStatus(config) {
    state.config = config;
    const ready = config.is_ready ?? config.has_api_key;
    const model = (config.recommended_models || []).find(m => m.id === config.model)?.label || config.model;
    const shortProvider = config.provider_short_label || "AI";
    $("#status-dot").classList.toggle("ready", !!ready);
    const short = innerWidth <= 560 || (innerWidth > 780 && innerWidth <= 920);
    $("#status-text").textContent = short ? (ready ? shortProvider : "配置") : (ready ? model : "配置 AI");
    const keyStatus = config.has_api_key ? "已配置密钥" : (config.requires_api_key ? "尚未配置 API Key" : "免密钥本地/自定义服务");
    $("#btn-status-pill").title = `${config.provider_label || shortProvider} · ${model} · ${keyStatus}，点击切换模型`;
    if (!$("#model-popover")?.hidden) renderModelPopover();
  }

  function renderModels(models, current) {
    const preset = $("#cfg-model-preset");
    const custom = $("#cfg-model-custom");
    const items = Array.isArray(models) ? models : [];
    preset.replaceChildren(...items.map(m => new Option(m.label, m.id)), new Option("自定义模型 ID…", "__custom__"));
    preset.value = items.some(m => m.id === current) ? current : "__custom__";
    custom.value = current || "";
    custom.hidden = preset.value !== "__custom__";
  }

  function updateKeyPlaceholder(meta, sameEndpoint, maskedKey = "") {
    const cfg = state.config;
    const input = $("#cfg-api-key");
    const masked = maskedKey || (sameEndpoint && cfg.has_api_key ? cfg.api_key_masked : "");
    if (sameEndpoint && masked) {
      input.placeholder = `已保存 ${masked}，留空继续使用`;
    } else {
      input.placeholder = meta.key_placeholder || "输入 API Key";
    }
  }

  function settingsPage(name) {
    $$("[data-preference]").forEach(b => b.setAttribute("aria-pressed", String(b.dataset.preference === name)));
    $("#connection-panel").hidden = name !== "connection";
    $("#appearance-panel").hidden = name !== "appearance";
    $("#btn-test-conn").hidden = name !== "connection";
    $(".dialog-scroll", $settings).scrollTop = 0;
  }

  function clearKeyInput() {
    const input = $("#cfg-api-key");
    input.type = "password";
    input.value = "";
    $("#btn-toggle-key").title = "显示新输入的密钥";
    $("#btn-toggle-key").setAttribute("aria-label", $("#btn-toggle-key").title);
  }

  function populateSettings() {
    const cfg = state.config;
    $("#app-version").textContent = "Jennie " + cfg.version;
    const providerSel = $("#cfg-provider");
    const formatSel = $("#cfg-api-format");
    providerSel.replaceChildren(...(cfg.providers || []).map(p => new Option(p.label, p.id)));
    providerSel.value = cfg.provider || "gemini";
    formatSel.replaceChildren(...(cfg.api_formats || []).map(f => new Option(f.label, f.id)));
    formatSel.value = cfg.api_format || "gemini";

    const meta = providerMeta(providerSel.value);
    clearKeyInput();
    updateKeyPlaceholder(meta, true);
    $("#btn-remove-key").hidden = !cfg.has_api_key;
    $("#btn-import").hidden = !desktop;
    $("#cfg-key-hint").textContent = cfg.key_storage === "local_private"
      ? "密钥保存在本机当前用户私密文件（0600 权限），切换模型或升级版本无需解锁系统钥匙串。"
      : cfg.key_storage === "system"
        ? (mac ? "密钥保存在 macOS 钥匙串。" : "密钥保存在 Windows 凭据管理器。")
        : "浏览器版将密钥保存在本机 data/config.json。";
    $("#cfg-base-url").value = cfg.base_url || meta.base_url || "";
    $("#cfg-base-url").placeholder = meta.base_url || "https://api.example.com/v1";
    $("#cfg-proxy-url").value = cfg.proxy_url || "";
    $("#cfg-timeout").value = cfg.timeout_sec || 90;
    $("#cfg-advanced").open = cfg.provider === "custom";
    $("#test-conn-result").hidden = true;
    $("#cfg-theme").value = state.prefs.theme;
    $("#cfg-opaque").checked = state.prefs.opaque;
    syncOpacityControls(state.prefs.glass_opacity, state.prefs.opaque || reduceTransparency.matches || highContrast.matches || forcedColors.matches, state.prefs.theme);
    renderModels(meta.models || cfg.recommended_models || [], cfg.model);
  }

  function handleProviderChange() {
    const meta = providerMeta($("#cfg-provider").value);
    const saved = savedProfile(meta.id);
    const isSameAsSaved = meta.id === state.config?.provider;
    clearKeyInput();
    $("#cfg-api-format").value = saved ? saved.api_format : (isSameAsSaved ? state.config.api_format : meta.api_format);
    const nextUrl = saved ? (saved.base_url || meta.base_url) : (isSameAsSaved ? (state.config.base_url || meta.base_url) : meta.base_url);
    $("#cfg-base-url").value = nextUrl || "";
    $("#cfg-base-url").placeholder = meta.base_url || "https://api.example.com/v1";
    const nextModel = saved ? (saved.model || meta.default_model) : (isSameAsSaved ? state.config.model : meta.default_model);
    const models = saved?.models?.length ? saved.models : (meta.models || []);
    renderModels(models, nextModel);
    const savedUrl = (saved?.base_url || (isSameAsSaved ? state.config?.base_url : "") || "").replace(/\/+$/, "");
    const hasSavedKey = !!(saved ? saved.has_api_key : (isSameAsSaved && state.config?.has_api_key));
    const masked = saved ? saved.api_key_masked : state.config?.api_key_masked;
    updateKeyPlaceholder(meta, hasSavedKey && (nextUrl || "").replace(/\/+$/, "") === savedUrl, masked);
    if (saved) {
      $("#cfg-proxy-url").value = saved.proxy_url || "";
      $("#cfg-timeout").value = saved.timeout_sec || 90;
    }
    $("#btn-remove-key").hidden = !hasSavedKey;
    if (meta.id === "custom") $("#cfg-advanced").open = true;
    $settings.dataset.edited = "true";
    $settings._fetchedModels = null;
    $("#test-conn-result").hidden = true;
  }

  async function openSettings(preselectProvider = "") {
    if (state.busy || $("dialog[open]")) return;
    try {
      if (!state.config) updateStatus((await api("/api/config")).config);
      populateSettings();
      if (preselectProvider && preselectProvider !== state.config.provider) {
        $("#cfg-provider").value = preselectProvider;
        handleProviderChange();
      }
      settingsPage("connection");
      showDialog($settings);
      if (!state.config.is_ready && state.config.requires_api_key) $("#cfg-api-key").focus();
    } catch (err) { errorMessage(err.message); }
  }

  function connectionPayload(requireModel = true) {
    const provider = $("#cfg-provider").value;
    const api_format = $("#cfg-api-format").value;
    const custom = $("#cfg-model-preset").value === "__custom__";
    const model = custom ? $("#cfg-model-custom").value.trim() : $("#cfg-model-preset").value;
    if (requireModel && !model) throw new Error("请填写模型 ID。");
    const base_url = $("#cfg-base-url").value.trim();
    if (provider === "custom" && !base_url) {
      $("#cfg-advanced").open = true;
      throw new Error("自定义服务商请先在高级设置中填写 API 地址。");
    }
    const timeout = Number($("#cfg-timeout").value);
    if (!Number.isInteger(timeout) || timeout < 15 || timeout > 300) throw new Error("超时应为 15 到 300 之间的整数。");
    return {
      provider, api_format,
      api_key: $("#cfg-api-key").value.trim(),
      model: model || providerMeta(provider).default_model || "custom-model",
      base_url, proxy_url: $("#cfg-proxy-url").value.trim(), timeout_sec: timeout
    };
  }

  function settingsMessage(text, status = "") {
    const el = $("#test-conn-result");
    el.className = status;
    el.textContent = text;
    el.hidden = false;
    el.scrollIntoView({block: "nearest"});
  }

  async function settingsAction(action) {
    if ($settings.hasAttribute("aria-busy")) return;
    const buttons = $$("#btn-save-settings,#btn-test-conn,#btn-fetch-models,#btn-import,#btn-remove-key");
    const turn = ++settingsAction.serial;
    $settings.setAttribute("aria-busy", "true");
    buttons.forEach(b => { b.disabled = true; });
    try {
      if (action === "save") {
        if (!$("#connection-panel").hidden || $settings.dataset.edited === "true") {
          const payload = connectionPayload(true);
          if ($settings._fetchedModels?.length) payload.models = $settings._fetchedModels;
          const cfg = await api("/api/config", payload);
          updateStatus(cfg.config);
        }
        await saveAppearance();
        $settings.close();
        toast("设置已保存");
      } else if (action === "remove") {
        if (!await confirmAction("移除 API Key？", "将移除保存在本机的密钥。历史记录和项目文件会保留。", "移除")) return;
        const res = await api("/api/config", { clear_api_key: true });
        updateStatus(res.config);
        populateSettings();
        settingsMessage(res.config.has_api_key ? "本机密钥已移除，目前仍可使用环境变量中的密钥。" : "已移除密钥。", "ok");
      } else if (action === "import") {
        const res = await bridge().import_legacy();
        if (res.cancelled) return;
        if (!res.ok) throw new Error(res.error);
        updateStatus(res.config);
        populateSettings();
        settingsMessage("已将配置导入桌面版。原文件已保留。", "ok");
      } else if (action === "test") {
        settingsMessage("正在测试连接…");
        const res = await api("/api/test-connection", connectionPayload(true));
        if (turn === settingsAction.serial) settingsMessage(res.message, "ok");
      } else {
        settingsMessage("正在获取可用模型…");
        const payload = connectionPayload(false);
        const res = await api("/api/models", payload);
        if (turn !== settingsAction.serial) return;
        if (!res.models?.length) throw new Error("没有找到支持文本生成的模型。");
        const current = payload.model;
        renderModels(res.models, res.models.some(m => m.id === current) ? current : res.models[0].id);
        $settings._fetchedModels = res.models;
        $settings.dataset.edited = "true";
        settingsMessage(`已获取 ${res.models.length} 个模型。请确认所选模型后保存。`, "ok");
      }
    } catch (err) {
      if (turn !== settingsAction.serial) return;
      settingsPage("connection");
      settingsMessage(err.message, "error");
    } finally {
      if (turn === settingsAction.serial) {
        $settings.removeAttribute("aria-busy");
        buttons.forEach(b => { b.disabled = false; });
      }
    }
  }
  settingsAction.serial = 0;

  /* -------- Brief and navigation -------- */
  function task() {
    return {raw_task: $task.value.trim(), task_type: $type.value, codex_target: $target.value, project_context: state.context};
  }

  const sameBrief = () => state.snapshot === JSON.stringify(task());
  function updateSteps() {
    const unchanged = sameBrief();
    $$(".step-item").forEach(b => {
      const n = Number(b.dataset.step);
      const done = n < state.step && (n !== 2 || state.analysis !== null);
      const active = n === state.step;
      if (active) b.setAttribute("aria-current", "step");
      else b.removeAttribute("aria-current");
      b.classList.toggle("complete", done);
      const available = n === 2 ? state.analysis : state.result && state.resultAnswers === JSON.stringify(state.answers);
      b.disabled = !active && n !== 1 && (!unchanged || !available);
      $(".number", b).innerHTML = done ? icon("check") : String(n);
    });
  }

  function goToStep(number) {
    state.step = number;
    $$(".stage").forEach((el, i) => { el.hidden = i + 1 !== number; });
    $("#global-banner").hidden = true;
    $("#workspace").scrollTop = 0;
    updateSteps();
    if (number !== 1) $("h1", $("#stage-" + number)).focus({preventScroll: true});
    if (number === 3) $$(".panel-scroll").forEach(p => { p.scrollTop = 0; });
  }

  function updateBrief() {
    const daily = $type.value === "daily_chat";
    const count = Array.from($task.value).length;
    $("#char-count").textContent = `${count.toLocaleString("zh-CN")} 字`;
    $("#btn-clear").hidden = !count;
    $("#type-label").textContent = $type.selectedOptions[0].text;
    $("#target-label").textContent = $target.selectedOptions[0].text;
    $("#brief-title").textContent = daily ? "你想和 ChatGPT 聊什么？" : "你想让 Codex 做什么？";
    $("#brief-subtitle").textContent = daily
      ? "说出初步问题或想法，Jennie 会帮你补全背景和偏好，编织成高质量提问提示词。"
      : "用中文描述任务，Jennie 会帮你梳理细节，编织英文提示词。";
    $task.placeholder = daily
      ? "描述你想问的问题、遇到的困惑，或想让 ChatGPT 帮你思考的事情…"
      : "描述想实现的功能、遇到的问题，或粘贴一段需求…";
    $("#context-title").textContent = daily ? "补充背景信息" : "项目上下文";
    $("#context-label").textContent = state.context
      ? `${daily ? "背景信息" : "项目上下文"} · ${Array.from(state.context).length} 字`
      : (daily ? "添加背景信息" : "添加项目上下文");
    $("#btn-context").classList.toggle("active", !!state.context);
    $("#btn-context [data-icon]").innerHTML = icon(state.context ? "check-circle" : "plus-circle");
    updateSteps();
  }

  function fillBrief(value = {}) {
    $task.value = value.raw_task || "";
    $type.value = value.task_type || "feature";
    $target.value = value.codex_target || ($type.value === "daily_chat" ? "chatgpt_general" : "codex_cli");
    if (!$type.value) $type.value = "feature";
    if (!$target.value) $target.value = $type.value === "daily_chat" ? "chatgpt_general" : "codex_cli";
    state.context = value.project_context || "";
    renderExamples(0, $type.value === "daily_chat");
    updateBrief();
  }

  function allowReplace() {
    if (!state.dirty && ((!$task.value.trim() && !state.context) || (state.result && sameBrief()))) return true;
    return confirmAction("替换当前任务？", "尚未保存的输入、回答和修改将丢失。已保存的记录不受影响。", "替换");
  }

  async function newTask(example) {
    if (!await allowReplace()) return;
    Object.assign(state, {analysis: null, answers: [], result: null, historyId: null, dirty: false, snapshot: "", promptSaved: ""});
    $("#input-refine").value = "";
    $("#followup-ready-banner").hidden = true;
    fillBrief(example && {raw_task: example.task, task_type: example.type, codex_target: example.target, project_context: example.context});
    goToStep(1);
    $task.focus();
  }

  async function generateWith(action, payload) {
    return api("/api/tasks/" + action, {...task(), ...payload});
  }

  function readyToSend() {
    if (!$task.value.trim()) {
      $task.focus();
      errorMessage("请先输入任务描述，或选择下方的示例。");
      return false;
    }
    if (!(state.config?.is_ready ?? state.config?.has_api_key)) {
      openSettings();
      if ($settings.open) settingsMessage("请先配置 AI 模型与密钥，再继续生成。");
      return false;
    }
    return true;
  }

  async function handleAnalyze() {
    if (state.busy || !readyToSend()) return;
    if (sameBrief() && state.analysis) { goToStep(2); return; }
    if (state.dirty && !await allowReplace()) return;
    showLoading("正在分析需求…", "Jennie 正在整理目标和需要确认的细节");
    try {
      const res = await generateWith("analyze", {});
      state.snapshot = JSON.stringify(task());
      state.analysis = res.analysis;
      state.result = null;
      state.dirty = false;
      state.historyId = null;
      state.answers = state.analysis.questions.map(() => ({selected: [], custom: ""}));
      $("#input-refine").value = "";
      $("#followup-ready-banner").hidden = true;
      renderQuestions();
      goToStep(2);
    } catch (err) { errorMessage(err.message); }
    finally { hideLoading(); }
  }

  /* -------- Questions: use positional keys, including when model IDs repeat. -------- */
  function qaPairs() {
    return (state.analysis?.questions || []).map((q, i) => ({
      id: q.id, category: q.category, question: q.question,
      selected: state.answers[i].selected, custom: state.answers[i].custom.trim()
    }));
  }

  function answersChanged() {
    state.dirty = true;
    $("#followup-ready-banner").hidden = true;
    updateProgress();
    updateSteps();
  }

  function updateProgress() {
    let count = 0;
    $$(".question").forEach((el, i) => {
      const slot = state.answers[i];
      const answered = !!(slot.selected.length || slot.custom.trim());
      count += Number(answered);
      el.classList.toggle("answered", answered);
      $(".q-index", el).innerHTML = answered ? icon("check") : String(i + 1);
      $$(".q-option", el).forEach((option, j) => {
        option.setAttribute("aria-pressed", String(slot.selected.includes(state.analysis.questions[i].options[j].label)));
      });
    });
    $("#qa-progress").textContent = state.answers.length ? `已回答 ${count} / ${state.answers.length}${count !== state.answers.length ? " · 未答项采用默认方案" : ""}` : "";
  }

  function renderList(selector, items = []) {
    const el = $(selector);
    el.replaceChildren(...items.map(text => {
      const li = document.createElement("li");
      li.textContent = text;
      return li;
    }));
    el.hidden = !items.length;
  }

  function renderQuestions() {
    const {understanding, supervisor_note, ambiguities, questions} = state.analysis;
    $("#supervisor-note").textContent = supervisor_note || (questions.length ? "选择合适的方案，或填写自己的想法。" : "当前需求已清晰，可以直接生成。");
    $("#analysis-understanding").textContent = understanding || task().raw_task;
    renderList("#analysis-ambiguities", ambiguities);
    $("#btn-apply-recommended").hidden = !questions.some(q => q.options.some(o => o.recommended));
    const box = $("#questions-container");
    box.replaceChildren();
    questions.forEach((q, index) => {
      const card = document.createElement("article");
      card.className = "question surface";
      const type = {multi: "可多选", single: "单选", text: "自由填写"}[q.type];
      card.innerHTML = `<div class="q-meta row"><span class="q-index"></span>${escapeHtml(q.category)}<span>${type}</span></div>
        <h3 id="question-${index}">${escapeHtml(q.question)}</h3>
        ${q.why ? `<p>${escapeHtml(q.why)}</p>` : ""}
        ${q.options.length ? `<div class="q-options" role="group" aria-labelledby="question-${index}">${q.options.map(o =>
          `<button class="q-option ${q.type}" aria-pressed="false"><span class="mark">${icon("check")}</span>
           <span>${escapeHtml(o.label)}</span>${o.recommended ? '<span class="recommended">推荐</span>' : ""}</button>`
        ).join("")}</div>` : ""}
        <input class="q-custom-input" maxlength="10000" aria-label="第 ${index + 1} 题自定义回答">`;
      const answer = state.answers[index];
      $$(".q-option", card).forEach((b, i) => b.addEventListener("click", () => {
        const label = q.options[i].label;
        if (answer.selected.includes(label)) answer.selected = answer.selected.filter(v => v !== label);
        else if (q.type === "multi") answer.selected.push(label);
        else answer.selected = [label];
        answersChanged();
      }));
      const input = $(".q-custom-input", card);
      input.placeholder = q.placeholder || "补充你的要求…";
      input.value = answer.custom;
      input.addEventListener("input", () => { answer.custom = input.value; answersChanged(); });
      box.appendChild(card);
    });
    updateProgress();
  }

  function applyRecommended() {
    let n = 0;
    state.analysis.questions.forEach((q, i) => {
      const slot = state.answers[i];
      if (slot.selected.length || slot.custom.trim()) return;
      const options = q.options.filter(o => o.recommended).map(o => o.label);
      if (options.length) {
        slot.selected = q.type === "multi" ? options : [options[0]];
        n++;
      }
    });
    if (n) answersChanged();
    toast(n ? `已填入 ${n} 题的推荐选项，保留了你的回答` : "没有待填写的推荐选项");
  }

  async function handleFollowup() {
    if (state.busy || !readyToSend()) return;
    showLoading("正在检查需求…", "Jennie 正在确认是否还需补充信息");
    try {
      const {followup} = await generateWith("followup", {qa_pairs: qaPairs()});
      const banner = $("#followup-ready-banner");
      if (followup.ready_to_dispatch || !followup.questions.length) {
        banner.textContent = followup.supervisor_note || "信息已足够，可以生成提示词。";
        banner.hidden = false;
        requestAnimationFrame(() => banner.scrollIntoView({block:"center"}));
      } else {
        const first = state.answers.length;
        state.analysis.questions.push(...followup.questions);
        state.answers.push(...followup.questions.map(() => ({selected: [], custom: ""})));
        answersChanged();
        banner.hidden = true;
        renderQuestions();
        requestAnimationFrame(() => $$(".question")[first].scrollIntoView({block:"start"}));
        toast(`已补充 ${followup.questions.length} 个问题`);
      }
    } catch (err) { errorMessage(err.message); }
    finally { hideLoading(); }
  }

  function details() {
    return {
      qa_pairs: qaPairs(), questions: state.analysis?.questions || [],
      understanding: state.analysis?.understanding || "", ambiguities: state.analysis?.ambiguities || []
    };
  }

  function showResult(res) {
    state.snapshot = JSON.stringify(task());
    state.historyId = res.history_id;
    state.result = res.result;
    state.resultAnswers = JSON.stringify(state.answers);
    state.promptSaved = res.result.codex_prompt_markdown;
    state.dirty = !state.historyId;
    $("#input-refine").value = "";
    renderResult();
    goToStep(3);
    if (res.warning) errorMessage(res.warning);
  }

  async function handleGenerate(skip = false) {
    if (state.busy || !readyToSend()) return;
    if (state.result && (!state.historyId || state.result.codex_prompt_markdown !== state.promptSaved)
        && !await confirmAction("重新生成提示词？", "当前未保存的英文编辑会被替换。", "重新生成")) return;
    showLoading("正在编织提示词…", $type.value === "daily_chat" ? "Jennie 正在整理背景、提问结构与偏好要求" : "Jennie 正在整理英文指令、中文摘要和验收方式");
    try {
      const res = await generateWith("generate", skip ? {} : details());
      if (skip) { state.analysis = null; state.answers = []; }
      showResult(res);
    } catch (err) { errorMessage(err.message); }
    finally { hideLoading(); }
  }

  async function handleRefine() {
    const input = $("#input-refine");
    const instruction = input.value.trim();
    if (!instruction) { input.focus(); return; }
    $refine.close();
    if (state.busy || !readyToSend()) return;
    showLoading("正在微调提示词…", "同步更新英文指令和中文摘要");
    try {
      const res = await generateWith("refine", {
        ...details(), current_result: state.result, history_id: state.historyId, instruction
      });
      showResult(res);
      if (!res.warning) toast("已更新提示词和中文摘要");
    } catch (err) { errorMessage(err.message); }
    finally { hideLoading(); }
  }


  /* -------- Result editor, export and history -------- */
  function payloadForExport() {
    const result = state.result;
    return {
      generator: "Jennie", exported_at: new Date().toISOString(),
      title_cn: result.title_cn, title_en: result.title_en, readiness_score: result.readiness_score,
      task_type: $type.value, codex_target: $target.value, cn_summary: result.cn_summary,
      structured_spec: result.structured_spec, codex_prompt_markdown: result.codex_prompt_markdown
    };
  }

  function view(name) {
    $$("[data-view]").forEach(btn => {
      const active = btn.dataset.view === name;
      btn.setAttribute("aria-pressed", String(active));
      $("#prompt-view-" + btn.dataset.view).hidden = !active;
    });
    if (name === "preview") $("#prompt-view-preview").innerHTML = renderMarkdown(state.result.codex_prompt_markdown);
    if (name === "json") $("#prompt-view-json").textContent = JSON.stringify(payloadForExport(), null, 2);
    if (name === "raw") $raw.focus();
  }

  function updateEdit() {
    const dirty = state.result.codex_prompt_markdown !== state.promptSaved;
    $("#btn-save-edit").hidden = !dirty || !state.historyId;
    $("#edit-state").textContent = !state.historyId ? "未保存" : dirty ? "有未保存的编辑" : "已保存到本机";
    $("#btn-copy-prompt").disabled = $("#btn-export-md").disabled = !state.result.codex_prompt_markdown.trim();
    $("#btn-save-edit").disabled = $("#btn-copy-prompt").disabled;
  }

  function renderResult() {
    const r = state.result;
    $("#result-title-cn").textContent = r.title_cn || "提示词";
    $("#result-title-en").textContent = r.title_en || "";
    $("#result-score").textContent = r.readiness_score;
    $("#result-verdict").textContent = r.supervisor_verdict_cn || "";
    $("#summary-goal").textContent = r.cn_summary.goal || "";
    const sections = {decisions: "key_decisions", deliverables: "deliverables", guardrails: "guardrails", verification: "verification_plan"};
    for (const [field, key] of Object.entries(sections)) {
      const selector = "#summary-" + field;
      renderList(selector, r.cn_summary[key]);
      $(selector).parentElement.hidden = $(selector).hidden;
    }
    $("#refine-changelog-wrap").hidden = !r.change_log_cn?.length;
    renderList("#refine-changelog", r.change_log_cn);
    $("#btn-back-stage2").innerHTML = icon("left") + (state.analysis ? "返回问答" : "修改需求");
    $("#prompt-view-preview").lang = $type.value === "daily_chat" ? "zh-CN" : "en";
    $raw.value = r.codex_prompt_markdown;
    updateEdit();
    view("preview");
  }

  async function saveEdit() {
    if ($("#btn-save-edit").hidden || $("#btn-save-edit").disabled) return;
    const text = state.result.codex_prompt_markdown;
    const id = state.historyId;
    try {
      await api("/api/history/" + encodeURIComponent(id), {codex_prompt_markdown: text});
      if (state.historyId !== id) return;
      state.promptSaved = text;
      state.dirty = state.result.codex_prompt_markdown !== text;
      updateEdit();
      toast("已保存英文提示词，摘要和结构化字段保持原样");
    } catch (err) { errorMessage(err.message); }
  }

  async function copyPrompt() {
    const text = state.result.codex_prompt_markdown;
    if (!text.trim()) return;
    try {
      const copied = root.dataset.platform === "win32" && await bridge().copy_text(text);
      if (!copied) await navigator.clipboard.writeText(text);
    } catch {
      const ta = document.createElement("textarea");
      ta.className = "sr-only";
      ta.value = text;
      document.body.appendChild(ta);
      ta.select();
      let copied = false;
      try { copied = document.execCommand("copy"); } catch { /* Fall back to manual selection. */ }
      ta.remove();
      if (!copied) {
        view("raw");
        $raw.select();
        errorMessage(`无法访问剪贴板，已选中全文，请按 ${shortcut("C")} 复制。`);
        return;
      }
      $("#btn-copy-prompt").focus();
    }
    toast($type.value === "daily_chat" ? "已复制提示词" : "已复制英文提示词");
  }

  function safeFilename(title) {
    const base = (title || "prompt").toLowerCase().replace(/[^a-z0-9\u4e00-\u9fff_-]+/g, "-")
      .replace(/^-+|-+$/g, "").slice(0, 56);
    if (!base || /^(con|prn|aux|nul|com\d|lpt\d)$/i.test(base)) return "jennie-task";
    return base;
  }

  async function exportResult(ext) {
    const r = state.result;
    const filename = safeFilename(r.title_en || r.title_cn) + "." + ext;
    const content = (ext === "md" ? r.codex_prompt_markdown : JSON.stringify(payloadForExport(), null, 2)) + "\n";
    try {
      if (desktop) {
        const res = await bridge().export_file(filename, content);
        if (res.cancelled) return;
        if (!res.ok) throw new Error(res.error);
        toast("已导出 " + res.name);
      } else {
        const type = ext === "md" ? "text/markdown;charset=utf-8" : "application/json;charset=utf-8";
        const url = URL.createObjectURL(new Blob([content], {type}));
        const a = document.createElement("a");
        a.href = url;
        a.download = filename;
        document.body.appendChild(a);
        a.click();
        a.remove();
        setTimeout(() => URL.revokeObjectURL(url), 2000);
        toast("已请求下载 " + filename);
      }
    } catch (err) { errorMessage(err.message); }
  }

  let historyItems = [];
  function displayHistory() {
    const filter = $("#history-search").value.trim().toLowerCase();
    const matches = historyItems.filter(rec =>
      [rec.title_cn, rec.title_en, rec.raw_task_preview].join(" ").toLowerCase().includes(filter)
    );
    const list = $("#history-list");
    list.replaceChildren();
    $("#history-count").textContent = `共 ${historyItems.length} 条 · 本机保留最近 50 条`;
    if (!matches.length) {
      list.innerHTML = `<div class="empty">${icon(filter ? "search" : "history")}<strong>${filter ? "没有匹配的记录" : "还没有历史记录"}</strong>
        <p>${filter ? "试试其他关键词。" : "生成的提示词会自动保存在这里。"}</p></div>`;
      return;
    }
    for (const item of matches) {
      const when = (item.updated_at || item.created_at || "").replace("T"," ").slice(0,16);
      const el = document.createElement("div");
      el.className = "history-item";
      el.innerHTML = `<button class="restore"><span>${escapeHtml(item.title_cn)}</span>
        <small>${escapeHtml(when)} · ${escapeHtml(item.raw_task_preview || item.title_en)}</small></button>
        <button class="icon-button" title="删除记录" aria-label="删除 ${escapeHtml(item.title_cn)}">${icon("trash")}</button>`;
      $(".restore", el).onclick = () => restoreRecord(item.id);
      $(".icon-button", el).onclick = async () => {
        if (!await confirmAction("删除这条记录？", "删除后无法恢复「" + item.title_cn + "」。", "删除")) return;
        try {
          await api("/api/history/" + encodeURIComponent(item.id), undefined, "DELETE");
          if (state.historyId === item.id) { state.historyId = null; state.dirty = true; updateEdit(); }
          historyItems = historyItems.filter(i => i.id !== item.id);
          displayHistory();
        } catch (err) { list.textContent = err.message; }
      };
      list.appendChild(el);
    }
  }

  async function openHistory() {
    if (state.busy || $("dialog[open]")) return;
    $("#history-search").value = "";
    $("#history-list").textContent = "正在读取历史记录…";
    showDialog($history);
    try {
      historyItems = (await api("/api/history")).items;
      displayHistory();
    } catch (err) { $("#history-list").textContent = err.message; }
  }

  async function restoreRecord(id) {
    if (!await allowReplace()) return;
    try {
      const rec = (await api("/api/history/" + encodeURIComponent(id))).item;
      fillBrief(rec);
      const pairs = rec.qa_pairs || [];
      const full = rec.questions?.length && rec.questions.length === pairs.length;
      state.analysis = pairs.length || rec.understanding ? {
        understanding: rec.understanding, supervisor_note: "已恢复当时的回答，可以进一步调整。",
        ambiguities: rec.ambiguities || [],
        questions: full ? rec.questions : pairs.map((q, i) => ({
          id: q.id || `q${i + 1}`, category: q.category || "历史问答", question: q.question,
          why: "", type: "text", options: [], placeholder: "补充你的要求…"
        }))
      } : null;
      state.answers = pairs.map(q => full
        ? {selected: q.selected || [], custom: q.custom || ""}
        : {selected: [], custom: [...(q.selected || []), q.custom].filter(Boolean).join("；")});
      $("#followup-ready-banner").hidden = true;
      if (state.analysis) renderQuestions();
      $history.close();
      showResult({history_id: rec.id, result: rec.result});
    } catch (err) {
      if ($history.open) $("#history-list").textContent = err.message;
      else errorMessage(err.message);
    }
  }


  function keydown(e) {
    if (e.isComposing || e.repeat || state.busy || !(e.metaKey || e.ctrlKey)) return;
    const key = e.key.toLowerCase();
    const dialog = $("dialog[open]");
    if (dialog) {
      if (key !== "enter") return;
      if (dialog === $context) $("#btn-save-context").click();
      else if (dialog === $refine) handleRefine();
      else if (dialog === $settings) $("#btn-save-settings").click();
      else return;
    } else if (key === "enter") {
      if (state.step === 1) handleAnalyze();
      else if (state.step === 2) handleGenerate();
      else showDialog($refine);
    } else if (key === "n") newTask();
    else if (key === "s" && state.step === 3) saveEdit();
    else if (key === "h" && e.shiftKey) openHistory();
    else if (key === ",") openSettings();
    else return;
    e.preventDefault();
  }

  function bindEvents() {
    window.addEventListener("keydown", keydown);
    window.addEventListener("resize", () => { if (state.config) updateStatus(state.config); });
    document.addEventListener("pointermove", e => {
      const glass = e.target.closest(".example,.primary");
      if (!glass || root.hasAttribute("data-opaque")) return;
      const bounds = glass.getBoundingClientRect();
      glass.style.setProperty("--pointer-x", (e.clientX - bounds.left) + "px");
      glass.style.setProperty("--pointer-y", (e.clientY - bounds.top) + "px");
    }, {passive: true});
    ["drop", "dragover"].forEach(type => window.addEventListener(type, event => event.preventDefault()));
    for (const el of $$("[data-icon]")) el.innerHTML = icon(el.dataset.icon);
    for (const el of $$("[data-shortcut]")) el.title += "  " + shortcut(el.dataset.shortcut);
    for (const el of $$("[data-key]")) el.textContent = shortcut(el.dataset.key);
    for (const el of $$("[data-close]")) el.onclick = () => el.closest("dialog").close();
    for (const el of $$("dialog")) el.addEventListener("close", syncChrome);
    $("#loading-overlay").oncancel = e => e.preventDefault();
    $("#btn-new-task").onclick = () => newTask();
    $("#btn-history").onclick = openHistory;
    $("#btn-settings").onclick = () => openSettings();
    $("#btn-status-pill").onclick = async e => {
      e.stopPropagation();
      if (state.busy || $("dialog[open]")) return;
      closeGlassPopover();
      const popover = $("#model-popover");
      const open = popover.hidden;
      if (open) {
        try {
          if (!state.config) updateStatus((await api("/api/config")).config);
          modelPopoverMessage();
          renderModelPopover();
        } catch (err) {
          errorMessage(err.message);
          return;
        }
      }
      popover.hidden = !open;
      e.currentTarget.setAttribute("aria-expanded", String(open));
    };
    $("#btn-popover-fetch-models").onclick = popoverFetchModels;
    $("#popover-custom-model-form").onsubmit = e => {
      e.preventDefault();
      quickSwitchModel($("#popover-custom-model").value);
    };
    $("#btn-manage-models").onclick = () => {
      closeModelPopover();
      openSettings();
    };
    $("#banner-close-btn").onclick = () => { $("#global-banner").hidden = true; };
    for (const b of $$(".step-item")) b.onclick = () => goToStep(Number(b.dataset.step));
    let exampleSet = 0;
    $type.onchange = () => {
      if ($type.value === "daily_chat" && $target.value !== "chatgpt_general") {
        $target.value = "chatgpt_general";
      } else if ($type.value !== "daily_chat" && $target.value === "chatgpt_general") {
        $target.value = "codex_cli";
      }
      renderExamples(exampleSet, $type.value === "daily_chat");
      updateBrief();
      $("#global-banner").hidden = true;
    };
    $task.oninput = $target.onchange = () => {
      updateBrief();
      $("#global-banner").hidden = true;
    };
    $("#btn-clear").onclick = () => {
      $task.value = "";
      updateBrief();
      $task.focus();
    };
    $("#btn-context").onclick = () => {
      $("#input-project-context").value = state.context;
      $("#btn-remove-context").hidden = !state.context;
      showDialog($context);
    };
    $("#btn-save-context").onclick = () => {
      state.context = $("#input-project-context").value.trim();
      updateBrief();
      $context.close();
    };
    $("#btn-remove-context").onclick = () => {
      state.context = "";
      updateBrief();
      $context.close();
    };
    $("#btn-shuffle").onclick = () => { exampleSet = (exampleSet + 3) % EXAMPLES.length; renderExamples(exampleSet, false); };
    $("#example-list").onclick = e => {
      const button = e.target.closest("[data-example]");
      if (button) newTask(activeExamplePool[Number(button.dataset.example)]);
    };
    $("#btn-analyze").onclick = handleAnalyze;
    $("#btn-skip-qa").onclick = () => handleGenerate(true);
    $("#btn-apply-recommended").onclick = applyRecommended;
    $("#btn-followup").onclick = handleFollowup;
    $("#btn-generate").onclick = () => handleGenerate();
    $("#btn-back-stage1").onclick = () => goToStep(1);
    $("#btn-back-stage2").onclick = () => goToStep(state.analysis ? 2 : 1);
    for (const b of $$("[data-view]")) b.onclick = () => view(b.dataset.view);
    $raw.oninput = () => {
      state.result.codex_prompt_markdown = $raw.value;
      state.dirty = !state.historyId || $raw.value !== state.promptSaved;
      updateEdit();
    };
    $("#btn-save-edit").onclick = saveEdit;
    $("#btn-refine").onclick = handleRefine;
    $("#btn-open-refine").onclick = () => showDialog($refine);
    $("#btn-copy-prompt").onclick = copyPrompt;
    $("#btn-export-md").onclick = () => exportResult("md");
    $("#btn-export-json").onclick = () => exportResult("json");
    $("#history-search").oninput = displayHistory;
    $("#cfg-provider").onchange = handleProviderChange;
    $("#cfg-base-url").oninput = () => {
      const meta = providerMeta($("#cfg-provider").value);
      updateKeyPlaceholder(meta, meta.id === state.config?.provider && $("#cfg-base-url").value.trim().replace(/\/+$/, "") === (state.config?.base_url || "").replace(/\/+$/, ""));
    };
    $("#cfg-model-preset").onchange = e => {
      const custom = $("#cfg-model-custom");
      custom.hidden = e.target.value !== "__custom__";
      if (custom.hidden) custom.value = e.target.value;
      else { custom.focus(); custom.select(); }
    };
    $("#btn-toggle-key").onclick = e => {
      const input = $("#cfg-api-key");
      input.type = input.type === "password" ? "text" : "password";
      e.currentTarget.title = input.type === "password" ? "显示新输入的密钥" : "隐藏密钥";
      e.currentTarget.setAttribute("aria-label", e.currentTarget.title);
    };
    $("#connection-panel").oninput = () => {
      $settings.dataset.edited = "true";
      $("#test-conn-result").hidden = true;
    };
    for (const b of $$("[data-preference]")) b.onclick = () => settingsPage(b.dataset.preference);
    $("#btn-import").onclick = () => settingsAction("import");
    $("#btn-remove-key").onclick = () => settingsAction("remove");
    $("#btn-fetch-models").onclick = () => settingsAction("models");
    $("#btn-test-conn").onclick = () => settingsAction("test");
    $("#btn-save-settings").onclick = () => settingsAction("save");
    $("#cfg-theme").onchange = $("#cfg-opaque").onchange = () => applyAppearance(readPreferences());
    $("#cfg-glass-opacity").oninput = () => applyAppearance(readPreferences());
    for (const btn of $$("[data-settings-opacity]")) {
      btn.onclick = () => {
        $("#cfg-opaque").checked = false;
        $("#cfg-glass-opacity").value = btn.dataset.settingsOpacity;
        applyAppearance(readPreferences());
      };
    }
    $("#btn-glass-control").onclick = e => {
      e.stopPropagation();
      closeModelPopover();
      const popover = $("#glass-popover");
      const open = popover.hidden;
      popover.hidden = !open;
      e.currentTarget.setAttribute("aria-expanded", String(open));
      if (open) {
        syncOpacityControls(state.prefs.glass_opacity, root.hasAttribute("data-opaque"), state.prefs.theme);
        $("#popover-glass-opacity").focus();
      }
    };
    $("#popover-glass-opacity").oninput = e => {
      const next = { ...state.prefs, opaque: false, glass_opacity: clampOpacity(e.target.value) };
      applyAppearance(next);
    };
    $("#popover-glass-opacity").onchange = e => {
      saveAppearance({ ...state.prefs, opaque: false, glass_opacity: clampOpacity(e.target.value) }).catch(err => errorMessage(err.message));
    };
    for (const btn of $$("[data-opacity-preset]")) {
      btn.onclick = () => {
        saveAppearance({ ...state.prefs, opaque: false, glass_opacity: clampOpacity(btn.dataset.opacityPreset) }).catch(err => errorMessage(err.message));
      };
    }
    for (const btn of $$("[data-theme-quick]")) {
      btn.onclick = () => {
        saveAppearance({ ...state.prefs, theme: btn.dataset.themeQuick }).catch(err => errorMessage(err.message));
      };
    }
    document.addEventListener("pointerdown", e => {
      const glassPop = $("#glass-popover");
      if (glassPop && !glassPop.hidden && !glassPop.contains(e.target) && !$("#btn-glass-control").contains(e.target)) {
        closeGlassPopover();
      }
      const modelPop = $("#model-popover");
      if (modelPop && !modelPop.hidden && !modelPop.contains(e.target) && !$("#btn-status-pill").contains(e.target)) {
        closeModelPopover();
      }
    });
    window.addEventListener("keydown", e => {
      if (e.key === "Escape") closePopovers();
    });
    $settings.addEventListener("close", () => {
      settingsAction.serial++;
      $settings.removeAttribute("aria-busy");
      $settings.dataset.edited = "false";
      $("#cfg-api-key").value = "";
      $$("button", $settings).forEach(b => { b.disabled = false; });
      applyAppearance(state.prefs);
    });
    for (const media of [mediaDark, reduceTransparency, highContrast, forcedColors]) {
      media.addEventListener("change", () => applyAppearance($settings.open ? readPreferences() : state.prefs));
    }
    matchMedia("(min-width: 781px)").addEventListener("change", syncChrome);
  }

  async function loadDesktopWallpaper() {
    if (!desktop || !window.pywebview?.api?.wallpaper_chunk) return;
    const parts = [];
    let offset = 0;
    let mime = "image/png";
    while (true) {
      const res = await bridge().wallpaper_chunk(offset, 1024 * 1024);
      if (!res?.ok) return;
      mime = res.mime || mime;
      if (res.data) {
        const bin = atob(res.data);
        const bytes = new Uint8Array(bin.length);
        for (let i = 0; i < bin.length; i++) bytes[i] = bin.charCodeAt(i);
        parts.push(bytes);
      }
      if (res.done) break;
      offset = res.next_offset;
    }
    if (!parts.length) return;
    const url = URL.createObjectURL(new Blob(parts, { type: mime }));
    root.style.setProperty("--wallpaper", `url("${url}")`);
  }

  async function init() {
    bindEvents();
    renderExamples();
    updateBrief();
    try {
      await loadAppearance();
      updateStatus((await api("/api/config")).config);
      root.dataset.ready = "true";
      loadDesktopWallpaper().catch(() => {});
    } catch (err) {
      errorMessage(err.message);
      root.dataset.ready = "error";
    }
  }

  applyAppearance(state.prefs);
  if (desktop && !window.pywebview?.api?.request) window.addEventListener("pywebviewready", init, {once: true});
  else init();
})();
