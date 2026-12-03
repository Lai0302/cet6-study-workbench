(() => {
  "use strict";

  const bridge = window.WordFlowBridge;
  if (!bridge) return;

  const tState = {
    data: null,
    loaded: false,
    writingSub: "essay", // "essay" | "translation" | "golden" | "phrases"
    activePromptId: null,
    activeTransId: null,
    transRefMode: "high", // "high" | "basic"
    phraseCat: "all",
    phraseMask: false,
    showWritingModel: false,
    showTransRef: false,
    showTransHints: false,
    essayPlayingPara: -1,
    essayPlayRunId: 0,

    // Exam timers
    writingTimerSec: 25 * 60,
    writingTimerRunning: false,
    writingTimerHandle: null,
    transTimerSec: 25 * 60,
    transTimerRunning: false,
    transTimerHandle: null,
    readingTimerSec: 9 * 60,
    readingTimerRunning: false,
    readingTimerHandle: null,

    // Listening
    listeningSub: "drills", // "drills" | "phonetics" | "strategy"
    activeListenId: null,
    listenRate: 1.0,
    listenShowTranscript: false,
    listenPlaying: false,
    listenLineIdx: 0,
    listenRunId: 0,

    // Reading
    readingSub: "careful", // "careful" | "long" | "cloze" | "synonyms" | "strategy"
    activeCarefulId: null,
    highlightParaId: null,
    activeLongId: null,
    highlightLongLetter: null,
    activeClozeId: null,
    activeClozeBlank: 26,
    clozeShowPos: false,
    synonymMask: false,
  };

  const $ = (id) => document.getElementById(id);

  function esc(str) {
    return String(str || "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }

  function countEnglishWords(text) {
    const cleaned = String(text || "").trim();
    if (!cleaned) return 0;
    return cleaned.split(/\s+/).filter((t) => /[A-Za-z0-9]/.test(t)).length;
  }

  function fmtMMSS(totalSec) {
    const s = Math.max(0, Math.floor(totalSec));
    const m = Math.floor(s / 60);
    const r = s % 60;
    return `${String(m).padStart(2, "0")}:${String(r).padStart(2, "0")}`;
  }

  function getTr() {
    return bridge.getTrainingProgress();
  }

  function stopTrainingPlayback() {
    tState.listenRunId += 1;
    tState.listenPlaying = false;
    tState.essayPlayRunId += 1;
    tState.essayPlayingPara = -1;
    bridge.stopAllAudio();
    updateListeningPlayerUI();
  }

  function insertAtCursor(textarea, snippet) {
    if (!textarea) return;
    const start = textarea.selectionStart ?? textarea.value.length;
    const end = textarea.selectionEnd ?? textarea.value.length;
    const before = textarea.value.slice(0, start);
    const after = textarea.value.slice(end);
    const needSpaceBefore = before.length > 0 && !/[\s\n]$/.test(before);
    const ins = (needSpaceBefore ? " " : "") + snippet;
    textarea.value = before + ins + after;
    const pos = before.length + ins.length;
    textarea.focus();
    textarea.setSelectionRange(pos, pos);
    textarea.dispatchEvent(new Event("input", { bubbles: true }));
  }

  function splitSentences(paragraph) {
    return String(paragraph || "")
      .split(/(?<=[.!?])\s+/)
      .map((s) => s.trim())
      .filter(Boolean);
  }

  // ==================== SIDEBAR CONTEXT PANELS ====================
  function renderSidebars() {
    if (!tState.data) return;
    const tr = getTr();
    const wt = tState.data.writingTranslation;
    const ls = tState.data.listening;
    const rd = tState.data.reading;

    const wCount = Object.values(tr.writingDrafts || {}).filter((v) => countEnglishWords(v) >= 15).length;
    const tCount = Object.values(tr.translationDrafts || {}).filter((v) => countEnglishWords(v) >= 10).length;
    const pCount = Object.keys(tr.masteredPhrases || {}).length;

    const wSide = $("writingSidebarPanel");
    if (wSide) {
      wSide.innerHTML = `
        <div class="review-section">
          <div class="review-heading">写作与翻译模块导航</div>
          ${sideCard("writing", "essay", "✍️", "due", "写作实战沙盒", `${wCount} / ${wt.writingPrompts.length} 篇已动笔`, tState.writingSub === "essay")}
          ${sideCard("writing", "translation", "🔄", "fav", "翻译实战沙盒", `${tCount} / ${wt.translationTasks.length} 篇已译`, tState.writingSub === "translation")}
          ${sideCard("writing", "golden", "✨", "fuzzy", "满分句型 & 三段模板", `${wt.goldenSentences.length} 句型 · ${wt.templates.length} 模板`, tState.writingSub === "golden")}
          ${sideCard("writing", "phrases", "🔖", "due", "高频词块自测", `已背熟 ${pCount} / ${wt.highFreqPhrases.length}`, tState.writingSub === "phrases")}
        </div>
        <div class="review-section">
          <div class="review-heading">原书总复习导图</div>
          <button class="tr-side-map-btn" data-open-map="writing">🗺 查看原书《写作篇总结》</button>
          <button class="tr-side-map-btn" data-open-map="translation">🗺 查看原书《翻译篇总结》</button>
        </div>
      `;
    }

    const lsDone = Object.keys(tr.listeningSubmitted || {}).length;
    const lSide = $("listeningSidebarPanel");
    if (lSide) {
      lSide.innerHTML = `
        <div class="review-section">
          <div class="review-heading">听力理解模块导航</div>
          ${sideCard("listening", "drills", "🎧", "due", "2025 & 2024 真题盲听", `已完成 ${lsDone} / ${ls.drills.length} 套`, tState.listeningSub === "drills")}
          ${sideCard("listening", "phonetics", "🗣️", "fav", "连读与英美音实验室", "男女混搭 · 失爆击穿跟读", tState.listeningSub === "phonetics")}
          ${sideCard("listening", "strategy", "⚡", "fuzzy", "不听而猜 & 信号词库", "六句急救口诀 + 高频信号词", tState.listeningSub === "strategy")}
        </div>
        <div class="review-section">
          <div class="review-heading">原书总复习导图</div>
          <button class="tr-side-map-btn" data-open-map="listening">🗺 查看原书《听力理解总结》</button>
        </div>
      `;
    }

    const crDone = Object.keys(tr.carefulSubmitted || {}).length;
    const lrDone = Object.keys(tr.longSubmitted || {}).length;
    const bcDone = Object.keys(tr.clozeSubmitted || {}).length;
    const syDone = Object.keys(tr.masteredSynonyms || {}).length;
    const rSide = $("readingSidebarPanel");
    if (rSide) {
      rSide.innerHTML = `
        <div class="review-section">
          <div class="review-heading">阅读理解模块导航</div>
          ${sideCard("reading", "careful", "📖", "due", "仔细阅读精练 (20%)", `已完成 ${crDone} / ${rd.carefulReadingDrills.length} 篇`, tState.readingSub === "careful")}
          ${sideCard("reading", "long", "🔍", "fav", "长篇段落匹配 (10%)", `已完成 ${lrDone} / ${(rd.longReadingDrills || []).length} 篇`, tState.readingSub === "long")}
          ${sideCard("reading", "cloze", "🧩", "fuzzy", "选词填空实操 (5%)", `已完成 ${bcDone} / ${rd.bankedClozeDrills.length} 篇`, tState.readingSub === "cloze")}
          ${sideCard("reading", "synonyms", "🔁", "due", "高频同义替换自测", `已掌握 ${syDone} / ${rd.synonymPairs.length} 组`, tState.readingSub === "synonyms")}
          ${sideCard("reading", "strategy", "🧭", "fav", "40分钟策略 & 词性表", "仔细→长篇→选词黄金顺序", tState.readingSub === "strategy")}
        </div>
        <div class="review-section">
          <div class="review-heading">原书总复习导图</div>
          <button class="tr-side-map-btn" data-open-map="reading">🗺 查看原书《阅读理解总结》</button>
        </div>
      `;
    }
  }

  function sideCard(mod, sub, icon, iconCls, title, subText, active) {
    return `
      <button class="review-action-card ${active ? "tr-side-active" : ""}" data-tr-nav="${mod}:${sub}">
        <div class="rac-left">
          <span class="rac-icon ${iconCls}">${icon}</span>
          <div>
            <div class="rac-title">${esc(title)}</div>
            <div class="rac-sub">${esc(subText)}</div>
          </div>
        </div>
        <span class="rac-go">→</span>
      </button>`;
  }

  // ==================== WORKSPACE 4: WRITING & TRANSLATION ====================
  function renderWritingWorkspace() {
    const el = $("writingWorkspace");
    if (!el || !tState.data) return;
    const wt = tState.data.writingTranslation;
    if (!tState.activePromptId) tState.activePromptId = wt.writingPrompts[0].id;
    if (!tState.activeTransId) tState.activeTransId = wt.translationTasks[0].id;

    el.innerHTML = `
      <header class="ws-header">
        <div class="ws-title-group">
          <button class="icon-btn tr-toggle-sb" title="展开/收起目录">☰</button>
          <div>
            <h2>✍️ 六级写作与翻译实战台（占 30% · 213 分）</h2>
            <p class="ws-sub">同步《就这样过英语六级》+《武林秘籍》满分句型、三段模板、2024 真题与预测押题</p>
          </div>
        </div>
        <div class="ws-actions">
          <button class="pill-btn" data-open-map="writing">🗺 写作总图</button>
          <button class="pill-btn" data-open-map="translation">🗺 翻译总图</button>
          <button class="pill-btn save-btn tr-save-now">💾 保存</button>
          <button class="pill-btn tr-back-study">← 返回刷词</button>
        </div>
      </header>

      <div class="tr-scroll">
        <div class="planner-subtabs">
          <button class="p-subtab ${tState.writingSub === "essay" ? "active" : ""}" data-wsub="essay">✍️ 写作实战沙盒 (${wt.writingPrompts.length}篇)</button>
          <button class="p-subtab ${tState.writingSub === "translation" ? "active" : ""}" data-wsub="translation">🔄 翻译实战沙盒 (${wt.translationTasks.length}篇)</button>
          <button class="p-subtab ${tState.writingSub === "golden" ? "active" : ""}" data-wsub="golden">✨ 满分句型 &amp; 模板 (${wt.goldenSentences.length}式)</button>
          <button class="p-subtab ${tState.writingSub === "phrases" ? "active" : ""}" data-wsub="phrases">🔖 高频词块自测 (${wt.highFreqPhrases.length}词)</button>
        </div>
        <div id="writingBodyHost"></div>
      </div>
    `;

    const host = $("writingBodyHost");
    if (tState.writingSub === "essay") renderWritingEssayPane(host, wt);
    else if (tState.writingSub === "translation") renderWritingTranslationPane(host, wt);
    else if (tState.writingSub === "golden") renderWritingGoldenPane(host, wt);
    else renderWritingPhrasesPane(host, wt);
    renderSidebars();
  }

  function renderWritingEssayPane(host, wt) {
    const tr = getTr();
    const prompt = wt.writingPrompts.find((p) => p.id === tState.activePromptId) || wt.writingPrompts[0];
    const draft = (tr.writingDrafts && tr.writingDrafts[prompt.id]) || "";
    const wc = countEnglishWords(draft);
    const wcCls = wc === 0 ? "" : wc >= 150 && wc <= 200 ? "ok" : wc >= 120 && wc <= 220 ? "warn" : "low";
    const checks = (tr.writingChecks && tr.writingChecks[prompt.id]) || {};

    const chips = wt.writingPrompts
      .map((p) => {
        const w = countEnglishWords(tr.writingDrafts?.[p.id] || "");
        const active = p.id === prompt.id;
        return `
          <button class="tr-task-chip ${active ? "active" : ""}" data-select-prompt="${esc(p.id)}">
            <span class="ttc-badge">${esc(p.badge)}</span>
            <span class="ttc-title">${esc(p.title)}</span>
            ${w > 0 ? `<span class="ttc-meta">已写 ${w} 词</span>` : ""}
          </button>`;
      })
      .join("");

    const quickSnippets = wt.goldenSentences.slice(0, 6);

    host.innerHTML = `
      <div class="tr-task-strip">${chips}</div>
      <div class="tr-split-2">
        <div class="tr-col">
          <div class="tr-card">
            <div class="tr-card-head">
              <div>
                <span class="tr-tag red">${esc(prompt.badge)}</span>
                <h3 class="tr-title">${esc(prompt.title)}</h3>
              </div>
              <div class="tr-timer-box">
                <span class="tr-timer-val" id="writingTimerDisplay">${fmtMMSS(tState.writingTimerSec)}</span>
                <button class="mini-pill ${tState.writingTimerRunning ? "active" : ""}" data-timer-toggle="writing">${tState.writingTimerRunning ? "⏸ 暂停" : "▶ 25分计时"}</button>
                <button class="mini-pill" data-timer-reset="writing" title="重置为 25 分钟（留 5 分钟看听力）">↺</button>
              </div>
            </div>
            <div class="tr-directions">${esc(prompt.directions).replace(/\n/g, "<br/>")}</div>
            <div class="tr-outline-box">
              <div class="tr-sub-label">🎯 晓艳三段审题思路</div>
              <ul>${prompt.outline.map((x) => `<li>${esc(x)}</li>`).join("")}</ul>
            </div>
          </div>

          <div class="tr-card">
            <div class="tr-card-head">
              <div class="tr-sub-label">⚡ 一键插入高级句型 / 骨架（直接写进右侧草稿）</div>
            </div>
            <div class="tr-quick-insert-grid">
              ${prompt.requiredOpening ? `<button class="jump-chip" data-insert-essay="${esc(prompt.requiredOpening)}">📌 抄入必用首句</button>` : ""}
              <button class="jump-chip blue" data-apply-tpl="tpl_arg">📄 套用三段议论文骨架</button>
              ${quickSnippets
                .map(
                  (g) => `<button class="jump-chip" data-insert-essay="${esc(g.insertSnippet)}" title="${esc(g.insertSnippet)}">➕ ${esc(g.category.split("·")[1]?.trim() || g.category)}</button>`
                )
                .join("")}
            </div>
          </div>

          <div class="tr-card">
            <div class="tr-card-head">
              <div class="tr-sub-label">📖 参考范文（中英对照 · 可跟读背诵）</div>
              <div class="tr-btn-row">
                <button class="mini-pill" data-toggle-writing-model="1">${tState.showWritingModel ? "🙈 收起范文" : "👀 查看范文"}</button>
                <button class="mini-pill active" data-play-model-essay="1">🔊 朗读全文</button>
              </div>
            </div>
            <div class="${tState.showWritingModel ? "" : "hidden"}">
              ${prompt.modelParagraphs
                .map(
                  (mp, i) => `
                  <div class="tr-model-para ${tState.essayPlayingPara === i ? "speaking" : ""}">
                    <div class="tr-mp-top">
                      <span class="tr-tag blue">第 ${i + 1} 段</span>
                      <button class="mini-pill" data-speak-sent="${esc(mp.en)}">🔊 朗读本段</button>
                    </div>
                    <p class="tr-en-para">${esc(mp.en)}</p>
                    <p class="tr-cn-para">${esc(mp.cn)}</p>
                  </div>`
                )
                .join("")}
            </div>
          </div>
        </div>

        <div class="tr-col">
          <div class="tr-card tr-editor-card">
            <div class="tr-card-head">
              <div class="tr-sub-label">✍️ 实战写作草稿本（实时自动保存）</div>
              <div class="tr-word-meter ${wcCls}" id="essayWordCounter">
                <strong>${wc}</strong> 词 <small>(六级要求 150–200 词)</small>
              </div>
            </div>
            <textarea id="essayDraftInput" class="tr-textarea" rows="13" placeholder="在这里限时 25 分钟完成作文，写完留 5 分钟预读听力选项！点击左侧句型标签可直接插入光标处...">${esc(draft)}</textarea>
            <div class="tr-editor-foot">
              <span class="tr-hint">💡 按 ⌘S / Ctrl+S 立即落盘保存；切换题目不会丢失草稿</span>
              <button class="mini-pill" data-clear-essay="${esc(prompt.id)}">清空草稿</button>
            </div>
          </div>

          <div class="tr-card">
            <div class="tr-sub-label">✅ 考场交卷前 5 项保底自检清单</div>
            <div class="day-tasks" style="margin-top:8px;">
              ${wt.writingChecklist
                .map((item, idx) => {
                  const ck = Boolean(checks[idx]);
                  return `
                    <label class="day-task-item ${ck ? "done" : ""}">
                      <input type="checkbox" data-writing-check="${esc(prompt.id)}:${idx}" ${ck ? "checked" : ""} />
                      <span>${esc(item)}</span>
                    </label>`;
                })
                .join("")}
            </div>
          </div>
        </div>
      </div>
    `;
  }

  function renderWritingTranslationPane(host, wt) {
    const tr = getTr();
    const task = wt.translationTasks.find((t) => t.id === tState.activeTransId) || wt.translationTasks[0];
    const draft = (tr.translationDrafts && tr.translationDrafts[task.id]) || "";
    const wc = countEnglishWords(draft);
    const refText = tState.transRefMode === "high" ? task.refHigh : task.refBasic;

    const chips = wt.translationTasks
      .map((t) => {
        const w = countEnglishWords(tr.translationDrafts?.[t.id] || "");
        return `
          <button class="tr-task-chip ${t.id === task.id ? "active" : ""}" data-select-trans="${esc(t.id)}">
            <span class="ttc-badge">${esc(t.badge)}</span>
            <span class="ttc-title">${esc(t.title)}</span>
            ${w > 0 ? `<span class="ttc-meta">已译 ${w} 词</span>` : ""}
          </button>`;
      })
      .join("");

    host.innerHTML = `
      <div class="tr-task-strip">${chips}</div>
      <div class="tr-split-2">
        <div class="tr-col">
          <div class="tr-card">
            <div class="tr-card-head">
              <div>
                <span class="tr-tag red">${esc(task.badge)}</span>
                <h3 class="tr-title">${esc(task.title)}</h3>
              </div>
              <div class="tr-timer-box">
                <span class="tr-timer-val" id="transTimerDisplay">${fmtMMSS(tState.transTimerSec)}</span>
                <button class="mini-pill ${tState.transTimerRunning ? "active" : ""}" data-timer-toggle="trans">${tState.transTimerRunning ? "⏸ 暂停" : "▶ 25分计时"}</button>
                <button class="mini-pill" data-timer-reset="trans">↺</button>
              </div>
            </div>
            <div class="tr-cn-source">${esc(task.chinese)}</div>

            <div class="tr-sub-label" style="margin-top:12px;">🏷️ 核心考点词块（点击直接插入译文，点 🔊 发音）</div>
            <div class="tr-kw-wrap">
              ${task.keywords
                .map(
                  (kw) => `
                  <div class="tr-kw-pill">
                    <button class="tr-kw-ins" data-insert-trans="${esc(kw.en.replace(/\s*\([^)]*\)/g, ""))}" title="插入 ${esc(kw.en)}">
                      <strong>${esc(kw.cn)}</strong> <span>${esc(kw.en)}</span>
                    </button>
                    <button class="tr-kw-spk" data-speak-sent="${esc(kw.en.replace(/\s*\([^)]*\)/g, ""))}" title="朗读">🔊</button>
                  </div>`
                )
                .join("")}
            </div>
          </div>

          <div class="tr-card">
            <div class="tr-card-head">
              <div class="tr-sub-label">💡 晓艳逐句拆解与防失分提示</div>
              <button class="mini-pill" data-toggle-trans-hints="1">${tState.showTransHints ? "收起提示" : "展开逐句提示"}</button>
            </div>
            <ul class="tr-bullet-list ${tState.showTransHints ? "" : "hidden"}">
              ${task.sentenceHints.map((h) => `<li>${esc(h)}</li>`).join("")}
            </ul>
          </div>
        </div>

        <div class="tr-col">
          <div class="tr-card tr-editor-card">
            <div class="tr-card-head">
              <div class="tr-sub-label">✍️ 汉译英实战译文（实时自动保存）</div>
              <div class="tr-word-meter" id="transWordCounter"><strong>${wc}</strong> 词</div>
            </div>
            <textarea id="transDraftInput" class="tr-textarea" rows="11" placeholder="按「意群定态 → 先抓主干 → 补逻辑词」三步法译出英文，点击左侧考点词块可快速插入...">${esc(draft)}</textarea>
            <div class="tr-editor-foot">
              <span class="tr-hint">⚠️ 避坑：绝不 although...but 连用；朝代加 the；注意时态统一</span>
              <button class="mini-pill" data-clear-trans="${esc(task.id)}">清空</button>
            </div>
          </div>

          <div class="tr-card">
            <div class="tr-card-head">
              <div class="tr-sub-label">✨ 参考译文对照</div>
              <div class="tr-btn-row">
                <button class="mini-pill ${tState.transRefMode === "high" ? "active" : ""}" data-trans-ref-mode="high">🏆 高配满分版</button>
                <button class="mini-pill ${tState.transRefMode === "basic" ? "active" : ""}" data-trans-ref-mode="basic">🛡️ 保底稳过版</button>
                <button class="mini-pill" data-toggle-trans-ref="1">${tState.showTransRef ? "🙈 遮住" : "👀 显示译文"}</button>
              </div>
            </div>
            <div class="${tState.showTransRef ? "" : "hidden"}">
              <p class="tr-en-para" style="margin-top:10px;">${esc(refText)}</p>
              <div style="margin-top:8px;">
                <button class="mini-pill active" data-play-long-text="${esc(refText)}">🔊 逐句朗读参考译文</button>
              </div>
            </div>
          </div>
        </div>
      </div>

      <div class="tr-card" style="margin-top:14px;">
        <h3 class="tr-title" style="margin-bottom:10px;">🧭 《就这样过英语六级》翻译三大差异 &amp; 三步铁律</h3>
        <div class="tr-grid-3">
          ${wt.translationRules.differences
            .map((d) => `<div class="tr-mini-box"><h4>${esc(d.title)}</h4><p>${esc(d.desc)}</p></div>`)
            .join("")}
        </div>
        <div class="tr-split-2" style="margin-top:12px;">
          <div class="tr-mini-box">
            <h4>✅ 翻译三步法</h4>
            <ul class="tr-bullet-list">${wt.translationRules.steps.map((s) => `<li>${esc(s)}</li>`).join("")}</ul>
          </div>
          <div class="tr-mini-box warn">
            <h4>🚫 高频失分红线</h4>
            <ul class="tr-bullet-list">${wt.translationRules.pitfalls.map((p) => `<li>${esc(p)}</li>`).join("")}</ul>
          </div>
        </div>
      </div>
    `;
  }

  function renderWritingGoldenPane(host, wt) {
    host.innerHTML = `
      <div class="tr-split-2" style="margin-bottom:14px;">
        ${wt.principles
          .map(
            (pr) => `
            <div class="tr-card">
              <span class="tr-tag ${pr.tag === "保底原则" ? "blue" : "red"}">${esc(pr.tag)}</span>
              <h3 class="tr-title" style="margin-top:6px;">${esc(pr.title)}</h3>
              <ul class="tr-bullet-list">${pr.points.map((x) => `<li>${esc(x)}</li>`).join("")}</ul>
            </div>`
          )
          .join("")}
      </div>

      <h3 class="tr-section-h">✨ 晓艳 12 大写作满分句型（点击 🔊 跟读 / 一键写入沙盒）</h3>
      <div class="tr-golden-grid">
        ${wt.goldenSentences
          .map(
            (g) => `
            <div class="tr-golden-card">
              <div class="tr-gc-head">
                <span class="tr-tag red">${esc(g.category)}</span>
                <span class="tr-tag soft">${esc(g.badge)}</span>
              </div>
              <div class="tr-formula">${esc(g.formula)}</div>
              <div class="tr-usage">${esc(g.usage)}</div>
              <div class="tr-ex-box">
                <div class="tr-ex-en">${esc(g.exampleEn)}</div>
                <div class="tr-ex-cn">${esc(g.exampleCn)}</div>
              </div>
              <div class="tr-gc-actions">
                <button class="mini-pill" data-speak-sent="${esc(g.exampleEn)}">🔊 跟读例句</button>
                <button class="jump-chip blue" data-send-to-sandbox="${esc(g.insertSnippet)}">➕ 插入写作沙盒</button>
              </div>
            </div>`
          )
          .join("")}
      </div>

      <h3 class="tr-section-h" style="margin-top:18px;">🔗 六级写译必备六大逻辑连接词</h3>
      <div class="tr-card">
        <div class="tr-grid-3">
          ${wt.logicConnectors
            .map((c) => `<div class="tr-mini-box"><h4>${esc(c.group)}</h4><p class="tr-mono-words">${esc(c.words)}</p></div>`)
            .join("")}
        </div>
      </div>

      <h3 class="tr-section-h" style="margin-top:18px;">📄 晓艳四大文体三段式模板（点击直接套入写作沙盒）</h3>
      <div class="tr-split-2">
        ${wt.templates
          .map(
            (tpl) => `
            <div class="tr-card">
              <div class="tr-card-head">
                <div>
                  <h4 style="margin:0;">${esc(tpl.name)}</h4>
                  <p class="ws-sub">${esc(tpl.desc)}</p>
                </div>
                <button class="jump-chip blue" data-apply-tpl-goto="${esc(tpl.id)}">📋 套入写作沙盒</button>
              </div>
              <pre class="tr-pre">${esc(tpl.skeleton)}</pre>
            </div>`
          )
          .join("")}
      </div>
    `;
  }

  function renderWritingPhrasesPane(host, wt) {
    const tr = getTr();
    const cats = ["all", ...Array.from(new Set(wt.highFreqPhrases.map((p) => p.cat)))];
    const items = wt.highFreqPhrases.filter((p) => tState.phraseCat === "all" || p.cat === tState.phraseCat);
    const doneCnt = wt.highFreqPhrases.filter((p) => tr.masteredPhrases?.[p.id]).length;

    host.innerHTML = `
      <div class="tr-toolbar-card">
        <div class="ebb-filter-group">
          ${cats
            .map(
              (c) => `<button class="ebb-filter ${tState.phraseCat === c ? "active" : ""}" data-phrase-cat="${esc(c)}">${c === "all" ? "全部" : esc(c)}</button>`
            )
            .join("")}
        </div>
        <div class="tr-btn-row">
          <span class="tr-progress-pill">已背熟 <strong>${doneCnt}</strong> / ${wt.highFreqPhrases.length}</span>
          <button class="pill-btn ${tState.phraseMask ? "active" : ""}" data-toggle-phrase-mask="1">🙈 遮住英文自测</button>
        </div>
      </div>

      <div class="tr-phrase-grid ${tState.phraseMask ? "mask-en" : ""}">
        ${items
          .map((p) => {
            const ok = Boolean(tr.masteredPhrases?.[p.id]);
            return `
              <div class="tr-phrase-card ${ok ? "done" : ""}">
                <div class="tr-pc-top">
                  <span class="tr-tag soft">${esc(p.cat)}</span>
                  <button class="ebb-check ${ok ? "checked" : ""}" data-toggle-phrase-done="${esc(p.id)}">${ok ? "✓ 已背熟" : "○ 打卡"}</button>
                </div>
                <div class="tr-pc-cn">${esc(p.cn)}</div>
                <div class="tr-pc-en-row">
                  <span class="tr-pc-en">${esc(p.en)}</span>
                  <button class="mini-pill" data-speak-sent="${esc(p.en.replace(/\//g, " or "))}">🔊</button>
                </div>
              </div>`;
          })
          .join("")}
      </div>
    `;
  }

  // ==================== WORKSPACE 5: LISTENING ====================
  function renderListeningWorkspace() {
    const el = $("listeningWorkspace");
    if (!el || !tState.data) return;
    const ls = tState.data.listening;
    if (!tState.activeListenId) tState.activeListenId = ls.drills[0].id;

    el.innerHTML = `
      <header class="ws-header">
        <div class="ws-title-group">
          <button class="icon-btn tr-toggle-sb" title="展开/收起目录">☰</button>
          <div>
            <h2>🎧 六级听力理解实战台（占 35% · 248.5 分）</h2>
            <p class="ws-sub">2025.12 &amp; 2024.06 真题全题型男女英美混搭神经语音盲听 + 连读实验室 + 《武林秘籍》破解口诀</p>
          </div>
        </div>
        <div class="ws-actions">
          <button class="pill-btn" data-open-map="listening">🗺 听力总图</button>
          <button class="pill-btn save-btn tr-save-now">💾 保存</button>
          <button class="pill-btn tr-back-study">← 返回刷词</button>
        </div>
      </header>

      <div class="tr-scroll">
        <div class="planner-subtabs">
          <button class="p-subtab ${tState.listeningSub === "drills" ? "active" : ""}" data-lsub="drills">🎧 真题盲听实战 (${ls.drills.length}套)</button>
          <button class="p-subtab ${tState.listeningSub === "phonetics" ? "active" : ""}" data-lsub="phonetics">🗣️ 连读与英美音实验室</button>
          <button class="p-subtab ${tState.listeningSub === "strategy" ? "active" : ""}" data-lsub="strategy">⚡ 不听而猜口诀 &amp; 信号词</button>
        </div>
        <div id="listeningBodyHost"></div>
      </div>
    `;

    const host = $("listeningBodyHost");
    if (tState.listeningSub === "drills") renderListeningDrillsPane(host, ls);
    else if (tState.listeningSub === "phonetics") renderListeningPhoneticsPane(host, ls);
    else renderListeningStrategyPane(host, ls);
    renderSidebars();
  }

  function renderListeningDrillsPane(host, ls) {
    const tr = getTr();
    const drill = ls.drills.find((d) => d.id === tState.activeListenId) || ls.drills[0];
    const userAns = (tr.listeningAnswers && tr.listeningAnswers[drill.id]) || {};
    const submitted = Boolean(tr.listeningSubmitted && tr.listeningSubmitted[drill.id]);
    const showScript = submitted || tState.listenShowTranscript;

    let correctCnt = 0;
    if (submitted) {
      drill.questions.forEach((q) => {
        if (Number(userAns[q.num]) === q.answer) correctCnt++;
      });
    }

    const chips = ls.drills
      .map((d) => {
        const sub = Boolean(tr.listeningSubmitted?.[d.id]);
        const u = tr.listeningAnswers?.[d.id] || {};
        const sc = sub ? d.questions.filter((q) => Number(u[q.num]) === q.answer).length : 0;
        return `
          <button class="tr-task-chip ${d.id === drill.id ? "active" : ""}" data-select-listen="${esc(d.id)}">
            <span class="ttc-badge">${esc(d.section.split("·")[0].trim())}</span>
            <span class="ttc-title">${esc(d.title)}</span>
            ${sub ? `<span class="ttc-meta ok">✓ ${sc}/${d.questions.length}</span>` : ""}
          </button>`;
      })
      .join("");

    const curLine = drill.script[Math.min(tState.listenLineIdx, drill.script.length - 1)] || drill.script[0];
    const spkLabel = curLine.speaker === "M" ? "👨 男声" : curLine.speaker === "W" ? "👩 女声" : "🎙️ 播报";

    host.innerHTML = `
      <div class="tr-task-strip">${chips}</div>

      <div class="tr-audio-console">
        <div class="tr-ac-top">
          <div>
            <span class="tr-tag red">${esc(drill.badge)}</span>
            <span class="tr-tag blue">${esc(drill.voicesNote)}</span>
            <h3 class="tr-title" style="margin-top:6px;">${esc(drill.title)}</h3>
          </div>
          <div class="tr-btn-row">
            <select id="listenRateSelect" class="tr-select">
              <option value="0.8" ${tState.listenRate === 0.8 ? "selected" : ""}>0.80x 慢速精听</option>
              <option value="0.9" ${tState.listenRate === 0.9 ? "selected" : ""}>0.90x 清晰</option>
              <option value="1" ${tState.listenRate === 1 ? "selected" : ""}>1.00x 考场原速</option>
              <option value="1.15" ${tState.listenRate === 1.15 ? "selected" : ""}>1.15x 魔鬼提速</option>
            </select>
            <button class="pill-btn ${showScript ? "active" : ""}" data-toggle-transcript="1">
              ${showScript ? "📖 原文已展开" : "🙈 盲听中（点击看原文）"}
            </button>
          </div>
        </div>

        <div class="tr-ac-controls">
          <button id="btnListenPlay" class="btn-primary" data-listen-play="1">${tState.listenPlaying ? "⏸ 暂停播音" : "▶ 播放神经语音录音"}</button>
          <button class="pill-btn" data-listen-step="-1">⏮ 上一句</button>
          <button class="pill-btn" data-listen-step="1">⏭ 下一句</button>
          <button class="pill-btn" data-listen-restart="1">🔄 从头播放</button>
          <div class="tr-ac-status">
            <span id="listenLineMeta">${spkLabel} · 第 ${tState.listenLineIdx + 1} / ${drill.script.length} 句</span>
            <div class="progress-track" style="width:180px;">
              <div id="listenProgBar" class="progress-fill" style="width:${Math.round(((tState.listenLineIdx + 1) / drill.script.length) * 100)}%"></div>
            </div>
          </div>
        </div>
      </div>

      <div class="tr-split-2" style="margin-top:14px;">
        <div class="tr-col">
          <div class="tr-card">
            <div class="tr-card-head">
              <h3 class="tr-title">📝 听前审题 · 勾画关键词做题</h3>
              ${submitted ? `<span class="tr-score-badge">得分 ${correctCnt} / ${drill.questions.length}</span>` : ""}
            </div>
            <div class="tr-q-list">
              ${drill.questions
                .map((q) => {
                  const picked = userAns[q.num] !== undefined ? Number(userAns[q.num]) : -1;
                  const isOk = submitted && picked === q.answer;
                  return `
                    <div class="tr-q-block ${submitted ? (isOk ? "q-ok" : "q-err") : ""}">
                      <div class="tr-q-stem">
                        <strong>Q${q.num}.</strong> ${submitted ? esc(q.q) : '<span class="tr-blind-stem">🎧 盲听模式：题干在录音末尾提问，请先读选项预判！（交卷后显示题干）</span>'}
                      </div>
                      <div class="tr-opt-list">
                        ${q.options
                          .map((opt, oi) => {
                            const letter = String.fromCharCode(65 + oi);
                            let cls = picked === oi ? "selected" : "";
                            if (submitted) {
                              if (oi === q.answer) cls += " correct";
                              else if (picked === oi && oi !== q.answer) cls += " wrong";
                            }
                            return `
                              <button class="tr-opt-btn ${cls}" data-listen-pick="${esc(drill.id)}:${q.num}:${oi}" ${submitted ? "disabled" : ""}>
                                <span class="tr-opt-let">${letter}</span>
                                <span>${esc(opt)}</span>
                              </button>`;
                          })
                          .join("")}
                      </div>
                      ${submitted ? `<div class="tr-explain"><strong>【答案 ${String.fromCharCode(65 + q.answer)}】</strong> ${esc(q.explain)}</div>` : ""}
                    </div>`;
                })
                .join("")}
            </div>
            <div class="tr-submit-bar">
              ${
                submitted
                  ? `<button class="btn-amber" data-listen-retry="${esc(drill.id)}">🔄 重做本套真题</button>`
                  : `<button class="btn-primary" data-listen-submit="${esc(drill.id)}">✅ 提交判分 &amp; 解锁精听原文</button>`
              }
            </div>
          </div>
        </div>

        <div class="tr-col">
          <div class="tr-card">
            <div class="tr-card-head">
              <h3 class="tr-title">📜 精听双语原文（点击任意句子单句复读）</h3>
              <span class="tr-hint">金色高亮 = 真题出题定位句</span>
            </div>
            ${
              !showScript
                ? `<div class="tr-blind-cover">
                    <div style="font-size:32px;margin-bottom:8px;">🎧</div>
                    <strong>盲听实战模式已开启</strong>
                    <p>先看左侧选项划名词关键词 → 点击上方「播放神经语音录音」做题 → 提交后自动高亮全部答案句并支持单句精听复读！</p>
                    <button class="pill-btn" data-toggle-transcript="1">临时偷看原文</button>
                  </div>`
                : `<div class="tr-script-list">
                    ${drill.script
                      .map((line, li) => {
                        const isPlaying = tState.listenLineIdx === li && tState.listenPlaying;
                        const isCur = tState.listenLineIdx === li;
                        const spk = line.speaker === "M" ? "M" : line.speaker === "W" ? "W" : "🎙";
                        return `
                          <div class="tr-script-line ${isCur ? "active" : ""} ${isPlaying ? "speaking" : ""} ${line.qRef ? "has-qref" : ""}" data-listen-jump="${li}">
                            <div class="tr-sl-head">
                              <span class="tr-spk-badge ${line.speaker}">${spk} · #${li + 1}</span>
                              ${line.qRef ? `<span class="tr-qref-pill">🎯 第 ${line.qRef} 题出题句</span>` : ""}
                              <span class="tr-sl-play">🔊 点此复读</span>
                            </div>
                            <div class="tr-sl-en">${esc(line.en)}</div>
                            <div class="tr-sl-cn">${esc(line.cn)}</div>
                          </div>`;
                      })
                      .join("")}
                  </div>`
            }
          </div>
        </div>
      </div>
    `;
  }

  function updateListeningPlayerUI() {
    const btn = $("btnListenPlay");
    if (btn) btn.textContent = tState.listenPlaying ? "⏸ 暂停播音" : "▶ 播放神经语音录音";
    const ls = tState.data?.listening;
    if (!ls) return;
    const drill = ls.drills.find((d) => d.id === tState.activeListenId);
    if (!drill) return;
    const line = drill.script[Math.min(tState.listenLineIdx, drill.script.length - 1)];
    const meta = $("listenLineMeta");
    if (meta && line) {
      const spkLabel = line.speaker === "M" ? "👨 男声" : line.speaker === "W" ? "👩 女声" : "🎙️ 播报";
      meta.textContent = `${spkLabel} · 第 ${tState.listenLineIdx + 1} / ${drill.script.length} 句`;
    }
    const bar = $("listenProgBar");
    if (bar) bar.style.width = `${Math.round(((tState.listenLineIdx + 1) / drill.script.length) * 100)}%`;

    document.querySelectorAll(".tr-script-line").forEach((el) => {
      const idx = Number(el.dataset.listenJump);
      el.classList.toggle("active", idx === tState.listenLineIdx);
      el.classList.toggle("speaking", idx === tState.listenLineIdx && tState.listenPlaying);
    });
  }

  async function playListeningFrom(startIdx) {
    const drill = tState.data?.listening?.drills.find((d) => d.id === tState.activeListenId);
    if (!drill) return;
    stopTrainingPlayback();
    const runId = ++tState.listenRunId;
    tState.listenPlaying = true;
    tState.listenLineIdx = Math.max(0, Math.min(startIdx, drill.script.length - 1));
    updateListeningPlayerUI();

    for (let i = tState.listenLineIdx; i < drill.script.length; i++) {
      if (runId !== tState.listenRunId) return;
      tState.listenLineIdx = i;
      updateListeningPlayerUI();

      // Prefetch next 2 lines for seamless dialogue switching
      const upcoming = drill.script.slice(i + 1, i + 3).map((x) => ({ text: x.en, voice: x.voice }));
      if (upcoming.length) bridge.prefetchSentences(upcoming);

      const line = drill.script[i];
      const acc = line.voice && line.voice.startsWith("en-GB") ? "uk" : "us";
      const ok = await bridge.playSentence(line.en, { voice: line.voice, accent: acc, rate: tState.listenRate });
      if (!ok || runId !== tState.listenRunId) {
        if (runId === tState.listenRunId) {
          tState.listenPlaying = false;
          updateListeningPlayerUI();
        }
        return;
      }
      // Small natural pause between dialogue turns
      await new Promise((r) => setTimeout(r, 260));
    }

    if (runId === tState.listenRunId) {
      tState.listenPlaying = false;
      updateListeningPlayerUI();
      bridge.showToast("🎧 本篇录音播放完毕，快来核对答案吧！");
    }
  }

  function renderListeningPhoneticsPane(host, ls) {
    host.innerHTML = ls.phoneticsDrills
      .map(
        (grp) => `
        <div class="tr-card" style="margin-bottom:14px;">
          <h3 class="tr-title" style="margin-bottom:12px;">🗣️ ${esc(grp.title)}</h3>
          <div class="tr-phon-grid">
            ${grp.items
              .map(
                (it) => `
                <div class="tr-mini-box">
                  <h4>${esc(it.label)}</h4>
                  <div class="tr-sample-row">
                    ${it.samples
                      .map(
                        (s) => `
                        <div class="tr-sample-chip">
                          <span>${esc(s)}</span>
                          <button class="tr-mini-acc" data-speak-acc="us" data-speak-text="${esc(s)}" title="美音朗读">🇺🇸</button>
                          <button class="tr-mini-acc" data-speak-acc="uk" data-speak-text="${esc(s)}" title="英音朗读">🇬🇧</button>
                        </div>`
                      )
                      .join("")}
                  </div>
                </div>`
              )
              .join("")}
          </div>
        </div>`
      )
      .join("");
  }

  function renderListeningStrategyPane(host, ls) {
    host.innerHTML = `
      <div class="tr-card tr-mantra-card" style="margin-bottom:14px;">
        <span class="tr-tag red">🔥 武林秘籍 · 听力急救绝招</span>
        <h3 class="tr-title" style="margin:6px 0 12px;">解题中的「不听而猜」与视听一致铁律</h3>
        <div class="tr-split-2">
          ${ls.guessMantra
            .map((m) => `<div class="tr-mini-box"><h4>⚡ ${esc(m.rule)}</h4><p>${esc(m.tip)}</p></div>`)
            .join("")}
        </div>
      </div>

      <h3 class="tr-section-h">📊 听力三大题型分值分布与破题三步法</h3>
      <div class="tr-grid-3" style="margin-bottom:16px;">
        ${ls.typeStrategies
          .map(
            (ts) => `
            <div class="tr-card">
              <span class="tr-tag blue">${esc(ts.quota)}</span>
              <h4 style="margin:8px 0 4px;">${esc(ts.type)}</h4>
              <div class="tr-hint" style="margin-bottom:8px;">🎯 目标：${esc(ts.target)}</div>
              <ul class="tr-bullet-list">${ts.steps.map((s) => `<li>${esc(s)}</li>`).join("")}</ul>
            </div>`
          )
          .join("")}
      </div>

      <h3 class="tr-section-h">🔔 高频听力出题信号词速听墙（点击立刻磨耳朵！）</h3>
      <div class="tr-card">
        ${ls.signalWords
          .map(
            (sw) => `
            <div class="tr-sig-group">
              <div class="tr-sub-label">${esc(sw.group)}</div>
              <div class="tr-sample-row">
                ${sw.words
                  .map((w) => `<button class="jump-chip blue" data-speak-sent="${esc(w)}">🔊 ${esc(w)}</button>`)
                  .join("")}
              </div>
            </div>`
          )
          .join("")}
      </div>
    `;
  }

  // ==================== WORKSPACE 6: READING ====================
  function renderReadingWorkspace() {
    const el = $("readingWorkspace");
    if (!el || !tState.data) return;
    const rd = tState.data.reading;
    if (!tState.activeCarefulId) tState.activeCarefulId = rd.carefulReadingDrills[0].id;
    if (!tState.activeClozeId) tState.activeClozeId = rd.bankedClozeDrills[0].id;

    el.innerHTML = `
      <header class="ws-header">
        <div class="ws-title-group">
          <button class="icon-btn tr-toggle-sb" title="展开/收起目录">☰</button>
          <div>
            <h2>📚 六级阅读理解真题实战台（占 35% · 248.5 分）</h2>
            <p class="ws-sub">严格执行晓艳「仔细阅读 18m → 长篇匹配 15m → 选词填空 7m」黄金做题顺序</p>
          </div>
        </div>
        <div class="ws-actions">
          <button class="pill-btn" data-open-map="reading">🗺 阅读总图</button>
          <button class="pill-btn save-btn tr-save-now">💾 保存</button>
          <button class="pill-btn tr-back-study">← 返回刷词</button>
        </div>
      </header>

      <div class="tr-scroll">
        <div class="planner-subtabs">
          <button class="p-subtab ${tState.readingSub === "careful" ? "active" : ""}" data-rsub="careful">📖 仔细阅读 (${rd.carefulReadingDrills.length}篇)</button>
          <button class="p-subtab ${tState.readingSub === "long" ? "active" : ""}" data-rsub="long">🔍 长篇段落匹配 (${(rd.longReadingDrills || []).length}篇)</button>
          <button class="p-subtab ${tState.readingSub === "cloze" ? "active" : ""}" data-rsub="cloze">🧩 选词填空 (${rd.bankedClozeDrills.length}篇)</button>
          <button class="p-subtab ${tState.readingSub === "synonyms" ? "active" : ""}" data-rsub="synonyms">🔁 同义替换 (${rd.synonymPairs.length}组)</button>
          <button class="p-subtab ${tState.readingSub === "strategy" ? "active" : ""}" data-rsub="strategy">🧭 策略 &amp; 词性表</button>
        </div>
        <div id="readingBodyHost"></div>
      </div>
    `;

    const host = $("readingBodyHost");
    if (tState.readingSub === "careful") renderCarefulReadingPane(host, rd);
    else if (tState.readingSub === "long") renderLongReadingPane(host, rd);
    else if (tState.readingSub === "cloze") renderBankedClozePane(host, rd);
    else if (tState.readingSub === "synonyms") renderReadingSynonymsPane(host, rd);
    else renderReadingStrategyPane(host, rd);
    renderSidebars();
  }

  function renderLongReadingPane(host, rd) {
    const drills = rd.longReadingDrills || [];
    if (!drills.length) {
      host.innerHTML = `<div class="tr-card">暂无长篇阅读真题</div>`;
      return;
    }
    if (!tState.activeLongId) tState.activeLongId = drills[0].id;
    const drill = drills.find((d) => d.id === tState.activeLongId) || drills[0];
    const tr = getTr();
    const userAns = (tr.longAnswers && tr.longAnswers[drill.id]) || {};
    const submitted = Boolean(tr.longSubmitted && tr.longSubmitted[drill.id]);
    const score = submitted ? drill.statements.filter((s) => userAns[s.num] === s.answer).length : 0;
    const letters = drill.paragraphs.map((p) => p.letter);

    host.innerHTML = `
      <div class="tr-split-2 reading-split">
        <div class="tr-col">
          <div class="tr-card tr-passage-card">
            <div class="tr-card-head">
              <div>
                <span class="tr-tag red">${esc(drill.badge)}</span>
                <h3 class="tr-title" style="margin-top:6px;">${esc(drill.title)}</h3>
              </div>
              <span class="tr-hint">共 ${drill.paragraphs.length} 段（A–${letters[letters.length - 1]}）</span>
            </div>
            <div class="tr-passage-body">
              ${drill.paragraphs
                .map((p) => {
                  const hl = tState.highlightLongLetter === p.letter;
                  return `
                    <div class="tr-para ${hl ? "evidence-hl" : ""}" id="lpara_${esc(p.letter)}">
                      <span class="tr-para-num">${esc(p.letter)}</span>
                      <p>${esc(p.text)}</p>
                    </div>`;
                })
                .join("")}
            </div>
          </div>
        </div>

        <div class="tr-col">
          <div class="tr-card">
            <div class="tr-card-head">
              <h3 class="tr-title">🔍 10 句段落信息匹配（每题 7.1 分）</h3>
              ${submitted ? `<span class="tr-score-badge">正确 ${score} / 10</span>` : `<span class="tr-hint">已选 ${Object.keys(userAns).length} / 10</span>`}
            </div>
            <div class="tr-q-list">
              ${drill.statements
                .map((st) => {
                  const picked = userAns[st.num] || "";
                  const isOk = submitted && picked === st.answer;
                  return `
                    <div class="tr-q-block ${submitted ? (isOk ? "q-ok" : "q-err") : ""}">
                      <div class="tr-long-row">
                        <div class="tr-q-stem" style="margin:0;flex:1;"><strong>${st.num}.</strong> ${esc(st.text)}</div>
                        <select class="tr-select tr-long-sel" data-long-pick="${esc(drill.id)}:${st.num}" ${submitted ? "disabled" : ""}>
                          <option value="">选段落</option>
                          ${letters.map((lt) => `<option value="${lt}" ${picked === lt ? "selected" : ""}>[${lt}] 段</option>`).join("")}
                        </select>
                      </div>
                      ${
                        submitted
                          ? `<div class="tr-explain">
                              <div class="tr-exp-top">
                                <strong>【答案 ${esc(st.answer)} 段】${picked && picked !== st.answer ? `（你选了 ${esc(picked)}）` : ""}</strong>
                                <button class="jump-chip" data-hl-long="${esc(st.answer)}">📍 高亮定位 [${esc(st.answer)}] 段</button>
                              </div>
                              <div>${esc(st.explain)}</div>
                            </div>`
                          : ""
                      }
                    </div>`;
                })
                .join("")}
            </div>
            <div class="tr-submit-bar">
              ${
                submitted
                  ? `<button class="btn-amber" data-long-retry="${esc(drill.id)}">🔄 重做本篇匹配</button>`
                  : `<button class="btn-primary" data-long-submit="${esc(drill.id)}">✅ 提交判分 &amp; 显示段落定位</button>`
              }
            </div>
          </div>
        </div>
      </div>
    `;
  }

  function renderCarefulReadingPane(host, rd) {
    const tr = getTr();
    const drill = rd.carefulReadingDrills.find((d) => d.id === tState.activeCarefulId) || rd.carefulReadingDrills[0];
    const userAns = (tr.carefulAnswers && tr.carefulAnswers[drill.id]) || {};
    const submitted = Boolean(tr.carefulSubmitted && tr.carefulSubmitted[drill.id]);
    const score = submitted ? drill.questions.filter((q) => Number(userAns[q.num]) === q.answer).length : 0;

    const chips = rd.carefulReadingDrills
      .map((d) => {
        const sub = Boolean(tr.carefulSubmitted?.[d.id]);
        const u = tr.carefulAnswers?.[d.id] || {};
        const sc = sub ? d.questions.filter((q) => Number(u[q.num]) === q.answer).length : 0;
        return `
          <button class="tr-task-chip ${d.id === drill.id ? "active" : ""}" data-select-careful="${esc(d.id)}">
            <span class="ttc-badge">${esc(d.badge.split("·")[0].trim())}</span>
            <span class="ttc-title">${esc(d.title)}</span>
            ${sub ? `<span class="ttc-meta ok">✓ ${sc}/${d.questions.length}</span>` : ""}
          </button>`;
      })
      .join("");

    host.innerHTML = `
      <div class="tr-task-strip">${chips}</div>
      <div class="tr-split-2 reading-split">
        <div class="tr-col">
          <div class="tr-card tr-passage-card">
            <div class="tr-card-head">
              <div>
                <span class="tr-tag red">${esc(drill.badge)}</span>
                <h3 class="tr-title" style="margin-top:6px;">${esc(drill.title)}</h3>
              </div>
              <div class="tr-timer-box">
                <span class="tr-timer-val" id="readingTimerDisplay">${fmtMMSS(tState.readingTimerSec)}</span>
                <button class="mini-pill ${tState.readingTimerRunning ? "active" : ""}" data-timer-toggle="reading">${tState.readingTimerRunning ? "⏸ 暂停" : "▶ 9分限时"}</button>
                <button class="mini-pill" data-timer-reset="reading">↺</button>
              </div>
            </div>
            <div class="tr-passage-body">
              ${drill.paragraphs
                .map((p, idx) => {
                  const hl = tState.highlightParaId === p.id;
                  return `
                    <div class="tr-para ${hl ? "evidence-hl" : ""}" id="para_${esc(p.id)}">
                      <span class="tr-para-num">P${idx + 1}</span>
                      <p>${esc(p.text)}</p>
                    </div>`;
                })
                .join("")}
            </div>
          </div>
        </div>

        <div class="tr-col">
          <div class="tr-card">
            <div class="tr-card-head">
              <h3 class="tr-title">📝 仔细阅读 5 题（每题 14.2 分！）</h3>
              ${submitted ? `<span class="tr-score-badge">得分 ${score} / ${drill.questions.length}</span>` : ""}
            </div>
            <div class="tr-q-list">
              ${drill.questions
                .map((q) => {
                  const picked = userAns[q.num] !== undefined ? Number(userAns[q.num]) : -1;
                  const isOk = submitted && picked === q.answer;
                  return `
                    <div class="tr-q-block ${submitted ? (isOk ? "q-ok" : "q-err") : ""}">
                      <div class="tr-q-stem"><strong>${q.num}.</strong> ${esc(q.q)}</div>
                      <div class="tr-opt-list">
                        ${q.options
                          .map((opt, oi) => {
                            const letter = String.fromCharCode(65 + oi);
                            let cls = picked === oi ? "selected" : "";
                            if (submitted) {
                              if (oi === q.answer) cls += " correct";
                              else if (picked === oi && oi !== q.answer) cls += " wrong";
                            }
                            return `
                              <button class="tr-opt-btn ${cls}" data-careful-pick="${esc(drill.id)}:${q.num}:${oi}" ${submitted ? "disabled" : ""}>
                                <span class="tr-opt-let">${letter}</span>
                                <span>${esc(opt)}</span>
                              </button>`;
                          })
                          .join("")}
                      </div>
                      ${
                        submitted
                          ? `<div class="tr-explain">
                              <div class="tr-exp-top">
                                <strong>【答案 ${String.fromCharCode(65 + q.answer)}】</strong>
                                <button class="jump-chip" data-hl-para="${esc(q.paraRef)}">📍 高亮定位 ${esc(q.paraRef.toUpperCase())}</button>
                              </div>
                              <div>${esc(q.explain)}</div>
                            </div>`
                          : ""
                      }
                    </div>`;
                })
                .join("")}
            </div>
            <div class="tr-submit-bar">
              ${
                submitted
                  ? `<button class="btn-amber" data-careful-retry="${esc(drill.id)}">🔄 重做本篇阅读</button>`
                  : `<button class="btn-primary" data-careful-submit="${esc(drill.id)}">✅ 提交判分 &amp; 显示原文定位</button>`
              }
            </div>
          </div>
        </div>
      </div>
    `;
  }

  function renderBankedClozePane(host, rd) {
    const tr = getTr();
    const drill = rd.bankedClozeDrills.find((d) => d.id === tState.activeClozeId) || rd.bankedClozeDrills[0];
    const userAns = (tr.clozeAnswers && tr.clozeAnswers[drill.id]) || {};
    const submitted = Boolean(tr.clozeSubmitted && tr.clozeSubmitted[drill.id]);
    const bankByKey = new Map(drill.bank.map((b) => [b.key, b]));
    const usedKeys = new Set(Object.values(userAns).filter(Boolean));

    const blankNums = Object.keys(drill.answers).map(Number).sort((a, b) => a - b);
    const score = submitted ? blankNums.filter((n) => userAns[n] === drill.answers[String(n)].key).length : 0;

    const chips = rd.bankedClozeDrills
      .map((d) => {
        const sub = Boolean(tr.clozeSubmitted?.[d.id]);
        const u = tr.clozeAnswers?.[d.id] || {};
        const sc = sub ? Object.keys(d.answers).filter((k) => u[k] === d.answers[k].key).length : 0;
        return `
          <button class="tr-task-chip ${d.id === drill.id ? "active" : ""}" data-select-cloze="${esc(d.id)}">
            <span class="ttc-badge">${esc(d.badge.split("·")[0].trim())}</span>
            <span class="ttc-title">${esc(d.title)}</span>
            ${sub ? `<span class="ttc-meta ok">✓ ${sc}/10</span>` : ""}
          </button>`;
      })
      .join("");

    const passageHtml = drill.segments
      .map((seg) => {
        if (typeof seg === "string") return esc(seg).replace(/\n\n/g, "</p><p>");
        const bNum = seg.blank;
        const chosenKey = userAns[bNum] || "";
        const chosenObj = chosenKey ? bankByKey.get(chosenKey) : null;
        const ansKey = drill.answers[String(bNum)].key;
        const ansObj = bankByKey.get(ansKey);
        const isActive = !submitted && tState.activeClozeBlank === bNum;
        let cls = "cloze-blank";
        if (isActive) cls += " active";
        if (chosenObj && !submitted) cls += " filled";
        if (submitted) cls += chosenKey === ansKey ? " correct" : " wrong";

        const inner = chosenObj
          ? `<span class="cb-num">${bNum}</span> ${chosenKey}. ${esc(chosenObj.word)}`
          : `<span class="cb-num">${bNum}</span> ______`;
        const correction =
          submitted && chosenKey !== ansKey
            ? `<span class="cb-fix">→ ${ansKey}. ${esc(ansObj?.word || "")}</span>`
            : "";

        return `<button class="${cls}" data-cloze-blank="${bNum}" title="${submitted ? "查看下方解析" : "点击选中空位，再点击右侧单词填入"}">${inner}</button>${correction}`;
      })
      .join("");

    host.innerHTML = `
      <div class="tr-task-strip">${chips}</div>
      <div class="tr-split-2 cloze-split">
        <div class="tr-col">
          <div class="tr-card">
            <div class="tr-card-head">
              <div>
                <span class="tr-tag red">${esc(drill.badge)}</span>
                <h3 class="tr-title" style="margin-top:6px;">${esc(drill.title)}</h3>
              </div>
              ${submitted ? `<span class="tr-score-badge">正确 ${score} / 10</span>` : `<span class="tr-hint">当前选中：<strong>第 ${tState.activeClozeBlank} 空</strong></span>`}
            </div>
            <div class="tr-cloze-passage"><p>${passageHtml}</p></div>
            <div class="tr-submit-bar">
              ${
                submitted
                  ? `<button class="btn-amber" data-cloze-retry="${esc(drill.id)}">🔄 清空重做本篇</button>`
                  : `<button class="btn-primary" data-cloze-submit="${esc(drill.id)}">✅ 提交核对 (${Object.keys(userAns).length}/10 已填)</button>
                     <button class="pill-btn" data-cloze-clear-cur="${esc(drill.id)}">清除当前空</button>`
              }
            </div>
          </div>

          ${
            submitted
              ? `<div class="tr-card" style="margin-top:14px;">
                  <h3 class="tr-title" style="margin-bottom:10px;">🔎 10 空逐题词性与逻辑解析</h3>
                  <div class="tr-cloze-exp-list">
                    ${blankNums
                      .map((n) => {
                        const ans = drill.answers[String(n)];
                        const wObj = bankByKey.get(ans.key);
                        const ok = userAns[n] === ans.key;
                        return `
                          <div class="tr-ce-item ${ok ? "ok" : "err"}">
                            <strong>[${n}] ${ans.key}) ${esc(wObj?.word || "")}</strong>
                            <span class="tr-tag soft">${esc(wObj?.pos || "")}</span>
                            <span>${esc(ans.explain)}</span>
                          </div>`;
                      })
                      .join("")}
                  </div>
                  <div class="tr-outline-box" style="margin-top:12px;">
                    <div class="tr-sub-label">📖 全文参考译文</div>
                    <p style="margin:6px 0 0;font-size:13.5px;line-height:1.65;">${esc(drill.translation)}</p>
                  </div>
                </div>`
              : ""
          }
        </div>

        <div class="tr-col">
          <div class="tr-card tr-sticky-bank">
            <div class="tr-card-head">
              <div class="tr-sub-label">📦 15 词备选词库（点击填入第 ${tState.activeClozeBlank} 空）</div>
              <button class="mini-pill ${tState.clozeShowPos ? "active" : ""}" data-toggle-cloze-pos="1">🏷️ ${tState.clozeShowPos ? "隐藏词性" : "显示词性提示"}</button>
            </div>
            <div class="tr-bank-grid">
              ${drill.bank
                .map((b) => {
                  const used = usedKeys.has(b.key);
                  return `
                    <div class="tr-bank-chip ${used ? "used" : ""}">
                      <button class="tr-bank-pick" data-cloze-word="${esc(drill.id)}:${esc(b.key)}" ${submitted ? "disabled" : ""}>
                        <span class="tr-bk-let">${esc(b.key)}</span>
                        <span class="tr-bk-word">${esc(b.word)}</span>
                        ${tState.clozeShowPos ? `<span class="tr-bk-pos">${esc(b.pos)}</span>` : ""}
                        ${submitted ? `<span class="tr-bk-cn">${esc(b.cn)}</span>` : ""}
                      </button>
                      <button class="tr-kw-spk" data-speak-word="${esc(b.word)}" title="朗读 ${esc(b.word)}">🔊</button>
                    </div>`;
                })
                .join("")}
            </div>
          </div>
        </div>
      </div>
    `;
  }

  function renderReadingSynonymsPane(host, rd) {
    const tr = getTr();
    const doneCnt = rd.synonymPairs.filter((s) => tr.masteredSynonyms?.[s.id]).length;

    host.innerHTML = `
      <div class="tr-toolbar-card">
        <div class="tr-sub-label">🔁 2023–2024 真题核心同义替换库（阅读 + 听力高频提分密码）</div>
        <div class="tr-btn-row">
          <span class="tr-progress-pill">已掌握 <strong>${doneCnt}</strong> / ${rd.synonymPairs.length}</span>
          <button class="pill-btn ${tState.synonymMask ? "active" : ""}" data-toggle-syn-mask="1">🙈 遮住正确选项改写</button>
        </div>
      </div>

      <div class="tr-syn-grid ${tState.synonymMask ? "mask-opt" : ""}">
        ${rd.synonymPairs
          .map((sp) => {
            const ok = Boolean(tr.masteredSynonyms?.[sp.id]);
            return `
              <div class="tr-syn-card ${ok ? "done" : ""}">
                <div class="tr-pc-top">
                  <span class="tr-tag soft">${esc(sp.source)}</span>
                  <button class="ebb-check ${ok ? "checked" : ""}" data-toggle-syn-done="${esc(sp.id)}">${ok ? "✓ 已掌握" : "○ 打卡"}</button>
                </div>
                <div class="tr-syn-row">
                  <div class="tr-syn-side">
                    <small>原文表达</small>
                    <button class="tr-syn-spk" data-speak-sent="${esc(sp.original)}">${esc(sp.original)} 🔊</button>
                  </div>
                  <span class="tr-syn-arrow">⇄</span>
                  <div class="tr-syn-side right">
                    <small>正确选项同义替换</small>
                    <button class="tr-syn-spk opt-val" data-speak-sent="${esc(sp.option)}">${esc(sp.option)} 🔊</button>
                  </div>
                </div>
                <div class="tr-syn-cn">${esc(sp.cn)}</div>
              </div>`;
          })
          .join("")}
      </div>
    `;
  }

  function renderReadingStrategyPane(host, rd) {
    host.innerHTML = `
      <h3 class="tr-section-h">⏱️ 40 分钟阅读考场黄金做题顺序（先高分、后低分）</h3>
      <div class="tr-grid-3" style="margin-bottom:16px;">
        ${rd.timeStrategy
          .map(
            (st) => `
            <div class="tr-card">
              <div class="tr-card-head">
                <span class="tr-tag red">${esc(st.time)}</span>
                <span class="tr-tag blue">${esc(st.weight)}</span>
              </div>
              <h4 style="margin:8px 0;">${esc(st.order)}</h4>
              <ul class="tr-bullet-list">${st.tips.map((t) => `<li>${esc(t)}</li>`).join("")}</ul>
            </div>`
          )
          .join("")}
      </div>

      <h3 class="tr-section-h">🏷️ 选词填空：四大词性后缀与空格位置速判表</h3>
      <div class="tr-card">
        <table class="blueprint-table">
          <thead>
            <tr>
              <th style="width:120px;">词性</th>
              <th style="width:34%;">高频识别后缀</th>
              <th>空格位置语法秒判规律</th>
            </tr>
          </thead>
          <tbody>
            ${rd.posCheatSheet
              .map(
                (r) => `
                <tr>
                  <td><strong>${esc(r.pos)}</strong></td>
                  <td><code>${esc(r.suffix)}</code></td>
                  <td>${esc(r.slot)}</td>
                </tr>`
              )
              .join("")}
          </tbody>
        </table>
      </div>
    `;
  }

  // ==================== TIMERS ====================
  function toggleTimer(kind) {
    const map = {
      writing: { sec: "writingTimerSec", run: "writingTimerRunning", h: "writingTimerHandle", el: "writingTimerDisplay" },
      trans: { sec: "transTimerSec", run: "transTimerRunning", h: "transTimerHandle", el: "transTimerDisplay" },
      reading: { sec: "readingTimerSec", run: "readingTimerRunning", h: "readingTimerHandle", el: "readingTimerDisplay" },
    }[kind];
    if (!map) return;

    if (tState[map.run]) {
      clearInterval(tState[map.h]);
      tState[map.h] = null;
      tState[map.run] = false;
    } else {
      tState[map.run] = true;
      tState[map.h] = setInterval(() => {
        if (tState[map.sec] > 0) {
          tState[map.sec] -= 1;
          const d = $(map.el);
          if (d) d.textContent = fmtMMSS(tState[map.sec]);
        } else {
          clearInterval(tState[map.h]);
          tState[map.h] = null;
          tState[map.run] = false;
          bridge.showToast("⏰ 限时倒计时结束！请检查卷面并保存进度");
        }
      }, 1000);
    }
    if (kind === "writing" || kind === "trans") renderWritingWorkspace();
    else renderReadingWorkspace();
  }

  function resetTimer(kind) {
    const defs = { writing: 25 * 60, trans: 25 * 60, reading: 9 * 60 };
    const map = {
      writing: { sec: "writingTimerSec", run: "writingTimerRunning", h: "writingTimerHandle" },
      trans: { sec: "transTimerSec", run: "transTimerRunning", h: "transTimerHandle" },
      reading: { sec: "readingTimerSec", run: "readingTimerRunning", h: "readingTimerHandle" },
    }[kind];
    if (!map) return;
    if (tState[map.h]) clearInterval(tState[map.h]);
    tState[map.h] = null;
    tState[map.run] = false;
    tState[map.sec] = defs[kind];
    if (kind === "writing" || kind === "trans") renderWritingWorkspace();
    else renderReadingWorkspace();
  }

  // ==================== LONG TEXT / MODEL ESSAY AUDIO ====================
  async function playLongTextSequentially(text) {
    stopTrainingPlayback();
    const runId = ++tState.essayPlayRunId;
    const sents = splitSentences(text);
    const voice = bridge.getSettings().voice || "en-US-AndrewNeural";
    const acc = voice.startsWith("en-GB") ? "uk" : "us";
    for (let i = 0; i < sents.length; i++) {
      if (runId !== tState.essayPlayRunId) return;
      const next = sents.slice(i + 1, i + 3).map((t) => ({ text: t, voice }));
      if (next.length) bridge.prefetchSentences(next);
      const ok = await bridge.playSentence(sents[i], { voice, accent: acc });
      if (!ok || runId !== tState.essayPlayRunId) return;
    }
  }

  async function playModelEssay(prompt) {
    stopTrainingPlayback();
    tState.showWritingModel = true;
    renderWritingWorkspace();
    const runId = ++tState.essayPlayRunId;
    const voice = bridge.getSettings().voice || "en-US-AndrewNeural";
    const acc = voice.startsWith("en-GB") ? "uk" : "us";
    for (let pi = 0; pi < prompt.modelParagraphs.length; pi++) {
      if (runId !== tState.essayPlayRunId) return;
      tState.essayPlayingPara = pi;
      renderWritingWorkspace();
      const sents = splitSentences(prompt.modelParagraphs[pi].en);
      for (let si = 0; si < sents.length; si++) {
        if (runId !== tState.essayPlayRunId) return;
        const ok = await bridge.playSentence(sents[si], { voice, accent: acc });
        if (!ok || runId !== tState.essayPlayRunId) return;
      }
    }
    if (runId === tState.essayPlayRunId) {
      tState.essayPlayingPara = -1;
      renderWritingWorkspace();
    }
  }

  // ==================== GLOBAL EVENT DELEGATION ====================
  function bindTrainingEvents() {
    document.addEventListener("click", (e) => {
      if (
        !e.target.closest(
          "#writingWorkspace, #listeningWorkspace, #readingWorkspace, #writingSidebarPanel, #listeningSidebarPanel, #readingSidebarPanel"
        )
      ) {
        return;
      }

      // Sidebar module sub-nav
      const navBtn = e.target.closest("[data-tr-nav]");
      if (navBtn) {
        const [mod, sub] = navBtn.dataset.trNav.split(":");
        openSubTab(mod, sub);
        return;
      }

      // Open original book summary mindmaps
      const mapBtn = e.target.closest("[data-open-map]");
      if (mapBtn && tState.data) {
        const k = mapBtn.dataset.openMap;
        const mapCfg = {
          writing: { title: "《就这样过英语六级》写作篇总结思维导图（原书 P.61）", src: tState.data.writingTranslation.writingMap },
          translation: { title: "《就这样过英语六级》翻译篇总结思维导图（原书 P.67）", src: tState.data.writingTranslation.translationMap },
          listening: { title: "《就这样过英语六级》听力理解总结思维导图（原书 P.110）", src: tState.data.listening.listeningMap },
          reading: { title: "《就这样过英语六级》阅读理解总结思维导图（原书 P.232）", src: tState.data.reading.readingMap },
        }[k];
        if (mapCfg) bridge.openImageModal(mapCfg.title, mapCfg.src);
        return;
      }

      if (e.target.closest(".tr-toggle-sb")) {
        bridge.toggleSidebar();
        return;
      }
      if (e.target.closest(".tr-save-now")) {
        bridge.saveProgressNow({ showToast: true });
        return;
      }
      if (e.target.closest(".tr-back-study")) {
        stopTrainingPlayback();
        bridge.backToStudy();
        return;
      }

      // Audio quick triggers
      const spkWord = e.target.closest("[data-speak-word]");
      if (spkWord) {
        bridge.playWord(spkWord.dataset.speakWord);
        return;
      }
      const spkAcc = e.target.closest("[data-speak-acc]");
      if (spkAcc) {
        const acc = spkAcc.dataset.speakAcc;
        const text = spkAcc.dataset.speakText;
        const voice = acc === "uk" ? "en-GB-RyanNeural" : "en-US-AndrewNeural";
        if (/\s/.test(text)) bridge.playSentence(text, { accent: acc, voice });
        else bridge.playWord(text, { accent: acc, voice });
        return;
      }
      const spkSent = e.target.closest("[data-speak-sent]");
      if (spkSent) {
        const txt = spkSent.dataset.speakSent;
        if (txt.length > 220) playLongTextSequentially(txt);
        else bridge.playSentence(txt);
        return;
      }
      const playLong = e.target.closest("[data-play-long-text]");
      if (playLong) {
        playLongTextSequentially(playLong.dataset.playLongText);
        return;
      }

      // Timers
      const tTog = e.target.closest("[data-timer-toggle]");
      if (tTog) {
        toggleTimer(tTog.dataset.timerToggle);
        return;
      }
      const tRes = e.target.closest("[data-timer-reset]");
      if (tRes) {
        resetTimer(tRes.dataset.timerReset);
        return;
      }

      // ---------- WRITING & TRANSLATION ----------
      const wSub = e.target.closest("[data-wsub]");
      if (wSub) {
        stopTrainingPlayback();
        tState.writingSub = wSub.dataset.wsub;
        renderWritingWorkspace();
        return;
      }
      const selPrompt = e.target.closest("[data-select-prompt]");
      if (selPrompt) {
        stopTrainingPlayback();
        tState.activePromptId = selPrompt.dataset.selectPrompt;
        tState.showWritingModel = false;
        renderWritingWorkspace();
        return;
      }
      const insEssay = e.target.closest("[data-insert-essay]");
      if (insEssay) {
        insertAtCursor($("essayDraftInput"), insEssay.dataset.insertEssay);
        bridge.showToast("✓ 已插入到写作草稿本");
        return;
      }
      const applyTpl = e.target.closest("[data-apply-tpl]");
      if (applyTpl && tState.data) {
        const tpl = tState.data.writingTranslation.templates.find((x) => x.id === applyTpl.dataset.applyTpl);
        if (tpl) {
          insertAtCursor($("essayDraftInput"), tpl.skeleton);
          bridge.showToast(`✓ 已填入「${tpl.name}」骨架`);
        }
        return;
      }
      const applyTplGoto = e.target.closest("[data-apply-tpl-goto]");
      if (applyTplGoto && tState.data) {
        const tpl = tState.data.writingTranslation.templates.find((x) => x.id === applyTplGoto.dataset.applyTplGoto);
        const pid = tState.activePromptId || tState.data.writingTranslation.writingPrompts[0].id;
        if (tpl) {
          bridge.updateTrainingProgress((tr) => {
            const cur = tr.writingDrafts[pid] || "";
            tr.writingDrafts[pid] = cur ? `${cur}\n\n${tpl.skeleton}` : tpl.skeleton;
          });
          tState.writingSub = "essay";
          renderWritingWorkspace();
          bridge.showToast(`✓ 已将「${tpl.name}」套入写作沙盒`);
        }
        return;
      }
      const sendBox = e.target.closest("[data-send-to-sandbox]");
      if (sendBox && tState.data) {
        const pid = tState.activePromptId || tState.data.writingTranslation.writingPrompts[0].id;
        const snippet = sendBox.dataset.sendToSandbox;
        bridge.updateTrainingProgress((tr) => {
          const cur = tr.writingDrafts[pid] || "";
          tr.writingDrafts[pid] = cur ? `${cur}\n${snippet}` : snippet;
        });
        bridge.showToast("✓ 已插入当前写作沙盒（切回「写作实战沙盒」即可继续编辑）");
        return;
      }
      if (e.target.closest("[data-toggle-writing-model]")) {
        tState.showWritingModel = !tState.showWritingModel;
        renderWritingWorkspace();
        return;
      }
      if (e.target.closest("[data-play-model-essay]") && tState.data) {
        const pr = tState.data.writingTranslation.writingPrompts.find((p) => p.id === tState.activePromptId);
        if (pr) playModelEssay(pr);
        return;
      }
      const clrEssay = e.target.closest("[data-clear-essay]");
      if (clrEssay) {
        const pid = clrEssay.dataset.clearEssay;
        bridge.updateTrainingProgress((tr) => {
          delete tr.writingDrafts[pid];
        });
        renderWritingWorkspace();
        bridge.showToast("已清空当前作文草稿");
        return;
      }

      // Translation actions
      const selTrans = e.target.closest("[data-select-trans]");
      if (selTrans) {
        stopTrainingPlayback();
        tState.activeTransId = selTrans.dataset.selectTrans;
        tState.showTransRef = false;
        renderWritingWorkspace();
        return;
      }
      const insTrans = e.target.closest("[data-insert-trans]");
      if (insTrans) {
        insertAtCursor($("transDraftInput"), insTrans.dataset.insertTrans);
        return;
      }
      if (e.target.closest("[data-toggle-trans-hints]")) {
        tState.showTransHints = !tState.showTransHints;
        renderWritingWorkspace();
        return;
      }
      if (e.target.closest("[data-toggle-trans-ref]")) {
        tState.showTransRef = !tState.showTransRef;
        renderWritingWorkspace();
        return;
      }
      const refMode = e.target.closest("[data-trans-ref-mode]");
      if (refMode) {
        tState.transRefMode = refMode.dataset.transRefMode;
        tState.showTransRef = true;
        renderWritingWorkspace();
        return;
      }
      const clrTrans = e.target.closest("[data-clear-trans]");
      if (clrTrans) {
        const tid = clrTrans.dataset.clearTrans;
        bridge.updateTrainingProgress((tr) => {
          delete tr.translationDrafts[tid];
        });
        renderWritingWorkspace();
        bridge.showToast("已清空当前翻译草稿");
        return;
      }

      // Phrases
      const pCat = e.target.closest("[data-phrase-cat]");
      if (pCat) {
        tState.phraseCat = pCat.dataset.phraseCat;
        renderWritingWorkspace();
        return;
      }
      if (e.target.closest("[data-toggle-phrase-mask]")) {
        tState.phraseMask = !tState.phraseMask;
        renderWritingWorkspace();
        return;
      }
      const pDone = e.target.closest("[data-toggle-phrase-done]");
      if (pDone) {
        const pid = pDone.dataset.togglePhraseDone;
        bridge.updateTrainingProgress((tr) => {
          if (tr.masteredPhrases[pid]) delete tr.masteredPhrases[pid];
          else tr.masteredPhrases[pid] = true;
        });
        renderWritingWorkspace();
        return;
      }

      // ---------- LISTENING ----------
      const lSub = e.target.closest("[data-lsub]");
      if (lSub) {
        stopTrainingPlayback();
        tState.listeningSub = lSub.dataset.lsub;
        renderListeningWorkspace();
        return;
      }
      const selListen = e.target.closest("[data-select-listen]");
      if (selListen) {
        stopTrainingPlayback();
        tState.activeListenId = selListen.dataset.selectListen;
        tState.listenLineIdx = 0;
        tState.listenShowTranscript = false;
        renderListeningWorkspace();
        return;
      }
      if (e.target.closest("[data-listen-play]")) {
        if (tState.listenPlaying) stopTrainingPlayback();
        else playListeningFrom(tState.listenLineIdx);
        return;
      }
      const lStep = e.target.closest("[data-listen-step]");
      if (lStep && tState.data) {
        const drill = tState.data.listening.drills.find((d) => d.id === tState.activeListenId);
        if (drill) {
          const next = Math.max(0, Math.min(drill.script.length - 1, tState.listenLineIdx + Number(lStep.dataset.listenStep)));
          playListeningFrom(next);
        }
        return;
      }
      if (e.target.closest("[data-listen-restart]")) {
        playListeningFrom(0);
        return;
      }
      if (e.target.closest("[data-toggle-transcript]")) {
        tState.listenShowTranscript = !tState.listenShowTranscript;
        renderListeningWorkspace();
        return;
      }
      const lJump = e.target.closest("[data-listen-jump]");
      if (lJump) {
        const idx = Number(lJump.dataset.listenJump);
        const drill = tState.data?.listening?.drills.find((d) => d.id === tState.activeListenId);
        if (drill && drill.script[idx]) {
          stopTrainingPlayback();
          tState.listenLineIdx = idx;
          updateListeningPlayerUI();
          const line = drill.script[idx];
          const acc = line.voice && line.voice.startsWith("en-GB") ? "uk" : "us";
          bridge.playSentence(line.en, { voice: line.voice, accent: acc, rate: tState.listenRate });
        }
        return;
      }
      const lPick = e.target.closest("[data-listen-pick]");
      if (lPick) {
        const [did, qNum, oi] = lPick.dataset.listenPick.split(":");
        bridge.updateTrainingProgress((tr) => {
          if (!tr.listeningAnswers[did]) tr.listeningAnswers[did] = {};
          tr.listeningAnswers[did][qNum] = Number(oi);
        });
        renderListeningWorkspace();
        return;
      }
      const lSubBtn = e.target.closest("[data-listen-submit]");
      if (lSubBtn) {
        const did = lSubBtn.dataset.listenSubmit;
        bridge.updateTrainingProgress((tr) => {
          tr.listeningSubmitted[did] = true;
        });
        tState.listenShowTranscript = true;
        renderListeningWorkspace();
        bridge.showToast("✓ 判分完成！金色高亮句子为真题答案句，点击可单句复读");
        return;
      }
      const lRetry = e.target.closest("[data-listen-retry]");
      if (lRetry) {
        const did = lRetry.dataset.listenRetry;
        stopTrainingPlayback();
        bridge.updateTrainingProgress((tr) => {
          delete tr.listeningSubmitted[did];
          delete tr.listeningAnswers[did];
        });
        tState.listenLineIdx = 0;
        tState.listenShowTranscript = false;
        renderListeningWorkspace();
        return;
      }

      // ---------- READING ----------
      const rSub = e.target.closest("[data-rsub]");
      if (rSub) {
        tState.readingSub = rSub.dataset.rsub;
        renderReadingWorkspace();
        return;
      }
      const selCareful = e.target.closest("[data-select-careful]");
      if (selCareful) {
        tState.activeCarefulId = selCareful.dataset.selectCareful;
        tState.highlightParaId = null;
        renderReadingWorkspace();
        return;
      }
      const cPick = e.target.closest("[data-careful-pick]");
      if (cPick) {
        const [did, qNum, oi] = cPick.dataset.carefulPick.split(":");
        bridge.updateTrainingProgress((tr) => {
          if (!tr.carefulAnswers[did]) tr.carefulAnswers[did] = {};
          tr.carefulAnswers[did][qNum] = Number(oi);
        });
        renderReadingWorkspace();
        return;
      }
      const cSub = e.target.closest("[data-careful-submit]");
      if (cSub) {
        const did = cSub.dataset.carefulSubmit;
        bridge.updateTrainingProgress((tr) => {
          tr.carefulSubmitted[did] = true;
        });
        renderReadingWorkspace();
        bridge.showToast("✓ 判分完成！点击解析中的「高亮定位」即可直达原文证据段");
        return;
      }
      const cRetry = e.target.closest("[data-careful-retry]");
      if (cRetry) {
        const did = cRetry.dataset.carefulRetry;
        bridge.updateTrainingProgress((tr) => {
          delete tr.carefulSubmitted[did];
          delete tr.carefulAnswers[did];
        });
        tState.highlightParaId = null;
        renderReadingWorkspace();
        return;
      }
      const hlBtn = e.target.closest("[data-hl-para]");
      if (hlBtn) {
        tState.highlightParaId = hlBtn.dataset.hlPara;
        renderReadingWorkspace();
        const pEl = $(`para_${tState.highlightParaId}`);
        if (pEl) pEl.scrollIntoView({ behavior: "smooth", block: "center" });
        return;
      }

      // Long Reading Matching
      const hlLong = e.target.closest("[data-hl-long]");
      if (hlLong) {
        tState.highlightLongLetter = hlLong.dataset.hlLong;
        renderReadingWorkspace();
        const pEl = $(`lpara_${tState.highlightLongLetter}`);
        if (pEl) pEl.scrollIntoView({ behavior: "smooth", block: "center" });
        return;
      }
      const lSubRead = e.target.closest("[data-long-submit]");
      if (lSubRead) {
        const did = lSubRead.dataset.longSubmit;
        bridge.updateTrainingProgress((tr) => {
          if (!tr.longSubmitted) tr.longSubmitted = {};
          tr.longSubmitted[did] = true;
        });
        renderReadingWorkspace();
        bridge.showToast("✓ 长篇阅读已判分！点击「高亮定位」直达原文段落");
        return;
      }
      const lRetryRead = e.target.closest("[data-long-retry]");
      if (lRetryRead) {
        const did = lRetryRead.dataset.longRetry;
        bridge.updateTrainingProgress((tr) => {
          if (tr.longSubmitted) delete tr.longSubmitted[did];
          if (tr.longAnswers) delete tr.longAnswers[did];
        });
        tState.highlightLongLetter = null;
        renderReadingWorkspace();
        return;
      }

      // Banked Cloze
      const selCloze = e.target.closest("[data-select-cloze]");
      if (selCloze) {
        tState.activeClozeId = selCloze.dataset.selectCloze;
        tState.activeClozeBlank = 26;
        renderReadingWorkspace();
        return;
      }
      const cbBtn = e.target.closest("[data-cloze-blank]");
      if (cbBtn) {
        tState.activeClozeBlank = Number(cbBtn.dataset.clozeBlank);
        renderReadingWorkspace();
        return;
      }
      const cwBtn = e.target.closest("[data-cloze-word]");
      if (cwBtn && tState.data) {
        const [did, key] = cwBtn.dataset.clozeWord.split(":");
        const drill = tState.data.reading.bankedClozeDrills.find((d) => d.id === did);
        bridge.updateTrainingProgress((tr) => {
          if (!tr.clozeAnswers[did]) tr.clozeAnswers[did] = {};
          // Remove key if previously assigned to another blank
          for (const [k, v] of Object.entries(tr.clozeAnswers[did])) {
            if (v === key) delete tr.clozeAnswers[did][k];
          }
          tr.clozeAnswers[did][tState.activeClozeBlank] = key;
        });
        // Auto-advance to next empty blank
        if (drill) {
          const ua = getTr().clozeAnswers[did] || {};
          const nums = Object.keys(drill.answers).map(Number).sort((a, b) => a - b);
          const nextEmpty = nums.find((n) => n > tState.activeClozeBlank && !ua[n]) || nums.find((n) => !ua[n]);
          if (nextEmpty) tState.activeClozeBlank = nextEmpty;
        }
        renderReadingWorkspace();
        return;
      }
      const clrCur = e.target.closest("[data-cloze-clear-cur]");
      if (clrCur) {
        const did = clrCur.dataset.clozeClearCur;
        bridge.updateTrainingProgress((tr) => {
          if (tr.clozeAnswers[did]) delete tr.clozeAnswers[did][tState.activeClozeBlank];
        });
        renderReadingWorkspace();
        return;
      }
      if (e.target.closest("[data-toggle-cloze-pos]")) {
        tState.clozeShowPos = !tState.clozeShowPos;
        renderReadingWorkspace();
        return;
      }
      const clSub = e.target.closest("[data-cloze-submit]");
      if (clSub) {
        const did = clSub.dataset.clozeSubmit;
        bridge.updateTrainingProgress((tr) => {
          tr.clozeSubmitted[did] = true;
        });
        renderReadingWorkspace();
        bridge.showToast("✓ 选词填空已判分！下方已解锁 10 空词性与逻辑详解");
        return;
      }
      const clRetry = e.target.closest("[data-cloze-retry]");
      if (clRetry) {
        const did = clRetry.dataset.clozeRetry;
        bridge.updateTrainingProgress((tr) => {
          delete tr.clozeSubmitted[did];
          delete tr.clozeAnswers[did];
        });
        tState.activeClozeBlank = 26;
        renderReadingWorkspace();
        return;
      }

      // Synonyms
      if (e.target.closest("[data-toggle-syn-mask]")) {
        tState.synonymMask = !tState.synonymMask;
        renderReadingWorkspace();
        return;
      }
      const synDone = e.target.closest("[data-toggle-syn-done]");
      if (synDone) {
        const sid = synDone.dataset.toggleSynDone;
        bridge.updateTrainingProgress((tr) => {
          if (tr.masteredSynonyms[sid]) delete tr.masteredSynonyms[sid];
          else tr.masteredSynonyms[sid] = true;
        });
        renderReadingWorkspace();
        return;
      }
    });

    // Live textarea autosave & word counter updates
    document.addEventListener("input", (e) => {
      if (e.target.id === "essayDraftInput" && tState.activePromptId) {
        const val = e.target.value;
        bridge.updateTrainingProgress((tr) => {
          tr.writingDrafts[tState.activePromptId] = val;
        });
        const wc = countEnglishWords(val);
        const meter = $("essayWordCounter");
        if (meter) {
          meter.className = "tr-word-meter " + (wc === 0 ? "" : wc >= 150 && wc <= 200 ? "ok" : wc >= 120 && wc <= 220 ? "warn" : "low");
          meter.innerHTML = `<strong>${wc}</strong> 词 <small>(六级要求 150–200 词)</small>`;
        }
      } else if (e.target.id === "transDraftInput" && tState.activeTransId) {
        const val = e.target.value;
        bridge.updateTrainingProgress((tr) => {
          tr.translationDrafts[tState.activeTransId] = val;
        });
        const wc = countEnglishWords(val);
        const meter = $("transWordCounter");
        if (meter) meter.innerHTML = `<strong>${wc}</strong> 词`;
      }
    });

    // Checkbox & Select events
    document.addEventListener("change", (e) => {
      const ck = e.target.closest("[data-writing-check]");
      if (ck) {
        const [pid, idx] = ck.dataset.writingCheck.split(":");
        bridge.updateTrainingProgress((tr) => {
          if (!tr.writingChecks[pid]) tr.writingChecks[pid] = {};
          if (ck.checked) tr.writingChecks[pid][idx] = true;
          else delete tr.writingChecks[pid][idx];
        });
        ck.closest(".day-task-item")?.classList.toggle("done", ck.checked);
        return;
      }
      if (e.target.id === "listenRateSelect") {
        tState.listenRate = Number(e.target.value) || 1.0;
        return;
      }
      const longSel = e.target.closest("[data-long-pick]");
      if (longSel) {
        const [did, qNum] = longSel.dataset.longPick.split(":");
        const val = longSel.value;
        bridge.updateTrainingProgress((tr) => {
          if (!tr.longAnswers) tr.longAnswers = {};
          if (!tr.longAnswers[did]) tr.longAnswers[did] = {};
          if (val) tr.longAnswers[did][qNum] = val;
          else delete tr.longAnswers[did][qNum];
        });
        renderReadingWorkspace();
      }
    });
  }

  function selectListeningDrill(drillId) {
    if (!drillId || !tState.data) return;
    if (tState.data.listening.drills.some((d) => d.id === drillId)) {
      stopTrainingPlayback();
      tState.listeningSub = "drills";
      tState.activeListenId = drillId;
      tState.listenLineIdx = 0;
      tState.listenShowTranscript = false;
      renderListeningWorkspace();
    }
  }

  function openSubTab(mod, sub) {
    stopTrainingPlayback();
    if (mod === "writing" && sub) tState.writingSub = sub;
    if (mod === "listening" && sub) tState.listeningSub = sub;
    if (mod === "reading" && sub) tState.readingSub = sub;
    bridge.switchSidebarTab(mod);
  }

  function onViewChange(viewName) {
    if (viewName !== "listening") {
      tState.listenRunId += 1;
      tState.listenPlaying = false;
    }
    if (viewName !== "writing") {
      tState.essayPlayRunId += 1;
      tState.essayPlayingPara = -1;
    }
    if (!tState.loaded) return;
    if (viewName === "writing") renderWritingWorkspace();
    else if (viewName === "listening") renderListeningWorkspace();
    else if (viewName === "reading") renderReadingWorkspace();
  }

  window.WordFlowTraining = {
    onViewChange,
    openSubTab,
    selectListeningDrill,
  };

  async function initTraining() {
    bindTrainingEvents();
    try {
      const resp = await fetch("/training_data.json");
      if (!resp.ok) throw new Error(`HTTP ${resp.status}`);
      tState.data = await resp.json();
      tState.loaded = true;
      bridge.onReady(() => {
        renderSidebars();
        renderWritingWorkspace();
        renderListeningWorkspace();
        renderReadingWorkspace();
      });
    } catch (err) {
      console.error("Failed to load training_data.json:", err);
    }
  }

  initTraining();
})();
