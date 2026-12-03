(() => {
  "use strict";

  const bridge = window.WordFlowBridge;
  if (!bridge) return;

  const PREF_KEY = "cet6_exam_viewer_pref_v1";

  const CATEGORIES = [
    { key: "recent", icon: "🔥", label: "最新真题 (12套)", sub: "2025.12 – 2024.06 详解" },
    { key: "self_eval", icon: "🩺", label: "自我测评 (1套)", sub: "2023.12 摸底诊断卷" },
    { key: "mock", icon: "🎯", label: "模拟预测 (3套)", sub: "考前全真仿真模考" },
    { key: "sprint", icon: "⚡", label: "刷题冲刺 (8套)", sub: "2023.12 – 2022.06 速查" },
    { key: "special", icon: "📖", label: "专项预测 (60篇)", sub: "30易考范文 + 30热点翻译" },
  ];

  const TIMER_PRESETS = [
    { key: "full", label: "全卷 125m", sec: 125 * 60 },
    { key: "writing", label: "写作 30m", sec: 30 * 60 },
    { key: "listening", label: "听力 30m", sec: 30 * 60 },
    { key: "reading", label: "阅读 40m", sec: 40 * 60 },
    { key: "translation", label: "翻译 30m", sec: 30 * 60 },
  ];

  function loadViewerPrefs() {
    try {
      const raw = localStorage.getItem(PREF_KEY);
      if (!raw) return {};
      const parsed = JSON.parse(raw);
      return parsed && typeof parsed === "object" ? parsed : {};
    } catch (_) {
      return {};
    }
  }

  function saveViewerPrefs() {
    try {
      localStorage.setItem(
        PREF_KEY,
        JSON.stringify({
          layoutMode: eState.layoutMode,
          zoomPct: eState.zoomPct,
          dpi: eState.dpi,
        })
      );
    } catch (_) {}
  }

  const savedPrefs = loadViewerPrefs();

  const eState = {
    data: null,
    loaded: false,
    category: "recent", // recent | self_eval | mock | sprint | special
    activePaperId: "2025_12_s1",
    viewMode: "q", // "q" (试题卷) | "a" (答案详解)
    layoutMode: ["fit-page", "spread", "fit-width"].includes(savedPrefs.layoutMode)
      ? savedPrefs.layoutMode
      : "fit-page",
    sheetCollapsed: false,
    autoCollapsedSidebar: false,
    pageByPaperMode: {}, // "2025_12_s1:q" -> pageNum
    zoomPct: Number(savedPrefs.zoomPct) >= 70 && Number(savedPrefs.zoomPct) <= 180 ? Number(savedPrefs.zoomPct) : 100,
    dpi: savedPrefs.dpi === 180 ? 180 : 140,
    sheetTab: "all", // "all" | "listening" | "reading" | "subjective"
    specialTab: "writing", // "writing" | "translation"
    specialPage: 4,
    specialSearch: "",

    // Exam countdown timer
    timerPreset: "full",
    timerSec: 125 * 60,
    timerRunning: false,
    timerHandle: null,
  };

  const $ = (id) => document.getElementById(id);

  function esc(str) {
    return String(str || "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }

  function fmtHMS(totalSec) {
    const s = Math.max(0, Math.floor(totalSec));
    const h = Math.floor(s / 3600);
    const m = Math.floor((s % 3600) / 60);
    const r = s % 60;
    if (h > 0) return `${h}:${String(m).padStart(2, "0")}:${String(r).padStart(2, "0")}`;
    return `${String(m).padStart(2, "0")}:${String(r).padStart(2, "0")}`;
  }

  function getTr() {
    return bridge.getTrainingProgress();
  }

  function getPaper(pid) {
    if (!eState.data) return null;
    return eState.data.papers.find((p) => p.id === pid) || eState.data.papers[0];
  }

  function getCategoryPapers(cat = eState.category) {
    if (!eState.data) return [];
    return eState.data.papers.filter((p) => p.category === cat);
  }

  function shortPaperName(p) {
    const clean = p.title.replace(/^20\d\d年\d+月\s*/, "").replace(/^晓艳六级\s*/, "");
    return `${p.badge} · ${clean}`;
  }

  function getRecord(pid) {
    const tr = getTr();
    const rec = (tr.examRecords && tr.examRecords[pid]) || {};
    return {
      answers: rec.answers || {},
      writingScore: rec.writingScore ?? 10,
      transScore: rec.transScore ?? 10,
      submitted: Boolean(rec.submitted),
      notes: rec.notes || "",
      scoreSummary: rec.scoreSummary || null,
    };
  }

  function computeCet6Score(paper, rec) {
    const ans = rec.answers || {};
    const keys = paper.answers || {};
    let lRaw = 0, lCorrect = 0, lTotal = paper.hasListening ? 25 : 0;
    let rClozeOk = 0, rLongOk = 0, rCarefulOk = 0;
    const wrongList = [];

    if (paper.hasListening) {
      for (let q = 1; q <= 25; q++) {
        const k = keys[String(q)];
        const u = (ans[String(q)] || "").toUpperCase();
        if (u && u === k) {
          lCorrect++;
          lRaw += q >= 16 ? 2 : 1; // Sec A/B 1pt, Sec C 2pt (total 35)
        } else {
          wrongList.push({ q, u: u || "未选", k });
        }
      }
    }

    for (let q = 26; q <= 55; q++) {
      const k = keys[String(q)];
      const u = (ans[String(q)] || "").toUpperCase();
      if (u && u === k) {
        if (q <= 35) rClozeOk++;
        else if (q <= 45) rLongOk++;
        else rCarefulOk++;
      } else {
        wrongList.push({ q, u: u || "未选", k });
      }
    }

    const rRaw = rClozeOk * 0.5 + rLongOk * 1 + rCarefulOk * 2; // max 35
    const listening710 = paper.hasListening ? Math.round((lRaw / 35) * 248.5) : 0;
    const reading710 = Math.round((rRaw / 35) * 248.5);
    const writing710 = Math.round((Number(rec.writingScore ?? 10) / 15) * 106.5);
    const trans710 = Math.round((Number(rec.transScore ?? 10) / 15) * 106.5);

    const total710 = paper.hasListening
      ? listening710 + reading710 + writing710 + trans710
      : Math.round(((reading710 + writing710 + trans710) / 461.5) * 710);

    return {
      total710,
      hasListening: paper.hasListening,
      listening710,
      lCorrect,
      lTotal,
      reading710,
      rClozeOk,
      rLongOk,
      rCarefulOk,
      rCorrect: rClozeOk + rLongOk + rCarefulOk,
      writing710,
      trans710,
      wrongList,
    };
  }

  function getCurrentPage(paper) {
    const k = `${paper.id}:${eState.viewMode}`;
    const minP = eState.viewMode === "q" ? paper.qStart : paper.aStart;
    const maxP = eState.viewMode === "q" ? paper.qEnd : paper.aEnd;
    const saved = eState.pageByPaperMode[k];
    if (saved && saved >= minP && saved <= maxP) return saved;
    eState.pageByPaperMode[k] = minP;
    return minP;
  }

  function setCurrentPage(paper, pageNum) {
    const minP = eState.viewMode === "q" ? paper.qStart : paper.aStart;
    const maxP = eState.viewMode === "q" ? paper.qEnd : paper.aEnd;
    const clamped = Math.max(minP, Math.min(maxP, Number(pageNum) || minP));
    eState.pageByPaperMode[`${paper.id}:${eState.viewMode}`] = clamped;
    return clamped;
  }

  function prefetchPages(vol, pages) {
    if (!vol || !pages.length) return;
    const unique = [...new Set(pages)].slice(0, 4);
    if (!unique.length) return;
    fetch("/api/exam/prefetch", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ vol, pages: unique, dpi: eState.dpi }),
    }).catch(() => {});
  }

  function applyLayoutMode(mode) {
    if (!["fit-page", "spread", "fit-width"].includes(mode)) return;
    const prev = eState.layoutMode;
    eState.layoutMode = mode;
    saveViewerPrefs();

    // Auto-collapse left sidebar in 2-page spread mode so both A4 sheets stay huge & crisp
    if (mode === "spread" && prev !== "spread") {
      if (typeof bridge.isSidebarCollapsed === "function" && !bridge.isSidebarCollapsed()) {
        bridge.setSidebarCollapsed(true);
        eState.autoCollapsedSidebar = true;
      }
    } else if (mode !== "spread" && eState.autoCollapsedSidebar) {
      if (typeof bridge.setSidebarCollapsed === "function") {
        bridge.setSidebarCollapsed(false);
      }
      eState.autoCollapsedSidebar = false;
    }
  }

  function stepCurrentPage(deltaSign) {
    const step = eState.layoutMode === "spread" ? 2 : 1;
    if (eState.category === "special") {
      const sp = eState.data?.specialPredictions;
      if (!sp) return;
      const curP = Math.max(1, Math.min(sp.totalPages, eState.specialPage));
      if (deltaSign > 0) {
        const atEnd = eState.layoutMode === "spread" ? curP + 1 >= sp.totalPages : curP >= sp.totalPages;
        if (atEnd) return;
        eState.specialPage = Math.min(sp.totalPages, curP + step);
      } else {
        if (curP <= 1) return;
        eState.specialPage = Math.max(1, curP - step);
      }
      renderExamWorkspace();
      return;
    }

    const paper = getPaper(eState.activePaperId);
    if (!paper) return;
    const minP = eState.viewMode === "q" ? paper.qStart : paper.aStart;
    const maxP = eState.viewMode === "q" ? paper.qEnd : paper.aEnd;
    const curP = getCurrentPage(paper);
    if (deltaSign > 0) {
      const atEnd = eState.layoutMode === "spread" ? curP + 1 >= maxP : curP >= maxP;
      if (atEnd) return;
      setCurrentPage(paper, Math.min(maxP, curP + step));
    } else {
      if (curP <= minP) return;
      setCurrentPage(paper, Math.max(minP, curP - step));
    }
    renderExamWorkspace();
  }

  function renderPageCanvasHtml({ vol, curP, minP, maxP, titlePrefix, pageAttr }) {
    const isSpread = eState.layoutMode === "spread";
    const isFitWidth = eState.layoutMode === "fit-width";
    const rightP = isSpread && curP + 1 <= maxP ? curP + 1 : null;
    const step = isSpread ? 2 : 1;
    const atStart = curP <= minP;
    const atEnd = isSpread ? curP + 1 >= maxP : curP >= maxP;
    const prevTarget = Math.max(minP, curP - step);
    const nextTarget = Math.min(maxP, curP + step);

    // Prefetch upcoming spread/pages
    const toPrefetch = [];
    if (isSpread) {
      if (curP + 2 <= maxP) toPrefetch.push(curP + 2);
      if (curP + 3 <= maxP) toPrefetch.push(curP + 3);
      if (curP - 1 >= minP) toPrefetch.push(curP - 1);
    } else {
      if (curP + 1 <= maxP) toPrefetch.push(curP + 1);
      if (curP + 2 <= maxP) toPrefetch.push(curP + 2);
    }
    prefetchPages(vol, toPrefetch);

    const makeImgUrl = (pg) => `/api/exam/page?vol=${encodeURIComponent(vol)}&page=${pg}&dpi=${eState.dpi}`;
    const totalRel = maxP - minP + 1;

    if (isFitWidth) {
      const relCur = curP - minP + 1;
      return `
        <div class="ex-canvas-scroll mode-fit-width">
          <div class="ex-page-frame" style="width:${eState.zoomPct}%;">
            <img id="examPageImg" src="${makeImgUrl(curP)}" alt="${esc(titlePrefix)} 第 ${curP} 页" />
          </div>
          <div class="ex-bottom-pager">
            <button class="pill-btn" ${pageAttr}="${prevTarget}" ${atStart ? "disabled" : ""}>◀ 上一页</button>
            <span class="ex-page-badge">第 <strong>${relCur}</strong> / ${totalRel} 页</span>
            <button class="pill-btn" ${pageAttr}="${nextTarget}" ${atEnd ? "disabled" : ""}>下一页 ▶</button>
          </div>
        </div>
      `;
    }

    const leftRel = curP - minP + 1;
    const rightRel = rightP ? rightP - minP + 1 : null;

    const sheetsHtml = isSpread
      ? `
        <div class="ex-spread-stage ${rightP ? "has-two" : "has-one"}">
          <figure class="ex-page-sheet left-page">
            <img id="examPageImg" class="ex-page-img" src="${makeImgUrl(curP)}" alt="${esc(titlePrefix)} 第 ${curP} 页" />
            <figcaption class="ex-sheet-tag">第 ${leftRel} 页 · P${curP}</figcaption>
          </figure>
          ${
            rightP
              ? `<figure class="ex-page-sheet right-page">
                   <img id="examPageImgRight" class="ex-page-img" src="${makeImgUrl(rightP)}" alt="${esc(titlePrefix)} 第 ${rightP} 页" />
                   <figcaption class="ex-sheet-tag">第 ${rightRel} 页 · P${rightP}</figcaption>
                 </figure>`
              : ""
          }
        </div>`
      : `
        <div class="ex-spread-stage has-one">
          <figure class="ex-page-sheet single-page">
            <img id="examPageImg" class="ex-page-img" src="${makeImgUrl(curP)}" alt="${esc(titlePrefix)} 第 ${curP} 页" />
            <figcaption class="ex-sheet-tag">第 ${leftRel} / ${totalRel} 页 · PDF P${curP}</figcaption>
          </figure>
        </div>`;

    return `
      <div class="ex-canvas-scroll mode-${eState.layoutMode}">
        <button class="ex-edge-nav prev" ${pageAttr}="${prevTarget}" ${atStart ? "disabled" : ""} title="${isSpread ? "上两页 (←)" : "上一页 (←)"}">‹</button>
        ${sheetsHtml}
        <button class="ex-edge-nav next" ${pageAttr}="${nextTarget}" ${atEnd ? "disabled" : ""} title="${isSpread ? "下两页 (→)" : "下一页 (→)"}">›</button>
      </div>
    `;
  }

  // ==================== SIDEBAR PANEL ====================
  function renderExamSidebar() {
    const sb = $("examSidebarPanel");
    if (!sb || !eState.data) return;
    const tr = getTr();
    const records = tr.examRecords || {};
    const donePapers = eState.data.papers.filter((p) => records[p.id]?.submitted);
    const bestScore = donePapers.reduce((mx, p) => Math.max(mx, records[p.id]?.scoreSummary?.total710 || 0), 0);
    const spDone = Object.keys(tr.specialDone || {}).length;

    const catCards = CATEGORIES.map((c) => {
      let badge = c.sub;
      if (c.key === "special") {
        badge = `已背诵打卡 ${spDone} / 60 篇`;
      } else {
        const list = eState.data.papers.filter((p) => p.category === c.key);
        const dn = list.filter((p) => records[p.id]?.submitted).length;
        badge = `已模考 ${dn} / ${list.length} 套`;
      }
      const active = eState.category === c.key;
      return `
        <button class="review-action-card ${active ? "tr-side-active" : ""}" data-exam-cat="${c.key}">
          <div class="rac-left">
            <span class="rac-icon ${active ? "due" : "fav"}">${c.icon}</span>
            <div>
              <div class="rac-title">${esc(c.label)}</div>
              <div class="rac-sub">${esc(badge)}</div>
            </div>
          </div>
          <span class="rac-go">→</span>
        </button>`;
    }).join("");

    let paperListSection = "";
    if (eState.category !== "special") {
      const catPapers = getCategoryPapers(eState.category);
      const rows = catPapers
        .map((p) => {
          const r = records[p.id];
          const done = Boolean(r?.submitted);
          const sc = r?.scoreSummary?.total710;
          const active = p.id === eState.activePaperId;
          return `
            <button class="ex-side-paper ${active ? "active" : ""}" data-select-paper="${esc(p.id)}">
              <div class="ex-sp-row-main">
                <span class="ex-sp-row-title">${esc(shortPaperName(p))}</span>
                ${
                  done
                    ? `<span class="ex-sp-row-badge ok">${sc || "--"}分</span>`
                    : `<span class="ex-sp-row-badge">${p.hasListening ? "55题" : "30题"}</span>`
                }
              </div>
            </button>`;
        })
        .join("");
      paperListSection = `
        <div class="review-section">
          <div class="review-heading">当前分册套卷（点击切换）</div>
          <div class="ex-side-paper-list">${rows}</div>
        </div>`;
    }

    sb.innerHTML = `
      <div class="review-section">
        <div class="review-heading">全真模考战绩总览</div>
        <div class="ex-side-summary">
          <div><span>已完成套卷</span><strong>${donePapers.length} / ${eState.data.papers.length} 套</strong></div>
          <div><span>最高估分</span><strong class="${bestScore >= 425 ? "ok" : ""}">${bestScore > 0 ? `${bestScore} 分` : "--"}</strong></div>
        </div>
      </div>
      <div class="review-section">
        <div class="review-heading">按试卷分册切换（共 8 册 567 页）</div>
        ${catCards}
      </div>
      ${paperListSection}
    `;
  }

  // ==================== MAIN EXAM WORKSPACE ====================
  function renderExamWorkspace() {
    const el = $("examWorkspace");
    if (!el || !eState.data) return;

    const isSpecial = eState.category === "special";
    let list = [];
    let paper = null;
    let paperIdx = 0;

    if (!isSpecial) {
      list = getCategoryPapers(eState.category);
      paper = list.find((p) => p.id === eState.activePaperId);
      if (!paper && list.length) {
        paper = list[0];
        eState.activePaperId = paper.id;
      }
      paperIdx = list.findIndex((p) => p.id === paper?.id);
    }

    renderExamSidebar();

    const tr = getTr();
    const catOptions = CATEGORIES.map(
      (c) => `<option value="${esc(c.key)}" ${eState.category === c.key ? "selected" : ""}>${c.icon} ${esc(c.label)}</option>`
    ).join("");

    const paperSelectorHtml = !isSpecial && paper
      ? `
        <div class="ex-paper-picker">
          <button class="ex-hdr-nav-btn" data-select-paper="${esc(list[Math.max(0, paperIdx - 1)].id)}" ${paperIdx <= 0 ? "disabled" : ""} title="上一套卷">‹</button>
          <select class="ex-hdr-select ex-paper-sel" id="examPaperSelect" title="切换当前分册套卷">
            ${list
              .map((p) => {
                const r = tr.examRecords?.[p.id];
                const tag = r?.submitted ? ` ✓ ${r.scoreSummary?.total710 || "--"}分` : ` (${p.hasListening ? "55题" : "30题"})`;
                return `<option value="${esc(p.id)}" ${p.id === paper.id ? "selected" : ""}>${esc(shortPaperName(p))}${tag}</option>`;
              })
              .join("")}
          </select>
          <button class="ex-hdr-nav-btn" data-select-paper="${esc(list[Math.min(list.length - 1, paperIdx + 1)].id)}" ${paperIdx >= list.length - 1 ? "disabled" : ""} title="下一套卷">›</button>
        </div>`
      : `<span class="ex-special-pill">📖 30篇易考范文 + 30篇热点翻译（原书高清阅读）</span>`;

    const sheetToggleLabel = isSpecial
      ? eState.sheetCollapsed ? "📋 展开目录" : "📋 收起目录"
      : eState.sheetCollapsed ? "📋 展开答题卡" : "📋 收起答题卡";

    el.innerHTML = `
      <header class="ex-compact-header">
        <div class="ex-hdr-left">
          <button class="icon-btn ex-toggle-sb" title="展开/收起左侧导航栏">☰</button>
          <select class="ex-hdr-select ex-cat-sel" id="examCatSelect" title="切换试卷分册">
            ${catOptions}
          </select>
          ${paperSelectorHtml}
        </div>
        <div class="ex-hdr-right">
          <button class="pill-btn ex-hdr-btn ${eState.sheetCollapsed ? "active" : ""}" data-toggle-sheet="1" title="${isSpecial ? "收起/展开右侧话题目录，获得更大摊卷视野" : "收起/展开右侧答题卡，获得大屏摊卷视野"}">${sheetToggleLabel}</button>
          <button class="pill-btn ex-hdr-btn" data-exam-open-pdf="1" title="用系统默认阅读器打开当前分册完整 PDF">📄 原PDF</button>
          <button class="pill-btn ex-hdr-btn save-btn ex-save-now" title="立即保存学习进度 (⌘S)">💾 保存</button>
          <button class="pill-btn ex-hdr-btn ex-back-study">← 返回</button>
        </div>
      </header>

      <div class="ex-body">
        <div id="examHost" class="ex-host"></div>
      </div>
    `;

    const host = $("examHost");
    if (isSpecial) {
      renderSpecialPredictionsView(host);
    } else if (paper) {
      renderFullExamDeskView(host, paper);
    }
  }

  function renderFullExamDeskView(host, paper) {
    const rec = getRecord(paper.id);
    const score = rec.submitted ? computeCet6Score(paper, rec) : null;

    const minP = eState.viewMode === "q" ? paper.qStart : paper.aStart;
    const maxP = eState.viewMode === "q" ? paper.qEnd : paper.aEnd;
    const curP = getCurrentPage(paper);
    const isSpread = eState.layoutMode === "spread";
    const rightP = isSpread && curP + 1 <= maxP ? curP + 1 : null;
    const step = isSpread ? 2 : 1;
    const atStart = curP <= minP;
    const atEnd = isSpread ? curP + 1 >= maxP : curP >= maxP;
    const totalRel = maxP - minP + 1;
    const leftRel = curP - minP + 1;
    const rightRel = rightP ? rightP - minP + 1 : null;

    const pageRangeText = rightRel
      ? `第 <strong>${leftRel}–${rightRel}</strong> / ${totalRel} 页`
      : `第 <strong>${leftRel}</strong> / ${totalRel} 页`;
    const pdfRangeText = rightP ? `P${curP}–${rightP}` : `P${curP}`;

    const secOptions = [];
    if (paper.sections.writing) secOptions.push(`<option value="q:${paper.sections.writing}">✍️ 写作 (P${paper.sections.writing})</option>`);
    if (paper.sections.listening) secOptions.push(`<option value="q:${paper.sections.listening}">🎧 听力 (P${paper.sections.listening})</option>`);
    if (paper.sections.reading) secOptions.push(`<option value="q:${paper.sections.reading}">📚 阅读 (P${paper.sections.reading})</option>`);
    if (paper.sections.translation) secOptions.push(`<option value="q:${paper.sections.translation}">🔄 翻译 (P${paper.sections.translation})</option>`);
    if (paper.sections.key) secOptions.push(`<option value="a:${paper.sections.key}">🔑 答案速查 (P${paper.sections.key})</option>`);

    const isAndroidOffline = typeof bridge.isAndroidApp === "function" && bridge.isAndroidApp();
    const deskCls = [
      "ex-desk-split",
      eState.sheetCollapsed && !isAndroidOffline ? "sheet-collapsed" : "",
      isSpread && !eState.sheetCollapsed && !isAndroidOffline ? "spread-balanced" : "",
      isAndroidOffline ? "android-sheet-only" : "",
    ]
      .filter(Boolean)
      .join(" ");

    const readerPaneHtml = isAndroidOffline
      ? `
        <div class="ex-android-paper-card">
          <div class="ex-apc-top">
            <div>
              <span class="tr-tag red">${esc(paper.badge)}</span>
              <h3 class="ex-apc-title">${esc(paper.title)}</h3>
            </div>
            ${
              paper.linkedListenDrill
                ? `<button class="jump-chip blue" data-launch-listen="${esc(paper.linkedListenDrill)}">🔊 播报本套听力</button>`
                : ""
            }
          </div>
          <div class="ex-apc-meta">
            <div>✍️ 写作：${esc(paper.writingTopic || "见原卷")}</div>
            <div>🔄 翻译：${esc(paper.transTopic || "见原卷")}</div>
          </div>
          <div class="ex-apc-note">📱 手机轻量化模式：已内置全部 24 套全真答题卡与官方标准答案（710 分制自动阅卷），配合纸质卷或电脑原卷刷题超省心！</div>
        </div>`
      : `
        <!-- LEFT: Real-Booklet Exam Paper Reader -->
        <div class="ex-reader-pane">
          <div class="ex-reader-toolbar">
            <div class="ex-tb-group">
              <div class="ex-mode-toggle">
                <button class="ex-mode-btn ${eState.viewMode === "q" ? "active" : ""}" data-exam-mode="q">📝 试题</button>
                <button class="ex-mode-btn ${eState.viewMode === "a" ? "active" : ""}" data-exam-mode="a">✅ 详解</button>
              </div>
              <div class="ex-mode-toggle ex-layout-toggle" title="切换单页整页 / 双页摊开 / 宽幅缩放 (快捷键 1/2/3)">
                <button class="ex-mode-btn ${eState.layoutMode === "fit-page" ? "active" : ""}" data-layout-mode="fit-page">📄 单页</button>
                <button class="ex-mode-btn ${eState.layoutMode === "spread" ? "active" : ""}" data-layout-mode="spread">📖 双页</button>
                <button class="ex-mode-btn ${eState.layoutMode === "fit-width" ? "active" : ""}" data-layout-mode="fit-width">🔍 缩放</button>
              </div>
            </div>

            <div class="ex-tb-group ex-page-nav">
              <button class="mini-pill" data-exam-page="${Math.max(minP, curP - step)}" ${atStart ? "disabled" : ""} title="${isSpread ? "上两页 (←)" : "上一页 (←)"}">◀</button>
              <span class="ex-page-badge">${pageRangeText} <small>(${pdfRangeText})</small></span>
              <button class="mini-pill" data-exam-page="${Math.min(maxP, curP + step)}" ${atEnd ? "disabled" : ""} title="${isSpread ? "下两页 (→)" : "下一页 (→)"}">▶</button>
              ${
                eState.layoutMode === "fit-width"
                  ? `<span class="ex-tb-sep"></span>
                     <button class="mini-pill" data-exam-zoom="-15" title="缩小">－</button>
                     <span class="ex-zoom-val">${eState.zoomPct}%</span>
                     <button class="mini-pill" data-exam-zoom="15" title="放大">＋</button>`
                  : ""
              }
              <button class="mini-pill ${eState.dpi === 180 ? "active" : ""}" data-exam-dpi="1" title="切换超清 180 DPI 渲染">${eState.dpi === 180 ? "HD" : "标清"}</button>
            </div>

            <div class="ex-tb-group ex-sec-inline">
              ${
                secOptions.length
                  ? `<select class="ex-sec-select" id="examSecJump" title="快速跳转到指定题型页面">
                       <option value="">📍 直达板块…</option>
                       ${secOptions.join("")}
                     </select>`
                  : ""
              }
              ${
                paper.linkedListenDrill
                  ? `<button class="jump-chip blue ex-listen-chip" data-launch-listen="${esc(paper.linkedListenDrill)}" title="跳转到神经语音听力播报">🔊听力</button>`
                  : ""
              }
            </div>
          </div>

          ${renderPageCanvasHtml({
            vol: paper.vol,
            curP,
            minP,
            maxP,
            titlePrefix: paper.title,
            pageAttr: "data-exam-page",
          })}
        </div>`;

    host.innerHTML = `
      <div class="${deskCls}">
        ${readerPaneHtml}

        <!-- RIGHT: Interactive OER Answer Sheet & 710 Score Calculator -->
        ${
          eState.sheetCollapsed && !isAndroidOffline
            ? ""
            : `
        <div class="ex-sheet-pane">
          <div class="ex-timer-bar">
            <div class="ex-timer-top">
              <span class="tr-sub-label">⏱️ 15:00–17:25 仿真考场计时</span>
              <div class="tr-timer-box">
                <span class="tr-timer-val" id="examTimerDisplay">${fmtHMS(eState.timerSec)}</span>
                <button class="mini-pill ${eState.timerRunning ? "active" : ""}" data-ex-timer-toggle="1">${eState.timerRunning ? "⏸ 暂停" : "▶ 开始"}</button>
                <button class="mini-pill" data-ex-timer-reset="1">↺</button>
              </div>
            </div>
            <div class="ex-preset-row">
              ${TIMER_PRESETS.map(
                (pr) => `<button class="mini-pill ${eState.timerPreset === pr.key ? "active" : ""}" data-ex-timer-preset="${pr.key}">${esc(pr.label)}</button>`
              ).join("")}
            </div>
          </div>

          ${score ? renderScoreReportCard(paper, score) : ""}

          <div class="ex-sheet-tabs">
            <button class="ebb-filter ${eState.sheetTab === "all" ? "active" : ""}" data-sheet-tab="all">全卷答题卡</button>
            ${paper.hasListening ? `<button class="ebb-filter ${eState.sheetTab === "listening" ? "active" : ""}" data-sheet-tab="listening">听力 1–25</button>` : ""}
            <button class="ebb-filter ${eState.sheetTab === "reading" ? "active" : ""}" data-sheet-tab="reading">阅读 26–55</button>
            <button class="ebb-filter ${eState.sheetTab === "subjective" ? "active" : ""}" data-sheet-tab="subjective">写译自评</button>
          </div>

          <div class="ex-sheet-scroll">
            ${renderAnswerSheetHtml(paper, rec)}
          </div>

          <div class="ex-sheet-footer">
            <span class="tr-hint">已填 <strong>${Object.keys(rec.answers).length}</strong> / ${paper.hasListening ? 55 : 30} 客观题</span>
            <div class="tr-btn-row">
              ${
                rec.submitted
                  ? `<button class="btn-amber" data-ex-retry="${esc(paper.id)}">🔄 清空重考</button>
                     <button class="btn-primary" data-exam-mode="a">📖 看答案详解</button>`
                  : `<button class="btn-primary" data-ex-submit="${esc(paper.id)}">✅ 一键交卷 &amp; 710分制估分</button>`
              }
            </div>
          </div>
        </div>`
        }
      </div>
    `;
  }

  function renderScoreReportCard(paper, sc) {
    const passTag =
      sc.total710 >= 500
        ? `<span class="ex-pass-badge high">🔥 突破 500+ 高分！</span>`
        : sc.total710 >= 425
          ? `<span class="ex-pass-badge ok">🎉 稳过 425 及格线！</span>`
          : `<span class="ex-pass-badge warn">💪 距 425 还差 ${425 - sc.total710} 分，复盘错题！</span>`;

    return `
      <div class="ex-score-card">
        <div class="ex-sc-top">
          <div>
            <div class="tr-hint">${paper.hasListening ? "六级 710 分制综合估分" : "第3套（无独立听力）折合 710 估分"}</div>
            <div class="ex-sc-num">${sc.total710} <small>/ 710</small></div>
          </div>
          ${passTag}
        </div>
        <div class="ex-sc-grid">
          <div class="ex-sc-cell"><span>✍️ 写作</span><strong>${sc.writing710}</strong><small>/106.5</small></div>
          <div class="ex-sc-cell"><span>🎧 听力</span><strong>${paper.hasListening ? sc.listening710 : "--"}</strong><small>${paper.hasListening ? `${sc.lCorrect}/25题` : "共享前卷"}</small></div>
          <div class="ex-sc-cell"><span>📚 阅读</span><strong>${sc.reading710}</strong><small>${sc.rCorrect}/30题</small></div>
          <div class="ex-sc-cell"><span>🔄 翻译</span><strong>${sc.trans710}</strong><small>/106.5</small></div>
        </div>
        <div class="ex-sc-sub">阅读细分：选词 ${sc.rClozeOk}/10 · 段落匹配 ${sc.rLongOk}/10 · 仔细阅读 ${sc.rCarefulOk}/10</div>
        ${
          sc.wrongList.length
            ? `<div class="ex-wrong-box">
                <div class="tr-sub-label" style="margin-bottom:4px;">❌ 错题 / 未选题号 (${sc.wrongList.length} 题)：</div>
                <div class="ex-wrong-pills">
                  ${sc.wrongList.slice(0, 20).map((w) => `<span class="ex-w-pill">Q${w.q}: ${esc(w.u)}→<strong>${esc(w.k)}</strong></span>`).join("")}
                  ${sc.wrongList.length > 20 ? `<span class="tr-hint">等共 ${sc.wrongList.length} 题</span>` : ""}
                </div>
              </div>`
            : `<div class="ex-wrong-box ok">🏆 客观题全对！直接冲 600+ 没问题！</div>`
        }
      </div>
    `;
  }

  function renderBubbleRows(paper, rec, startQ, endQ) {
    let html = `<div class="ex-bubble-grid">`;
    for (let q = startQ; q <= endQ; q++) {
      const u = (rec.answers[String(q)] || "").toUpperCase();
      const k = paper.answers[String(q)] || "";
      const rowCls = rec.submitted ? (u === k ? "ok" : "err") : "";
      html += `<div class="ex-q-row ${rowCls}"><span class="ex-q-num">${q}</span><div class="ex-abcd">`;
      for (const ch of ["A", "B", "C", "D"]) {
        let cls = u === ch ? "picked" : "";
        if (rec.submitted) {
          if (ch === k) cls += " right";
          else if (u === ch && ch !== k) cls += " wrong";
        }
        html += `<button class="ex-bub ${cls}" data-ex-ans="${esc(paper.id)}:${q}:${ch}" ${rec.submitted ? "disabled" : ""}>${ch}</button>`;
      }
      html += `</div></div>`;
    }
    html += `</div>`;
    return html;
  }

  function renderSelectGrid(paper, rec, startQ, endQ, maxChar) {
    const letters = [];
    for (let code = 65; code <= maxChar.charCodeAt(0); code++) letters.push(String.fromCharCode(code));
    let html = `<div class="ex-sel-grid">`;
    for (let q = startQ; q <= endQ; q++) {
      const u = (rec.answers[String(q)] || "").toUpperCase();
      const k = paper.answers[String(q)] || "";
      const cls = rec.submitted ? (u === k ? "ok" : "err") : "";
      html += `
        <div class="ex-sel-item ${cls}">
          <span class="ex-q-num">${q}</span>
          <select class="ex-mini-sel" data-ex-sel="${esc(paper.id)}:${q}" ${rec.submitted ? "disabled" : ""}>
            <option value="">--</option>
            ${letters.map((lt) => `<option value="${lt}" ${u === lt ? "selected" : ""}>${lt}</option>`).join("")}
          </select>
          ${rec.submitted && u !== k ? `<span class="ex-ans-fix">${esc(k)}</span>` : ""}
        </div>`;
    }
    html += `</div>`;
    return html;
  }

  function renderAnswerSheetHtml(paper, rec) {
    const showL = paper.hasListening && (eState.sheetTab === "all" || eState.sheetTab === "listening");
    const showR = eState.sheetTab === "all" || eState.sheetTab === "reading";
    const showS = eState.sheetTab === "all" || eState.sheetTab === "subjective";
    const parts = [];

    if (showL) {
      parts.push(`
        <div class="ex-sec-card">
          <div class="ex-sec-title">🎧 Part II 听力理解（1–15 每题 7.1 分 · 16–25 每题 14.2 分）</div>
          ${renderBubbleRows(paper, rec, 1, 25)}
        </div>`);
    }
    if (showR) {
      parts.push(`
        <div class="ex-sec-card">
          <div class="ex-sec-title">🧩 Part III Section A 选词填空（26–35 · 每题 3.55 分）</div>
          ${renderSelectGrid(paper, rec, 26, 35, "O")}
        </div>
        <div class="ex-sec-card">
          <div class="ex-sec-title">🔍 Part III Section B 长篇段落匹配（36–45 · 每题 7.1 分）</div>
          ${renderSelectGrid(paper, rec, 36, 45, paper.longReadingMaxLetter || "P")}
        </div>
        <div class="ex-sec-card">
          <div class="ex-sec-title">📖 Part III Section C 仔细阅读（46–55 · 每题 14.2 分）</div>
          ${renderBubbleRows(paper, rec, 46, 55)}
        </div>`);
    }
    if (showS) {
      parts.push(`
        <div class="ex-sec-card">
          <div class="ex-sec-title">✍️ 写作 &amp; 翻译自评（0–15 档位制）</div>
          <div class="ex-topic-hint">写作主题：${esc(paper.writingTopic)}<br/>翻译主题：${esc(paper.transTopic)}</div>
          <div class="ex-slider-row">
            <label>写作自评（满分15）：<strong id="wScoreVal">${rec.writingScore}</strong> 分</label>
            <input type="range" min="0" max="15" step="1" value="${rec.writingScore}" data-ex-wscore="${esc(paper.id)}" />
          </div>
          <div class="ex-slider-row">
            <label>翻译自评（满分15）：<strong id="tScoreVal">${rec.transScore}</strong> 分</label>
            <input type="range" min="0" max="15" step="1" value="${rec.transScore}" data-ex-tscore="${esc(paper.id)}" />
          </div>
          <textarea class="tr-textarea" rows="4" style="font-size:13px;" data-ex-notes="${esc(paper.id)}" placeholder="记录本套卷错因、生词或写译复盘心得（自动保存）...">${esc(rec.notes)}</textarea>
        </div>`);
    }
    return parts.join("");
  }

  // ==================== SPECIAL PREDICTIONS HANDBOOK (60 TOPICS) ====================
  function renderSpecialPredictionsView(host) {
    const sp = eState.data.specialPredictions;
    const tr = getTr();
    const doneMap = tr.specialDone || {};
    const items = eState.specialTab === "writing" ? sp.writing : sp.translation;
    const q = eState.specialSearch.trim().toLowerCase();
    const filtered = items.filter((it) => !q || it.title.toLowerCase().includes(q) || (it.cat && it.cat.toLowerCase().includes(q)));

    const curP = Math.max(1, Math.min(sp.totalPages, eState.specialPage));
    const isSpread = eState.layoutMode === "spread";
    const rightP = isSpread && curP + 1 <= sp.totalPages ? curP + 1 : null;
    const step = isSpread ? 2 : 1;
    const atStart = curP <= 1;
    const atEnd = isSpread ? curP + 1 >= sp.totalPages : curP >= sp.totalPages;
    const pageRangeText = rightP
      ? `第 <strong>${curP}–${rightP}</strong> / ${sp.totalPages} 页`
      : `第 <strong>${curP}</strong> / ${sp.totalPages} 页`;

    const isAndroidOffline = typeof bridge.isAndroidApp === "function" && bridge.isAndroidApp();
    const deskCls = [
      "ex-desk-split",
      eState.sheetCollapsed && !isAndroidOffline ? "sheet-collapsed" : "",
      isSpread && !eState.sheetCollapsed && !isAndroidOffline ? "spread-balanced" : "",
      isAndroidOffline ? "android-sheet-only" : "",
    ]
      .filter(Boolean)
      .join(" ");

    const readerHtml = isAndroidOffline
      ? ""
      : `
        <div class="ex-reader-pane">
          <div class="ex-reader-toolbar">
            <div class="ex-tb-group">
              <div class="ex-mode-toggle ex-layout-toggle" title="切换整页单页 / 双页摊开 / 宽幅缩放 (快捷键 1/2/3)">
                <button class="ex-mode-btn ${eState.layoutMode === "fit-page" ? "active" : ""}" data-layout-mode="fit-page">📄 整页</button>
                <button class="ex-mode-btn ${eState.layoutMode === "spread" ? "active" : ""}" data-layout-mode="spread">📖 双页</button>
                <button class="ex-mode-btn ${eState.layoutMode === "fit-width" ? "active" : ""}" data-layout-mode="fit-width">🔍 缩放</button>
              </div>
              <span class="tr-sub-label" style="margin-left:4px;">《专项预测》原书</span>
            </div>

            <div class="ex-tb-group ex-page-nav">
              <button class="mini-pill" data-sp-page="${Math.max(1, curP - step)}" ${atStart ? "disabled" : ""}>◀</button>
              <span class="ex-page-badge">${pageRangeText}</span>
              <button class="mini-pill" data-sp-page="${Math.min(sp.totalPages, curP + step)}" ${atEnd ? "disabled" : ""}>▶</button>
              ${
                eState.layoutMode === "fit-width"
                  ? `<span class="ex-tb-sep"></span>
                     <button class="mini-pill" data-exam-zoom="-15">－</button>
                     <span class="ex-zoom-val">${eState.zoomPct}%</span>
                     <button class="mini-pill" data-exam-zoom="15">＋</button>`
                  : ""
              }
              <button class="mini-pill ${eState.dpi === 180 ? "active" : ""}" data-exam-dpi="1">${eState.dpi === 180 ? "HD" : "标清"}</button>
            </div>
          </div>

          ${renderPageCanvasHtml({
            vol: sp.vol,
            curP,
            minP: 1,
            maxP: sp.totalPages,
            titlePrefix: "专项预测",
            pageAttr: "data-sp-page",
          })}
        </div>`;

    host.innerHTML = `
      <div class="${deskCls}">
        ${readerHtml}

        ${
          eState.sheetCollapsed && !isAndroidOffline
            ? ""
            : `
        <div class="ex-sheet-pane">
          <div class="ex-timer-bar">
            <div class="tr-btn-row" style="justify-content:space-between;width:100%;">
              <div class="tr-btn-row">
                <button class="ebb-filter ${eState.specialTab === "writing" ? "active" : ""}" data-sp-tab="writing">✍️ 30篇易考范文</button>
                <button class="ebb-filter ${eState.specialTab === "translation" ? "active" : ""}" data-sp-tab="translation">🔄 30篇翻译预测</button>
              </div>
              <span class="tr-hint">已打卡 <strong>${Object.keys(doneMap).length}</strong> / 60</span>
            </div>
            <input id="specialSearchInput" type="search" class="ex-sp-search" value="${esc(eState.specialSearch)}" placeholder="搜索热点话题（如：内卷 / 汉服 / 低空经济 / 黑神话 / 机器人）..." />
          </div>

          <div class="ex-sheet-scroll">
            <div class="ex-sp-list">
              ${filtered
                .map((it) => {
                  const ok = Boolean(doneMap[it.id]);
                  const active = curP === it.page || (rightP && rightP === it.page);
                  return `
                    <div class="ex-sp-item ${active ? "active" : ""} ${ok ? "done" : ""}">
                      <button class="ex-sp-jump" data-sp-page="${it.page}">
                        <span class="ex-q-num">${String(it.num).padStart(2, "0")}</span>
                        <div style="text-align:left;">
                          <div class="ex-sp-title">${esc(it.title)}</div>
                          <div class="tr-hint">${it.cat ? `${esc(it.cat)} · ` : ""}P.${it.page}</div>
                        </div>
                      </button>
                      <button class="ebb-check ${ok ? "checked" : ""}" data-sp-done="${esc(it.id)}">${ok ? "✓ 已背" : "○ 打卡"}</button>
                    </div>`;
                })
                .join("")}
            </div>
          </div>
        </div>`
        }
      </div>
    `;
  }

  // ==================== EXAM TIMER ====================
  function toggleExamTimer() {
    if (eState.timerRunning) {
      clearInterval(eState.timerHandle);
      eState.timerHandle = null;
      eState.timerRunning = false;
    } else {
      eState.timerRunning = true;
      eState.timerHandle = setInterval(() => {
        if (eState.timerSec > 0) {
          eState.timerSec -= 1;
          const d = $("examTimerDisplay");
          if (d) d.textContent = fmtHMS(eState.timerSec);
        } else {
          clearInterval(eState.timerHandle);
          eState.timerHandle = null;
          eState.timerRunning = false;
          bridge.showToast("⏰ 模考倒计时结束！请点击「一键交卷」核对成绩");
        }
      }, 1000);
    }
    renderExamWorkspace();
  }

  function resetExamTimer(presetKey = eState.timerPreset) {
    const p = TIMER_PRESETS.find((x) => x.key === presetKey) || TIMER_PRESETS[0];
    eState.timerPreset = p.key;
    if (eState.timerHandle) clearInterval(eState.timerHandle);
    eState.timerHandle = null;
    eState.timerRunning = false;
    eState.timerSec = p.sec;
    renderExamWorkspace();
  }

  // ==================== EVENT BINDINGS ====================
  function bindExamEvents() {
    document.addEventListener("click", (e) => {
      if (!e.target.closest("#examWorkspace, #examSidebarPanel")) return;

      if (e.target.closest(".ex-toggle-sb")) {
        eState.autoCollapsedSidebar = false;
        bridge.toggleSidebar();
        return;
      }
      if (e.target.closest(".ex-save-now")) {
        bridge.saveProgressNow({ showToast: true });
        return;
      }
      if (e.target.closest(".ex-back-study")) {
        bridge.backToStudy();
        return;
      }

      if (e.target.closest("[data-toggle-sheet]")) {
        eState.sheetCollapsed = !eState.sheetCollapsed;
        renderExamWorkspace();
        return;
      }

      const layoutBtn = e.target.closest("[data-layout-mode]");
      if (layoutBtn) {
        applyLayoutMode(layoutBtn.dataset.layoutMode);
        renderExamWorkspace();
        return;
      }

      const catBtn = e.target.closest("[data-exam-cat]");
      if (catBtn) {
        eState.category = catBtn.dataset.examCat;
        renderExamWorkspace();
        return;
      }

      const paperBtn = e.target.closest("[data-select-paper]");
      if (paperBtn && !paperBtn.disabled) {
        eState.activePaperId = paperBtn.dataset.selectPaper;
        eState.viewMode = "q";
        renderExamWorkspace();
        return;
      }

      const modeBtn = e.target.closest("[data-exam-mode]");
      if (modeBtn) {
        eState.viewMode = modeBtn.dataset.examMode;
        renderExamWorkspace();
        return;
      }

      const pageBtn = e.target.closest("[data-exam-page]");
      if (pageBtn && !pageBtn.disabled) {
        const paper = getPaper(eState.activePaperId);
        if (paper) {
          setCurrentPage(paper, Number(pageBtn.dataset.examPage));
          renderExamWorkspace();
        }
        return;
      }

      const jumpSec = e.target.closest("[data-jump-sec]");
      if (jumpSec) {
        const [m, pg] = jumpSec.dataset.jumpSec.split(":");
        const paper = getPaper(eState.activePaperId);
        if (paper) {
          eState.viewMode = m;
          setCurrentPage(paper, Number(pg));
          renderExamWorkspace();
        }
        return;
      }

      const zoomBtn = e.target.closest("[data-exam-zoom]");
      if (zoomBtn) {
        eState.zoomPct = Math.max(70, Math.min(180, eState.zoomPct + Number(zoomBtn.dataset.examZoom)));
        applyLayoutMode("fit-width");
        saveViewerPrefs();
        renderExamWorkspace();
        return;
      }

      if (e.target.closest("[data-exam-dpi]")) {
        eState.dpi = eState.dpi === 180 ? 140 : 180;
        saveViewerPrefs();
        renderExamWorkspace();
        return;
      }

      if (e.target.closest("[data-exam-open-pdf]")) {
        const vol = eState.category === "special" ? "special_pred" : getPaper(eState.activePaperId)?.vol;
        if (vol) {
          fetch("/api/exam/open", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ vol }),
          })
            .then(() => bridge.showToast("📄 已用系统默认阅读器打开原版 PDF"))
            .catch(() => bridge.showToast("打开 PDF 失败", true));
        }
        return;
      }

      const launchListen = e.target.closest("[data-launch-listen]");
      if (launchListen) {
        bridge.openListeningDrill(launchListen.dataset.launchListen);
        return;
      }

      // Timer controls
      if (e.target.closest("[data-ex-timer-toggle]")) {
        toggleExamTimer();
        return;
      }
      if (e.target.closest("[data-ex-timer-reset]")) {
        resetExamTimer();
        return;
      }
      const presetBtn = e.target.closest("[data-ex-timer-preset]");
      if (presetBtn) {
        resetExamTimer(presetBtn.dataset.exTimerPreset);
        return;
      }

      // Answer sheet tabs & bubbles
      const stBtn = e.target.closest("[data-sheet-tab]");
      if (stBtn) {
        eState.sheetTab = stBtn.dataset.sheetTab;
        renderExamWorkspace();
        return;
      }

      const bub = e.target.closest("[data-ex-ans]");
      if (bub && !bub.disabled) {
        const [pid, q, ch] = bub.dataset.exAns.split(":");
        bridge.updateTrainingProgress((tr) => {
          if (!tr.examRecords) tr.examRecords = {};
          if (!tr.examRecords[pid]) tr.examRecords[pid] = { answers: {}, writingScore: 10, transScore: 10 };
          if (!tr.examRecords[pid].answers) tr.examRecords[pid].answers = {};
          tr.examRecords[pid].answers[q] = ch;
        });
        renderExamWorkspace();
        return;
      }

      const subBtn = e.target.closest("[data-ex-submit]");
      if (subBtn) {
        const pid = subBtn.dataset.exSubmit;
        const paper = getPaper(pid);
        if (!paper) return;
        const rec = getRecord(pid);
        const summary = computeCet6Score(paper, rec);
        bridge.updateTrainingProgress((tr) => {
          if (!tr.examRecords) tr.examRecords = {};
          tr.examRecords[pid] = {
            ...rec,
            submitted: true,
            scoreSummary: {
              total710: summary.total710,
              listening710: summary.listening710,
              reading710: summary.reading710,
              writing710: summary.writing710,
              trans710: summary.trans710,
            },
          };
        });
        renderExamWorkspace();
        bridge.showToast(`🎯 阅卷完成！本套估分 ${summary.total710} / 710 分`);
        return;
      }

      const retryBtn = e.target.closest("[data-ex-retry]");
      if (retryBtn) {
        const pid = retryBtn.dataset.exRetry;
        bridge.updateTrainingProgress((tr) => {
          if (tr.examRecords) delete tr.examRecords[pid];
        });
        renderExamWorkspace();
        bridge.showToast("已清空答题卡，可重新计时模考");
        return;
      }

      // Special Predictions navigation
      const spTab = e.target.closest("[data-sp-tab]");
      if (spTab) {
        eState.specialTab = spTab.dataset.spTab;
        eState.specialPage = eState.specialTab === "writing" ? 4 : 22;
        renderExamWorkspace();
        return;
      }
      const spPg = e.target.closest("[data-sp-page]");
      if (spPg && !spPg.disabled) {
        eState.specialPage = Number(spPg.dataset.spPage);
        renderExamWorkspace();
        return;
      }
      const spDone = e.target.closest("[data-sp-done]");
      if (spDone) {
        const sid = spDone.dataset.spDone;
        bridge.updateTrainingProgress((tr) => {
          if (!tr.specialDone) tr.specialDone = {};
          if (tr.specialDone[sid]) delete tr.specialDone[sid];
          else tr.specialDone[sid] = true;
        });
        renderExamWorkspace();
      }
    });

    document.addEventListener("change", (e) => {
      if (!e.target.closest("#examWorkspace")) return;
      if (e.target.id === "examCatSelect") {
        eState.category = e.target.value;
        renderExamWorkspace();
        return;
      }
      if (e.target.id === "examPaperSelect") {
        eState.activePaperId = e.target.value;
        eState.viewMode = "q";
        renderExamWorkspace();
        return;
      }
      if (e.target.id === "examSecJump" && e.target.value) {
        const [m, pg] = e.target.value.split(":");
        const paper = getPaper(eState.activePaperId);
        if (paper) {
          eState.viewMode = m;
          setCurrentPage(paper, Number(pg));
          renderExamWorkspace();
        }
        return;
      }
      const sel = e.target.closest("[data-ex-sel]");
      if (sel) {
        const [pid, q] = sel.dataset.exSel.split(":");
        const val = sel.value;
        bridge.updateTrainingProgress((tr) => {
          if (!tr.examRecords) tr.examRecords = {};
          if (!tr.examRecords[pid]) tr.examRecords[pid] = { answers: {}, writingScore: 10, transScore: 10 };
          if (!tr.examRecords[pid].answers) tr.examRecords[pid].answers = {};
          if (val) tr.examRecords[pid].answers[q] = val;
          else delete tr.examRecords[pid].answers[q];
        });
        renderExamWorkspace();
      }
    });

    document.addEventListener("input", (e) => {
      if (!e.target.closest("#examWorkspace")) return;
      if (e.target.id === "specialSearchInput") {
        eState.specialSearch = e.target.value;
        const pos = e.target.selectionStart;
        renderExamWorkspace();
        const inp = $("specialSearchInput");
        if (inp) {
          inp.focus();
          inp.setSelectionRange(pos, pos);
        }
        return;
      }
      const ws = e.target.closest("[data-ex-wscore]");
      if (ws) {
        const pid = ws.dataset.exWscore;
        const v = Number(ws.value);
        const lbl = $("wScoreVal");
        if (lbl) lbl.textContent = String(v);
        bridge.updateTrainingProgress((tr) => {
          if (!tr.examRecords) tr.examRecords = {};
          if (!tr.examRecords[pid]) tr.examRecords[pid] = { answers: {}, writingScore: 10, transScore: 10 };
          tr.examRecords[pid].writingScore = v;
        });
        return;
      }
      const ts = e.target.closest("[data-ex-tscore]");
      if (ts) {
        const pid = ts.dataset.exTscore;
        const v = Number(ts.value);
        const lbl = $("tScoreVal");
        if (lbl) lbl.textContent = String(v);
        bridge.updateTrainingProgress((tr) => {
          if (!tr.examRecords) tr.examRecords = {};
          if (!tr.examRecords[pid]) tr.examRecords[pid] = { answers: {}, writingScore: 10, transScore: 10 };
          tr.examRecords[pid].transScore = v;
        });
        return;
      }
      const notes = e.target.closest("[data-ex-notes]");
      if (notes) {
        const pid = notes.dataset.exNotes;
        bridge.updateTrainingProgress((tr) => {
          if (!tr.examRecords) tr.examRecords = {};
          if (!tr.examRecords[pid]) tr.examRecords[pid] = { answers: {}, writingScore: 10, transScore: 10 };
          tr.examRecords[pid].notes = notes.value;
        });
      }
    });

    // Keyboard shortcuts when reading exam papers: ← / → flip pages, 1 / 2 / 3 switch view mode
    document.addEventListener("keydown", (e) => {
      if (typeof bridge.getActiveView === "function" && bridge.getActiveView() !== "exam") return;
      if (e.metaKey || e.ctrlKey || e.altKey) return;
      const tag = (e.target && e.target.tagName) || "";
      if (tag === "INPUT" || tag === "TEXTAREA" || tag === "SELECT") return;
      const openModal = document.querySelector(".modal:not(.hidden)");
      if (openModal) return;

      if (e.key === "ArrowLeft") {
        e.preventDefault();
        stepCurrentPage(-1);
      } else if (e.key === "ArrowRight") {
        e.preventDefault();
        stepCurrentPage(1);
      } else if (e.key === "1") {
        e.preventDefault();
        applyLayoutMode("fit-page");
        renderExamWorkspace();
      } else if (e.key === "2") {
        e.preventDefault();
        applyLayoutMode("spread");
        renderExamWorkspace();
      } else if (e.key === "3") {
        e.preventDefault();
        applyLayoutMode("fit-width");
        renderExamWorkspace();
      }
    });
  }

  function openTarget(target) {
    if (!target || !eState.data) return;
    if (target === "special") {
      eState.category = "special";
    } else {
      const p = eState.data.papers.find((x) => x.id === target);
      if (p) {
        eState.category = p.category;
        eState.activePaperId = p.id;
        eState.viewMode = "q";
      }
    }
    renderExamWorkspace();
  }

  function onViewChange(viewName) {
    if (viewName === "exam" && eState.loaded) {
      if (eState.layoutMode === "spread" && typeof bridge.isSidebarCollapsed === "function" && !bridge.isSidebarCollapsed()) {
        bridge.setSidebarCollapsed(true);
        eState.autoCollapsedSidebar = true;
      }
      renderExamWorkspace();
    } else if (viewName !== "exam" && eState.autoCollapsedSidebar) {
      if (typeof bridge.setSidebarCollapsed === "function") {
        bridge.setSidebarCollapsed(false);
      }
      eState.autoCollapsedSidebar = false;
    }
  }

  window.WordFlowExams = {
    onViewChange,
    openTarget,
  };

  async function initExams() {
    bindExamEvents();
    try {
      const resp = await fetch("/exams_data.json");
      if (!resp.ok) throw new Error(`HTTP ${resp.status}`);
      eState.data = await resp.json();
      eState.loaded = true;
      bridge.onReady(() => {
        renderExamSidebar();
        renderExamWorkspace();
      });
    } catch (err) {
      console.error("Failed to load exams_data.json:", err);
    }
  }

  initExams();
})();
