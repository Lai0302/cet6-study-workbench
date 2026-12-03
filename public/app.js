(() => {
  "use strict";

  const STORAGE_KEY = "cet6_wordflow_progress_v1";
  const LAN_SYNC_PREF_KEY = "cet6_lan_sync_pref_v1";

  const DEFAULT_SETTINGS = {
    accent: "us",
    voice: "en-US-AndrewNeural",
    rate: 1.0,
    wordRepeat: 1,
    wordPauseMs: 800,
    autoNextPauseMs: 1800,
    part2AutoNextMs: 300,
    includeDerived: false,
    autoPlay: true,
    playExample: true,
    maskMode: false,
    autoAdvance: false,
    stageWidthMode: "wide", // compact | wide | ultra | full | custom
    stageWidthPx: 1060,
    cardScale: 100,
  };

  const WIDTH_PRESETS = {
    compact: { label: "标准", card: "840px", ws: "1140px", px: 840 },
    wide: { label: "宽屏", card: "1060px", ws: "1420px", px: 1060 },
    ultra: { label: "超宽", card: "1320px", ws: "1680px", px: 1320 },
    full: { label: "铺满", card: "96%", ws: "98%", px: 1560 },
  };
  const WIDTH_ORDER = ["compact", "wide", "ultra", "full"];

  function isAndroidApp() {
    return Boolean(window.AndroidBridge && typeof window.AndroidBridge.isAndroidApp === "function" && window.AndroidBridge.isAndroidApp());
  }

  // Android native speak & LAN sync callback registries
  let _androidSpeakSeq = 1;
  const _androidSpeakWaiters = new Map();
  window.__androidSpeakDone = (reqId, ok) => {
    const fn = _androidSpeakWaiters.get(Number(reqId));
    if (fn) {
      _androidSpeakWaiters.delete(Number(reqId));
      fn(Boolean(ok));
    }
  };

  let _androidNetSeq = 1;
  const _androidDiscoverWaiters = new Map();
  const _androidSyncWaiters = new Map();
  window.__androidDiscoverDone = (reqId, foundJson) => {
    const fn = _androidDiscoverWaiters.get(Number(reqId));
    if (fn) {
      _androidDiscoverWaiters.delete(Number(reqId));
      fn(foundJson || "");
    }
  };
  window.__androidSyncDone = (reqId, ok, payload) => {
    const fn = _androidSyncWaiters.get(Number(reqId));
    if (fn) {
      _androidSyncWaiters.delete(Number(reqId));
      fn({ ok: Boolean(ok), payload: payload || "" });
    }
  };

  function cleanSixDigits(raw) {
    return String(raw || "").replace(/[^0-9]/g, "").slice(0, 6);
  }

  function renderSixDigitTiles(container, code) {
    if (!container) return;
    const d = cleanSixDigits(code);
    const cells = [];
    for (let i = 0; i < 6; i++) {
      if (i === 3) cells.push(`<i class="lan-digit-gap"></i>`);
      const ch = d[i];
      cells.push(`<span class="${ch ? "filled" : "empty"}">${ch || "·"}</span>`);
    }
    container.innerHTML = cells.join("");
  }

  function loadLanSyncPref() {
    try {
      const raw = localStorage.getItem(LAN_SYNC_PREF_KEY);
      if (raw) {
        const p = JSON.parse(raw);
        return {
          url: String(p.url || ""),
          pairCode: cleanSixDigits(p.pairCode || ""),
          wifiName: String(p.wifiName || ""),
          hostName: String(p.hostName || ""),
          autoSync: p.autoSync !== false,
          lastSyncAt: Number(p.lastSyncAt || 0),
        };
      }
    } catch (_) {}
    return { url: "", pairCode: "", wifiName: "", hostName: "", autoSync: true, lastSyncAt: 0 };
  }

  const lanSyncPref = loadLanSyncPref();
  let lanSyncInFlight = false;
  let lastAutoSyncAttemptAt = 0;
  let lastDesktopPollAt = 0;

  const OTA_PREF_KEY = "cet6_wordflow_ota_v1";
  const DEFAULT_OTA_CLOUD_REPO = "Lai0302/cet6-study-workbench";
  const _androidOtaWaiters = new Map();
  let otaLatestRelease = null;

  function loadOtaPref() {
    try {
      const raw = localStorage.getItem(OTA_PREF_KEY);
      if (raw) {
        const p = JSON.parse(raw);
        return {
          mode: p.mode === "cloud" ? "cloud" : "lan",
          cloudUrl: String(p.cloudUrl || "").trim() || DEFAULT_OTA_CLOUD_REPO,
        };
      }
    } catch (_) {}
    return { mode: "lan", cloudUrl: DEFAULT_OTA_CLOUD_REPO };
  }

  const otaPref = loadOtaPref();

  function saveOtaPref() {
    try {
      localStorage.setItem(OTA_PREF_KEY, JSON.stringify(otaPref));
    } catch (_) {}
  }

  window.__androidUpdateCheckDone = (reqId, jsonStr) => {
    const fn = _androidOtaWaiters.get(Number(reqId));
    if (fn) {
      _androidOtaWaiters.delete(Number(reqId));
      fn(jsonStr || "{}");
    }
  };

  window.onAppUpdateProgress = (pct, doneBytes, totalBytes, msg) => {
    const wrap = $("otaProgressWrap");
    const fill = $("otaProgressFill");
    const txt = $("otaProgressText");
    const st = $("otaStatusText");
    const btnCheck = $("btnOtaCheck");
    const btnInstall = $("btnOtaInstall");

    if (Number(pct) < 0) {
      if (wrap) wrap.classList.add("hidden");
      if (btnCheck) btnCheck.disabled = false;
      if (btnInstall) btnInstall.disabled = false;
      if (st) st.textContent = `⚠ ${msg || "更新失败"}`;
      showToast(`⚠ ${msg || "更新失败"}`, true);
      return;
    }

    if (wrap) wrap.classList.remove("hidden");
    const safePct = Math.max(0, Math.min(100, Number(pct) || 0));
    if (fill) fill.style.width = `${safePct}%`;
    const fmtMB = (b) => `${(Number(b || 0) / (1024 * 1024)).toFixed(2)} MB`;
    const sizeInfo = Number(totalBytes) > 0 ? `${fmtMB(doneBytes)} / ${fmtMB(totalBytes)} (${safePct}%)` : `${safePct}%`;
    if (txt) txt.textContent = `${msg || "正在下载"} · ${sizeInfo}`;
    if (st) st.textContent = msg || "正在准备更新...";

    if (safePct >= 100) {
      if (btnCheck) btnCheck.disabled = false;
      if (btnInstall) btnInstall.disabled = false;
    }
  };

  function compareSemver(a, b) {
    const pa = String(a || "0").replace(/^[vV]/, "").split(".").map((n) => parseInt(n, 10) || 0);
    const pb = String(b || "0").replace(/^[vV]/, "").split(".").map((n) => parseInt(n, 10) || 0);
    for (let i = 0; i < Math.max(pa.length, pb.length); i++) {
      const da = pa[i] || 0;
      const db = pb[i] || 0;
      if (da !== db) return da > db ? 1 : -1;
    }
    return 0;
  }

  function isRemoteVersionNewer(curInfo, remoteInfo) {
    if (!remoteInfo || !remoteInfo.available) return false;
    const curCode = Number(curInfo?.versionCode || 0);
    const remCode = Number(remoteInfo?.versionCode || 0);
    if (remCode > 0 && curCode > 0) {
      if (remCode !== curCode) return remCode > curCode;
    }
    return compareSemver(remoteInfo?.versionName, curInfo?.versionName) > 0;
  }

  function getInstalledAppVersion() {
    if (isAndroidApp() && typeof window.AndroidBridge.getAppVersionInfo === "function") {
      try {
        return JSON.parse(window.AndroidBridge.getAppVersionInfo());
      } catch (_) {}
    }
    return { versionCode: 210, versionName: "2.1.0" };
  }

  function androidCheckAppUpdate(sourceUrl) {
    return new Promise((resolve) => {
      if (!isAndroidApp() || typeof window.AndroidBridge.checkAppUpdate !== "function") {
        return resolve({ ok: false, error: "当前环境不支持原生检查更新" });
      }
      const id = ++_androidNetSeq;
      const timer = setTimeout(() => {
        if (_androidOtaWaiters.delete(id)) resolve({ ok: false, error: "检查更新超时，请确认网络连通" });
      }, 12000);
      _androidOtaWaiters.set(id, (jsonStr) => {
        clearTimeout(timer);
        try {
          resolve(JSON.parse(jsonStr));
        } catch (_) {
          resolve({ ok: false, error: "更新信息解析失败" });
        }
      });
      try {
        window.AndroidBridge.checkAppUpdate(String(sourceUrl || ""), id);
      } catch (err) {
        clearTimeout(timer);
        _androidOtaWaiters.delete(id);
        resolve({ ok: false, error: err?.message || "检查失败" });
      }
    });
  }

  function updateOtaUI() {
    const desk = $("otaDesktopBox");
    const mob = $("otaMobileBox");
    const onPhone = isAndroidApp();
    if (desk) desk.classList.toggle("hidden", onPhone);
    if (mob) mob.classList.toggle("hidden", !onPhone);

    if (onPhone) {
      const cur = getInstalledAppVersion();
      const verEl = $("otaCurrentVer");
      if (verEl) verEl.textContent = `v${cur.versionName || "2.1.0"} (${cur.versionCode || 210})`;
      document.querySelectorAll("[data-ota-mode]").forEach((b) => {
        b.classList.toggle("active", b.dataset.otaMode === otaPref.mode);
      });
      const cloudRow = $("otaCloudRow");
      const cloudInp = $("otaCloudUrlInput");
      if (cloudRow) cloudRow.classList.toggle("hidden", otaPref.mode !== "cloud");
      if (cloudInp && document.activeElement !== cloudInp) cloudInp.value = otaPref.cloudUrl || "";
      return;
    }

    if (desk) {
      fetch("/api/app/latest")
        .then((r) => (r.ok ? r.json() : null))
        .then((info) => {
          const verEl = $("otaDesktopVersion");
          const notesEl = $("otaDesktopNotes");
          if (!verEl) return;
          if (!info || !info.available) {
            verEl.textContent = "尚未生成 dist/六级全能备考台-安卓版.apk（请先运行打包脚本）";
            return;
          }
          const mb = (Number(info.apkSize || 0) / (1024 * 1024)).toFixed(2);
          verEl.textContent = `当前分发包：v${info.versionName || "?"} (${info.versionCode || "?"}) · ${mb} MB`;
          if (notesEl) {
            notesEl.textContent = info.releaseNotes
              ? `更新说明：${info.releaseNotes}`
              : "手机连接同一 Wi-Fi 后，点「检查新版本」即可从本电脑一键下载更新。";
          }
        })
        .catch(() => {});
    }
  }

  function saveLanSyncPref() {
    try {
      localStorage.setItem(LAN_SYNC_PREF_KEY, JSON.stringify(lanSyncPref));
    } catch (_) {}
  }

  function androidDiscoverDesktop(pairCode) {
    return new Promise((resolve) => {
      const cleanCode = cleanSixDigits(pairCode);
      if (cleanCode.length !== 6 || !isAndroidApp() || typeof window.AndroidBridge.discoverDesktop !== "function") {
        return resolve(null);
      }
      const id = ++_androidNetSeq;
      const timer = setTimeout(() => {
        if (_androidDiscoverWaiters.delete(id)) resolve(null);
      }, 2200);
      _androidDiscoverWaiters.set(id, (jsonStr) => {
        clearTimeout(timer);
        if (!jsonStr) return resolve(null);
        try {
          resolve(JSON.parse(jsonStr));
        } catch (_) {
          resolve(null);
        }
      });
      try {
        window.AndroidBridge.discoverDesktop(cleanCode, id);
      } catch (_) {
        clearTimeout(timer);
        _androidDiscoverWaiters.delete(id);
        resolve(null);
      }
    });
  }

  function postLanMerge(baseUrl, pairCode, progressObj) {
    const clean = String(baseUrl || "").trim().replace(/\/+$/, "");
    const cleanCode = cleanSixDigits(pairCode);
    if (cleanCode.length !== 6) return Promise.resolve({ ok: false, error: "请输入完整的 6 位数字配对码" });
    if (!clean) return Promise.resolve({ ok: false, error: "未配置电脑地址" });
    const fullBase = /^https?:\/\//i.test(clean) ? clean : `http://${clean}`;
    const bodyStr = JSON.stringify(progressObj);

    if (isAndroidApp() && typeof window.AndroidBridge.syncWithDesktop === "function") {
      return new Promise((resolve) => {
        const id = ++_androidNetSeq;
        const timer = setTimeout(() => {
          if (_androidSyncWaiters.delete(id)) resolve({ ok: false, error: "连接电脑超时" });
        }, 5500);
        _androidSyncWaiters.set(id, ({ ok, payload }) => {
          clearTimeout(timer);
          if (!ok) {
            let errMsg = payload || "连接失败";
            try {
              const j = JSON.parse(payload);
              if (j && j.error) errMsg = j.error;
            } catch (_) {}
            return resolve({ ok: false, error: errMsg });
          }
          try {
            const data = JSON.parse(payload);
            resolve({ ok: Boolean(data && data.ok), data });
          } catch (_) {
            resolve({ ok: false, error: "返回数据格式异常" });
          }
        });
        try {
          window.AndroidBridge.syncWithDesktop(fullBase, cleanCode, bodyStr, id);
        } catch (err) {
          clearTimeout(timer);
          _androidSyncWaiters.delete(id);
          resolve({ ok: false, error: err.message });
        }
      });
    }

    const ctrl = typeof AbortController !== "undefined" ? new AbortController() : null;
    const t = ctrl ? setTimeout(() => ctrl.abort(), 4500) : null;
    return fetch(`${fullBase}/api/sync/merge`, {
      method: "POST",
      headers: { "Content-Type": "application/json", "X-Sync-Pair": cleanCode },
      body: bodyStr,
      signal: ctrl ? ctrl.signal : undefined,
    })
      .then(async (resp) => {
        if (t) clearTimeout(t);
        const data = await resp.json().catch(() => ({}));
        if (!resp.ok) return { ok: false, error: data.error || `HTTP ${resp.status}` };
        return { ok: Boolean(data && data.ok), data };
      })
      .catch((err) => {
        if (t) clearTimeout(t);
        return { ok: false, error: err?.message || "连接电脑失败" };
      });
  }

  function androidSpeakNative(kind, text, accent, rate, session) {
    return new Promise((resolve) => {
      if (session !== playSessionId || !isAndroidApp()) return resolve(false);
      const id = ++_androidSpeakSeq;
      _androidSpeakWaiters.set(id, (ok) => resolve(ok && session === playSessionId));
      try {
        if (kind === "word" && window.AndroidBridge.speakWord) {
          window.AndroidBridge.speakWord(String(text || ""), accent === "uk" ? "uk" : "us", Number(rate) || 1.0, id);
        } else if (window.AndroidBridge.speakText) {
          const lang = kind === "zh" ? "zh-CN" : accent === "uk" ? "en-GB" : "en-US";
          window.AndroidBridge.speakText(String(text || ""), lang, Number(rate) || 1.0, id);
        } else {
          _androidSpeakWaiters.delete(id);
          resolve(false);
        }
      } catch (_) {
        _androidSpeakWaiters.delete(id);
        resolve(false);
      }
    });
  }

  // Exact 1+7 Ebbinghaus cycle from 六级英语核心词 艾宾浩斯抗遗忘打卡.pdf
  const EBB_STAGES = [
    { key: "s0", label: "首次", offsetMs: 0 },
    { key: "s1", label: "5分", offsetMs: 5 * 60 * 1000 },
    { key: "s2", label: "30分", offsetMs: 30 * 60 * 1000 },
    { key: "s3", label: "12时", offsetMs: 12 * 3600 * 1000 },
    { key: "s4", label: "1天", offsetMs: 24 * 3600 * 1000 },
    { key: "s5", label: "2天", offsetMs: 2 * 24 * 3600 * 1000 },
    { key: "s6", label: "4天", offsetMs: 4 * 24 * 3600 * 1000 },
    { key: "s7", label: "7天", offsetMs: 7 * 24 * 3600 * 1000 },
  ];

  // Exam Target: 2026-12-12 15:00 (CET-6 Afternoon)
  const EXAM_TARGET_ISO = "2026-12-12T15:00:00+08:00";

  const SPRINT_PHASES = [
    {
      title: "第一阶段 · 核心词群闪电歼灭期（Day 1 – Day 5）",
      desc: "每天攻克 2 个核心 Unit（约 430 词），当晚完成艾宾浩斯 5分/30分/12时 短期复盘；同步拿下写译与听力技巧。",
      days: [
        {
          day: 1, date: "2026-11-27", label: "11月27日 · 周五",
          tasks: [
            { id: "d1_1", text: "跟读刷完 Part 1 · Unit 1 + Unit 2 核心词（共 357 词）" },
            { id: "d1_2", text: "睡前进入「抗遗忘打卡」清空今日 5分 / 30分 到期词" },
            { id: "d1_3", text: "看《就这样过英语六级》写作篇：写作题型与满分句型" },
          ],
          jumps: [{ label: "▶ Unit 1", unit: 1 }, { label: "✍️ 满分句型", action: "writing:golden" }, { label: "🩺 自我测评卷", action: "exam:self_eval_1" }],
        },
        {
          day: 2, date: "2026-11-28", label: "11月28日 · 周六",
          tasks: [
            { id: "d2_1", text: "先一键清空 U1–U2 12小时 / 1天 到期复习词" },
            { id: "d2_2", text: "跟读刷完 Part 1 · Unit 3 + Unit 4 核心词（共 409 词）" },
            { id: "d2_3", text: "学习《就这样过英语六级》写作论证方式与议论文模板" },
          ],
          jumps: [{ label: "⏰ 刷到期词", action: "due" }, { label: "▶ Unit 3", unit: 3 }, { label: "✍️ 写作沙盒", action: "writing:essay" }],
        },
        {
          day: 3, date: "2026-11-29", label: "11月29日 · 周日",
          tasks: [
            { id: "d3_1", text: "一键清空 U1–U2(2天) + U3–U4(1天) 到期词" },
            { id: "d3_2", text: "跟读刷完 Part 1 · Unit 5 + Unit 6 核心词（共 437 词）" },
            { id: "d3_3", text: "看《就这样过英语六级》翻译篇：英汉差异与翻译步骤" },
          ],
          jumps: [{ label: "⏰ 刷到期词", action: "due" }, { label: "▶ Unit 5", unit: 5 }, { label: "🔄 翻译实战", action: "writing:translation" }],
        },
        {
          day: 4, date: "2026-11-30", label: "11月30日 · 周一",
          tasks: [
            { id: "d4_1", text: "一键清空 U3–U4(2天) + U5–U6(1天) 到期词" },
            { id: "d4_2", text: "跟读刷完 Part 1 · Unit 7 + Unit 8 核心词（共 449 词）" },
            { id: "d4_3", text: "看《就这样过英语六级》听力篇：长对话 + 听力篇章破解" },
          ],
          jumps: [{ label: "⏰ 刷到期词", action: "due" }, { label: "▶ Unit 7", unit: 7 }, { label: "🎧 听力盲听", action: "listening:drills" }],
        },
        {
          day: 5, date: "2026-12-01", label: "12月1日 · 周二",
          tasks: [
            { id: "d5_1", text: "一键清空 U1–U2(4天) + U5–U6(2天) + U7–U8(1天) 到期词" },
            { id: "d5_2", text: "跟读刷完 Part 1 · Unit 9 + Unit 10（全书核心词一轮通关！）" },
            { id: "d5_3", text: "攻克听力高分大头：讲话/报道/讲座 (占20%) 技巧" },
          ],
          jumps: [{ label: "⏰ 刷到期词", action: "due" }, { label: "▶ Unit 9", unit: 9 }, { label: "🎧 听力攻略", action: "listening:strategy" }],
        },
      ],
    },
    {
      title: "第二阶段 · 基础词扫雷 + 阅读突破 + 抗遗忘滚雪球（Day 6 – Day 10）",
      desc: "Part 2 无例句极速扫雷（每天 1 个 Unit 只筛生词）；核心词进入 4天 / 7天 长期抗遗忘；每天 15:00 开始限时真题实战！",
      days: [
        {
          day: 6, date: "2026-12-02", label: "12月2日 · 周三",
          tasks: [
            { id: "d6_1", text: "清空艾宾浩斯到期词（U3–4 4天 / U7–8 2天 / U9–10 1天）" },
            { id: "d6_2", text: "极速扫雷 Part 2 · Unit 11 基础词（开启自动连播 0.3s 筛生词）" },
            { id: "d6_3", text: "看《就这样过英语六级》阅读篇：仔细阅读 (占20%) 解题大招" },
          ],
          jumps: [{ label: "⏰ 刷到期词", action: "due" }, { label: "⚡ Unit 11", unit: 11 }, { label: "📖 仔细阅读", action: "reading:careful" }],
        },
        {
          day: 7, date: "2026-12-03", label: "12月3日 · 周四",
          tasks: [
            { id: "d7_1", text: "清空艾宾浩斯到期词（U5–6 4天 / U9–10 2天）" },
            { id: "d7_2", text: "极速扫雷 Part 2 · Unit 12 基础词" },
            { id: "d7_3", text: "突破长篇阅读匹配 (10%) + 选词填空词性秒杀 (5%)" },
          ],
          jumps: [{ label: "⏰ 刷到期词", action: "due" }, { label: "⚡ Unit 12", unit: 12 }, { label: "🔍 长篇匹配", action: "reading:long" }, { label: "🧩 选词填空", action: "reading:cloze" }],
        },
        {
          day: 8, date: "2026-12-04", label: "12月4日 · 周五",
          tasks: [
            { id: "d8_1", text: "清空到期词：U1–U2 达成 7天 终极抗遗忘通关！" },
            { id: "d8_2", text: "极速扫雷 Part 2 · Unit 13 基础词" },
            { id: "d8_3", text: "15:00 严格限时做第 1 套完整六级真题并逐题复盘" },
          ],
          jumps: [{ label: "⚡ Unit 13", unit: 13 }, { label: "📝 2024.06 第1套", action: "exam:2024_06_s1" }],
        },
        {
          day: 9, date: "2026-12-05", label: "12月5日 · 周六",
          tasks: [
            { id: "d9_1", text: "清空到期词：U3–U4 7天通关 + U9–10 4天复习" },
            { id: "d9_2", text: "极速扫雷 Part 2 · Unit 14（全书 7,614 词扫描完成！）" },
            { id: "d9_3", text: "15:00 限时第 2 套真题 + 精读真题生词" },
          ],
          jumps: [{ label: "⚡ Unit 14", unit: 14 }, { label: "📝 2024.12 第1套", action: "exam:2024_12_s1" }],
        },
        {
          day: 10, date: "2026-12-06", label: "12月6日 · 周日",
          tasks: [
            { id: "d10_1", text: "清空到期词：U5–U6 7天通关" },
            { id: "d10_2", text: "开启「遮罩自测模式 (M)」清空全局「模糊错词本」第一轮" },
            { id: "d10_3", text: "15:00 限时第 3 套真题，重点复盘听力与仔细阅读失分点" },
          ],
          jumps: [{ label: "🔥 模糊错词本", action: "fuzzy" }, { label: "📝 2025.06 第1套", action: "exam:2025_06_s1" }],
        },
      ],
    },
    {
      title: "第三阶段 · 全真仿真模考 + 写译背诵 + 决战考场（Day 11 – 12.12）",
      desc: "每天下午 15:00 仿真生物钟，打通全书 1+7 闭环，死磕错词本与《武林秘籍》《专项预测》写译！",
      days: [
        {
          day: 11, date: "2026-12-07", label: "12月7日 · 周一",
          tasks: [
            { id: "d11_1", text: "清空到期词：U7–U8 7天通关" },
            { id: "d11_2", text: "15:00 限时第 4 套真题，作文控制在 25 分钟内完成" },
            { id: "d11_3", text: "背诵 2 篇《专项预测》&《武林秘籍》预测作文骨架与高级句型" },
          ],
          jumps: [{ label: "📝 2025.06 第2套", action: "exam:2025_06_s2" }, { label: "📖 专项预测60篇", action: "exam:special" }],
        },
        {
          day: 12, date: "2026-12-08", label: "12月8日 · 周二",
          tasks: [
            { id: "d12_1", text: "清空到期词：U9–U10 7天通关（全书核心词 1+7 满贯！）" },
            { id: "d12_2", text: "15:00 限时最新 2025.12 第 1 套真题 + 翻译手写演练" },
            { id: "d12_3", text: "听读「我的生词收藏夹」强化听觉反应" },
          ],
          jumps: [{ label: "🔥 2025.12 第1套", action: "exam:2025_12_s1" }, { label: "🔄 翻译实战", action: "writing:translation" }],
        },
        {
          day: 13, date: "2026-12-09", label: "12月9日 · 周三",
          tasks: [
            { id: "d13_1", text: "「抗遗忘打卡本」开启遮罩模式抽查 U1–U5 核心词" },
            { id: "d13_2", text: "15:00 限时最新 2025.12 第 2 套真题（全真涂卡模拟）" },
            { id: "d13_3", text: "默写《专项预测》热点翻译（低空经济/人形机器人/黑神话悟空/海南自贸港）" },
          ],
          jumps: [{ label: "🔥 2025.12 第2套", action: "exam:2025_12_s2" }, { label: "📖 专项预测60篇", action: "exam:special" }],
        },
        {
          day: 14, date: "2026-12-10", label: "12月10日 · 周四",
          tasks: [
            { id: "d14_1", text: "「抗遗忘打卡本」遮罩抽查 U6–U10 核心词 + 错词本清零" },
            { id: "d14_2", text: "15:00 最后一套《模拟预测卷》仿真模考，固化做题节奏与涂卡时间" },
            { id: "d14_3", text: "复习《武林秘籍》听力「不听而猜」口诀与阅读同义替换" },
          ],
          jumps: [{ label: "🎯 模拟预测卷一", action: "exam:mock_1" }, { label: "⚡ 听力口诀", action: "listening:strategy" }, { label: "🔁 同义替换", action: "reading:synonyms" }],
        },
        {
          day: 15, date: "2026-12-11", label: "12月11日 · 周五（考前一天）",
          tasks: [
            { id: "d15_1", text: "轻松保手感：听读错词本 & 收藏夹高频难词（30分钟）" },
            { id: "d15_2", text: "默写 1 遍万能三段写作模板、强调句/倒装句与翻译连接词" },
            { id: "d15_3", text: "检查准考证、身份证、学生证、2B铅笔、黑色签字笔、听力耳机与电池，23点前睡觉！" },
          ],
          jumps: [{ label: "✨ 满分句型", action: "writing:golden" }, { label: "📊 考场时间表", action: "exam" }],
        },
        {
          day: 16, date: "2026-12-12", label: "12月12日 · 周六 15:00（决战日！）",
          isExam: true,
          tasks: [
            { id: "d16_1", text: "上午听读收藏夹 20 分钟唤醒英文语感，不刷难题" },
            { id: "d16_2", text: "14:30 提前进考场试音调频；15:10 作文留 5 分钟看听力" },
            { id: "d16_3", text: "稳住心态，按 仔细阅读→长篇→选词 顺序拿下六级高分！" },
          ],
          jumps: [{ label: "📊 考场时间表", action: "exam" }],
        },
      ],
    },
  ];

  function defaultTrainingProgress() {
    return {
      writingDrafts: {},
      translationDrafts: {},
      writingChecks: {},
      listeningAnswers: {},
      listeningSubmitted: {},
      carefulAnswers: {},
      carefulSubmitted: {},
      longAnswers: {},
      longSubmitted: {},
      clozeAnswers: {},
      clozeSubmitted: {},
      masteredPhrases: {},
      masteredSynonyms: {},
      examRecords: {},
      specialDone: {},
      earGrindMem: {},
    };
  }

  const state = {
    book: null,
    wordById: new Map(), // core + part2 + derived items
    ebbItemById: new Map(), // Part 1 core + * derived items
    ebbLessonItems: new Map(), // "u1_l1" -> array of core + * derived items
    lessonList: [], // flat ordered [{ unit, lesson, part, unitObj, lessonObj }]
    progress: {
      statuses: {}, // wordId -> "mastered" | "fuzzy"
      favorites: {}, // wordId -> true
      lessonPositions: {}, // "u1_l1" -> index
      dailyStats: {}, // "YYYY-MM-DD" -> { reviewed, mastered, fuzzy }
      ebbinghausDone: {}, // legacy
      ebbRecords: {}, // wordId -> { s0: ts, s1: ts, ..., s7: ts }
      planChecklist: {}, // "d1_1" -> true
      training: defaultTrainingProgress(),
      lastLoc: { unit: 1, lesson: 1, index: 0 },
      updatedAt: 0,
      settings: { ...DEFAULT_SETTINGS },
    },
    activeMainView: "study", // "study" | "ebb" | "planner" | "writing" | "listening" | "reading"
    progressReady: false,
    mode: "lesson", // "lesson" | "fuzzy_drill" | "fav_drill" | "due_drill"
    currentUnit: 1,
    currentLesson: 1,
    ebbViewUnit: 1,
    ebbViewLesson: 1,
    ebbFilter: "all",
    ebbMaskCn: false,
    activePlannerSub: "sprint",
    activeQueue: [], // array of word objects
    currentIndex: 0,
    roundNum: 1,
    roundFuzzyIds: new Set(),
    roundMasteredIds: new Set(),
    maskRevealed: false,
    needsUnlock: false,
    activeSidebarTab: "part1",
    completedScreen: false,
  };

  // Audio orchestration state
  let playSessionId = 0;
  let activeAudio = new Audio();
  let pendingTimers = [];
  let meterRaf = null;
  let saveTimer = null;
  let toastTimer = null;
  let isDirty = false;

  const $ = (id) => document.getElementById(id);

  const els = {
    sidebar: $("sidebar"),
    btnCountdownPill: $("btnCountdownPill"),
    sidebarCountdownText: $("sidebarCountdownText"),
    searchInput: $("searchInput"),
    searchResults: $("searchResults"),
    part1Controls: $("part1Controls"),
    chkIncludeDerived: $("chkIncludeDerived"),
    unitTreePart1: $("unitTreePart1"),
    unitTreePart2: $("unitTreePart2"),
    reviewPanel: $("reviewPanel"),
    plannerSidebarPanel: $("plannerSidebarPanel"),
    writingSidebarPanel: $("writingSidebarPanel"),
    listeningSidebarPanel: $("listeningSidebarPanel"),
    readingSidebarPanel: $("readingSidebarPanel"),
    examSidebarPanel: $("examSidebarPanel"),
    eargrindSidebarPanel: $("eargrindSidebarPanel"),
    ebbUnitList: $("ebbUnitList"),
    dueTotalLabel: $("dueTotalLabel"),
    fuzzyTotalLabel: $("fuzzyTotalLabel"),
    favTotalLabel: $("favTotalLabel"),
    sprintDoneSummary: $("sprintDoneSummary"),
    overallMastered: $("overallMastered"),
    overallTotal: $("overallTotal"),
    todayReviewed: $("todayReviewed"),
    lastSavedText: $("lastSavedText"),

    studyWorkspace: $("studyWorkspace"),
    ebbWorkspace: $("ebbWorkspace"),
    plannerWorkspace: $("plannerWorkspace"),
    writingWorkspace: $("writingWorkspace"),
    listeningWorkspace: $("listeningWorkspace"),
    readingWorkspace: $("readingWorkspace"),
    examWorkspace: $("examWorkspace"),
    eargrindWorkspace: $("eargrindWorkspace"),
    cardEbbStrip: $("cardEbbStrip"),

    ebbUnitSelect: $("ebbUnitSelect"),
    ebbLessonSelect: $("ebbLessonSelect"),
    ebbTableBody: $("ebbTableBody"),
    ebbMobileCards: $("ebbMobileCards"),
    ebbDueBadge: $("ebbDueBadge"),
    btnEbbDrillDue: $("btnEbbDrillDue"),
    btnEbbBrushLesson: $("btnEbbBrushLesson"),
    btnEbbMaskCn: $("btnEbbMaskCn"),
    btnEbbMarkFirstAll: $("btnEbbMarkFirstAll"),
    btnEbbSave: $("btnEbbSave"),
    btnEbbBack: $("btnEbbBack"),

    heroCountdownClock: $("heroCountdownClock"),
    metricP1: $("metricP1"),
    metricP1Bar: $("metricP1Bar"),
    metricP2: $("metricP2"),
    metricP2Bar: $("metricP2Bar"),
    metricEbb: $("metricEbb"),
    metricEbbBar: $("metricEbbBar"),
    metricSprint: $("metricSprint"),
    metricSprintBar: $("metricSprintBar"),
    sprintDaysContainer: $("sprintDaysContainer"),
    plannerSubSprint: $("plannerSubSprint"),
    plannerSubExam: $("plannerSubExam"),
    plannerSubOfficial: $("plannerSubOfficial"),
    btnPlannerSave: $("btnPlannerSave"),
    btnPlannerBack: $("btnPlannerBack"),

    btnToggleSidebar: $("btnToggleSidebar"),
    crumbLesson: $("crumbLesson"),
    crumbCluster: $("crumbCluster"),
    btnMindmap: $("btnMindmap"),
    progressPos: $("progressPos"),
    lessonMasteredCount: $("lessonMasteredCount"),
    lessonFuzzyCount: $("lessonFuzzyCount"),
    roundBadge: $("roundBadge"),
    lessonProgressBar: $("lessonProgressBar"),

    btnMaskMode: $("btnMaskMode"),
    btnAutoAdvance: $("btnAutoAdvance"),
    btnSaveProgress: $("btnSaveProgress"),
    saveStatusHint: $("saveStatusHint"),
    btnSettings: $("btnSettings"),
    btnShortcuts: $("btnShortcuts"),
    toast: $("toast"),
    autoplayUnlockBanner: $("autoplayUnlockBanner"),

    loadingState: $("loadingState"),
    wordCard: $("wordCard"),
    cardHeader: $("cardHeader"),
    cardNum: $("cardNum"),
    cardWord: $("cardWord"),
    cardPhonetic: $("cardPhonetic"),
    btnPlayWord: $("btnPlayWord"),
    cardFlames: $("cardFlames"),
    btnFavorite: $("btnFavorite"),
    cardStatusPill: $("cardStatusPill"),

    meaningWrap: $("meaningWrap"),
    cardMeaning: $("cardMeaning"),
    maskCover: $("maskCover"),
    btnRevealMask: $("btnRevealMask"),
    tipWrap: $("tipWrap"),
    tipTypePill: $("tipTypePill"),
    cardTip: $("cardTip"),
    exampleWrap: $("exampleWrap"),
    cardExEn: $("cardExEn"),
    cardExCn: $("cardExCn"),
    btnPlaySentence: $("btnPlaySentence"),
    derivWrap: $("derivWrap"),
    cardDerivs: $("cardDerivs"),
    cardPageRef: $("cardPageRef"),
    cardPartTag: $("cardPartTag"),

    completePanel: $("completePanel"),
    completeTitle: $("completeTitle"),
    completeSubtitle: $("completeSubtitle"),
    statTotal: $("statTotal"),
    statMastered: $("statMastered"),
    statFuzzy: $("statFuzzy"),
    statAccuracy: $("statAccuracy"),
    btnReviewRound: $("btnReviewRound"),
    fuzzyRoundCount: $("fuzzyRoundCount"),
    btnNextLesson: $("btnNextLesson"),
    btnRestartLesson: $("btnRestartLesson"),

    emptyQueuePanel: $("emptyQueuePanel"),
    emptyQueueTitle: $("emptyQueueTitle"),
    emptyQueueSub: $("emptyQueueSub"),
    btnBackToStudy: $("btnBackToStudy"),

    rhythmPhaseDot: $("rhythmPhaseDot"),
    rhythmPhaseText: $("rhythmPhaseText"),
    pauseMeterFill: $("pauseMeterFill"),
    btnAccentToggle: $("btnAccentToggle"),
    btnSpeedToggle: $("btnSpeedToggle"),
    btnAutoPlayToggle: $("btnAutoPlayToggle"),
    replayBtnLabel: $("replayBtnLabel"),

    btnPrev: $("btnPrev"),
    btnFuzzy: $("btnFuzzy"),
    btnReplay: $("btnReplay"),
    btnMastered: $("btnMastered"),

    mindmapModal: $("mindmapModal"),
    mindmapModalTitle: $("mindmapModalTitle"),
    mindmapModalImg: $("mindmapModalImg"),
    settingsModal: $("settingsModal"),
    shortcutsModal: $("shortcutsModal"),
  };

  function escapeHtml(str) {
    return String(str || "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }

  function highlightTargetWord(sentence, rawWord) {
    const safeSent = escapeHtml(sentence);
    if (!rawWord) return safeSent;
    const parts = rawWord
      .split("/")
      .map((s) => s.replace(/\(([^)]+)\)/g, "$1").trim())
      .filter((s) => /^[A-Za-z\-']{2,}$/.test(s));
    if (!parts.length) return safeSent;

    const patterns = parts.map((w) => {
      const esc = w.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
      if (w.length >= 4 && w.endsWith("y")) {
        return `(?:${esc.slice(0, -1)}(?:y|ies|ied|ying))`;
      }
      if (w.length >= 4 && w.endsWith("e")) {
        return `(?:${esc.slice(0, -1)}(?:e|es|ed|ing|ation|ment)?)`;
      }
      return `(?:${esc}(?:s|es|ed|ing|er|est|ly)?)`;
    });

    const rx = new RegExp(`\\b(${patterns.join("|")})\\b`, "gi");
    return safeSent.replace(rx, '<span class="hl-target">$1</span>');
  }

  // Persistence
  function todayKey() {
    const d = new Date();
    const y = d.getFullYear();
    const m = String(d.getMonth() + 1).padStart(2, "0");
    const day = String(d.getDate()).padStart(2, "0");
    return `${y}-${m}-${day}`;
  }

  function formatTimeShort(ts) {
    const d = new Date(ts || Date.now());
    return d.toTimeString().slice(0, 5);
  }

  function formatTimeFull(ts) {
    const d = new Date(ts || Date.now());
    return d.toTimeString().slice(0, 8);
  }

  function showToast(msg, isError = false) {
    if (!els.toast) return;
    els.toast.textContent = msg;
    els.toast.classList.toggle("error", isError);
    els.toast.classList.remove("hidden");
    if (toastTimer) clearTimeout(toastTimer);
    toastTimer = setTimeout(() => {
      els.toast.classList.add("hidden");
    }, 2600);
  }

  function setSaveUI(status, ts) {
    if (!els.btnSaveProgress) return;
    els.btnSaveProgress.classList.remove("saving", "saved", "error");
    if (status === "saving") {
      els.btnSaveProgress.classList.add("saving");
      els.saveStatusHint.textContent = "保存中...";
    } else if (status === "saved") {
      els.btnSaveProgress.classList.add("saved");
      els.saveStatusHint.textContent = `✓ ${formatTimeShort(ts)}`;
      if (els.lastSavedText) els.lastSavedText.textContent = `上次保存：${formatTimeFull(ts)}`;
    } else if (status === "dirty") {
      els.saveStatusHint.textContent = "• 待保存";
    } else if (status === "error") {
      els.btnSaveProgress.classList.add("error");
      els.saveStatusHint.textContent = "⚠ 重试";
    } else {
      els.saveStatusHint.textContent = "";
    }
  }

  function mergeProgress(serverData) {
    let localData = null;
    try {
      const raw = localStorage.getItem(STORAGE_KEY);
      if (raw) localData = JSON.parse(raw);
    } catch (_) {}

    const hasServer = Boolean(serverData && Object.keys(serverData).length);
    const hasLocal = Boolean(localData && Object.keys(localData).length);
    if (!hasServer && !hasLocal) return;

    const sTime = Number(serverData?.updatedAt || 0);
    const lTime = Number(localData?.updatedAt || 0);
    // Prefer server when newer or timestamps both absent; merge maps so neither side drops records
    const primary = hasServer && (!hasLocal || sTime >= lTime) ? serverData : localData;
    const secondary = primary === serverData ? localData : serverData;

    state.progress.statuses = { ...(secondary?.statuses || {}), ...(primary?.statuses || {}) };
    state.progress.favorites = { ...(secondary?.favorites || {}), ...(primary?.favorites || {}) };
    state.progress.lessonPositions = { ...(secondary?.lessonPositions || {}), ...(primary?.lessonPositions || {}) };
    state.progress.dailyStats = { ...(secondary?.dailyStats || {}), ...(primary?.dailyStats || {}) };
    state.progress.ebbinghausDone = { ...(secondary?.ebbinghausDone || {}), ...(primary?.ebbinghausDone || {}) };
    state.progress.ebbRecords = { ...(secondary?.ebbRecords || {}), ...(primary?.ebbRecords || {}) };
    state.progress.planChecklist = { ...(secondary?.planChecklist || {}), ...(primary?.planChecklist || {}) };
    const defTr = defaultTrainingProgress();
    const secTr = secondary?.training || {};
    const priTr = primary?.training || {};
    const mergedTr = {};
    for (const k of Object.keys(defTr)) {
      if (k === "earGrindMem") {
        const sMem = secTr[k] || {};
        const pMem = priTr[k] || {};
        const useP = (Number(pMem.updatedAt) || 0) >= (Number(sMem.updatedAt) || 0);
        const top = useP ? { ...sMem, ...pMem } : { ...pMem, ...sMem };
        const sBm = sMem.bookmarks || {};
        const pBm = pMem.bookmarks || {};
        const mergedBm = {};
        for (const bk of new Set([...Object.keys(sBm), ...Object.keys(pBm)])) {
          const sv = sBm[bk];
          const pv = pBm[bk];
          if (sv && pv) {
            mergedBm[bk] = (Number(pv.updatedAt) || 0) >= (Number(sv.updatedAt) || 0) ? { ...pv } : { ...sv };
          } else {
            mergedBm[bk] = { ...(pv || sv) };
          }
        }
        top.bookmarks = mergedBm;
        if (!Array.isArray(top.all10ShuffledIds) || !top.all10ShuffledIds.length) {
          top.all10ShuffledIds = Array.isArray(pMem.all10ShuffledIds) && pMem.all10ShuffledIds.length
            ? [...pMem.all10ShuffledIds]
            : Array.isArray(sMem.all10ShuffledIds) ? [...sMem.all10ShuffledIds] : [];
        } else {
          top.all10ShuffledIds = [...top.all10ShuffledIds];
        }
        mergedTr[k] = top;
      } else {
        mergedTr[k] = { ...(secTr[k] || {}), ...(priTr[k] || {}) };
      }
    }
    state.progress.training = mergedTr;
    if (primary?.lastLoc) state.progress.lastLoc = { ...primary.lastLoc };
    state.progress.updatedAt = Math.max(sTime, lTime);
    state.progress.settings = { ...DEFAULT_SETTINGS, ...(secondary?.settings || {}), ...(primary?.settings || {}) };

    if (state.progress.updatedAt > 0) {
      setSaveUI("saved", state.progress.updatedAt);
    }
    // If localStorage had newer unsynced edits than server, push immediately
    if (hasLocal && lTime > sTime) {
      saveProgressNow({ showToast: false });
    }
  }

  function applyMergedProgressFromSync(merged) {
    if (!merged || typeof merged !== "object") return;
    // Preserve this device's own screen width/scale preferences
    const localDisplay = {
      stageWidthMode: state.progress.settings.stageWidthMode,
      stageWidthPx: state.progress.settings.stageWidthPx,
      cardScale: state.progress.settings.cardScale,
    };
    state.progress.statuses = { ...(merged.statuses || {}) };
    state.progress.favorites = { ...(merged.favorites || {}) };
    state.progress.lessonPositions = { ...(merged.lessonPositions || {}) };
    state.progress.dailyStats = { ...(merged.dailyStats || {}) };
    state.progress.ebbinghausDone = { ...(merged.ebbinghausDone || {}) };
    state.progress.ebbRecords = { ...(merged.ebbRecords || {}) };
    state.progress.planChecklist = { ...(merged.planChecklist || {}) };
    state.progress.training = { ...defaultTrainingProgress(), ...(merged.training || {}) };
    if (merged.lastLoc) state.progress.lastLoc = { ...merged.lastLoc };
    state.progress.settings = {
      ...DEFAULT_SETTINGS,
      ...(merged.settings || {}),
      ...localDisplay,
    };
    state.progress.updatedAt = Number(merged.updatedAt) || Date.now();

    const payload = JSON.stringify(state.progress);
    try {
      localStorage.setItem(STORAGE_KEY, payload);
    } catch (_) {}
    if (isAndroidApp() && typeof window.AndroidBridge.saveProgress === "function") {
      try { window.AndroidBridge.saveProgress(payload); } catch (_) {}
    }
    isDirty = false;
    setSaveUI("saved", state.progress.updatedAt);
    syncSettingsUI();
    renderSidebarTrees();
    renderEbbUnitNav();
    if (state.activeMainView === "ebb") renderEbbWorkbookTable();
    else if (state.activeMainView === "planner") renderSprintCalendar();
    else if (state.activeMainView === "study") renderCurrentCard({ autoSpeak: false });
    if (window.WordFlowTraining && typeof window.WordFlowTraining.onViewChange === "function") {
      window.WordFlowTraining.onViewChange(state.activeMainView);
    }
    if (window.WordFlowExams && typeof window.WordFlowExams.onViewChange === "function") {
      window.WordFlowExams.onViewChange(state.activeMainView);
    }
    if (window.WordFlowMobile && typeof window.WordFlowMobile.onProgressSynced === "function") {
      window.WordFlowMobile.onProgressSynced();
    }
  }

  function updateLanSyncUI(statusText = null) {
    const deskBox = $("lanSyncDesktopBox");
    const mobBox = $("lanSyncMobileBox");
    const topBtn = $("btnLanSyncTop");
    const onPhone = isAndroidApp();

    if (deskBox) deskBox.classList.toggle("hidden", onPhone);
    if (mobBox) mobBox.classList.toggle("hidden", !onPhone);
    if (topBtn) topBtn.classList.toggle("hidden", !onPhone);

    if (onPhone) {
      const code = cleanSixDigits(lanSyncPref.pairCode || "");
      const codeInp = $("lanPairCodeInput");
      if (codeInp && document.activeElement !== codeInp) codeInp.value = code;
      renderSixDigitTiles($("lanMobilePairDigits"), code);
      const mobWifi = $("lanMobileWifiName");
      if (mobWifi) {
        mobWifi.textContent = lanSyncPref.wifiName
          ? `${lanSyncPref.wifiName}（电脑同款 Wi-Fi）`
          : "请连接与电脑相同的 Wi-Fi";
      }
      if (topBtn) {
        topBtn.innerHTML = code.length === 6
          ? `🔄<span class="m-pair-mini">${code}</span>`
          : `🔄<span class="m-hide-txt"> 同步</span>`;
      }
      const inp = $("lanSyncUrlInput");
      if (inp && document.activeElement !== inp) inp.value = lanSyncPref.url || "";
      const chk = $("chkLanAutoSync");
      if (chk) chk.checked = Boolean(lanSyncPref.autoSync);
      const st = $("lanMobileStatus");
      if (st) {
        if (statusText) {
          st.textContent = statusText;
        } else if (code.length !== 6) {
          st.textContent = "请连接电脑同一 Wi-Fi，输入电脑上显示的 6 位数字配对码";
        } else if (lanSyncPref.lastSyncAt) {
          st.textContent = `✓ 上次同步：${formatTimeHMS(lanSyncPref.lastSyncAt)}${lanSyncPref.wifiName ? ` · Wi-Fi: ${lanSyncPref.wifiName}` : ""}`;
        } else {
          st.textContent = `已绑定 6 位数字配对码 ${code.slice(0, 3)} ${code.slice(3)} · 连同一 Wi-Fi 自动无感同步`;
        }
      }
    } else if (deskBox) {
      fetch("/api/sync/info")
        .then((r) => (r.ok ? r.json() : null))
        .then((info) => {
          const code = cleanSixDigits(info?.pairCode || "");
          const codeEl = $("lanDesktopPairCode");
          if (codeEl && code) codeEl.textContent = code;
          renderSixDigitTiles($("lanDesktopPairDigits"), code);

          const wifiLabel = info?.wifiName
            ? info.wifiName
            : info?.wifiConnected
              ? `Wi-Fi 已连接 (${info.ips?.[0] || "局域网"})`
              : "未检测到 Wi-Fi（请连接 Wi-Fi）";
          const wifiEl = $("lanDesktopWifiName");
          if (wifiEl) wifiEl.textContent = wifiLabel;

          const sbWifi = $("sidebarWifiText");
          const sbCode = $("sidebarPairBadge");
          if (sbWifi) sbWifi.textContent = `📶 ${info?.wifiName || (info?.wifiConnected ? "Wi-Fi 已连" : "未连 Wi-Fi")}`;
          if (sbCode && code.length === 6) sbCode.textContent = `码 ${code.slice(0, 3)} ${code.slice(3)}`;

          const urlEl = $("lanDesktopUrlText");
          const metaEl = $("lanDesktopMeta");
          if (urlEl) {
            urlEl.textContent = info?.primaryUrl || "未检测到 Wi-Fi 局域网地址";
          }
          if (metaEl && info) {
            const wifiHint = info.wifiName && !info.wifiExact ? " · 若更换了其他 Wi-Fi，以电脑顶部状态栏当前 Wi-Fi 为准" : "";
            metaEl.textContent = `本机：${info.host || "电脑"} · 已掌握 ${info.mastered || 0} 词${wifiHint}`;
          }
        })
        .catch(() => {});
    }
  }

  async function runLanSync({ silent = false } = {}) {
    if (!isAndroidApp() || lanSyncInFlight) return false;
    const pairCode = cleanSixDigits(lanSyncPref.pairCode || "");
    if (pairCode.length !== 6) {
      if (!silent) {
        syncSettingsUI();
        updateLanSyncUI("🔒 请先输入电脑上显示的 6 位数字配对码");
        els.settingsModal.classList.remove("hidden");
        showToast("🔒 请先输入电脑上的 6 位数字配对码");
      }
      return false;
    }

    lanSyncInFlight = true;
    const topBtn = $("btnLanSyncTop");
    if (topBtn) topBtn.classList.add("syncing");
    if (!silent) updateLanSyncUI(`🔄 正在校验配对码 ${pairCode.slice(0, 3)} ${pairCode.slice(3)} 并连接电脑…`);

    try {
      let targetUrl = (lanSyncPref.url || "").trim();
      let res = null;

      if (targetUrl) {
        res = await postLanMerge(targetUrl, pairCode, state.progress);
      }

      if (!res || !res.ok) {
        if (!silent) updateLanSyncUI(`🔍 正在同 Wi-Fi 搜寻配对码 ${pairCode.slice(0, 3)} ${pairCode.slice(3)} 对应的电脑…`);
        const found = await androidDiscoverDesktop(pairCode);
        if (found && found.url) {
          targetUrl = found.url;
          lanSyncPref.url = targetUrl;
          if (found.wifiName) lanSyncPref.wifiName = found.wifiName;
          if (found.host) lanSyncPref.hostName = found.host;
          saveLanSyncPref();
          res = await postLanMerge(targetUrl, pairCode, state.progress);
        }
      }

      if (res && res.ok && res.data && res.data.merged) {
        applyMergedProgressFromSync(res.data.merged);
        lanSyncPref.url = targetUrl;
        if (res.data.wifiName) lanSyncPref.wifiName = res.data.wifiName;
        if (res.data.host) lanSyncPref.hostName = res.data.host;
        lanSyncPref.lastSyncAt = Date.now();
        saveLanSyncPref();
        const st = res.data.stats || {};
        const msg = `🔄 同步成功（码 ${pairCode.slice(0, 3)} ${pairCode.slice(3)}）· 熟记 ${st.mastered ?? 0} 词`;
        updateLanSyncUI(`✓ 上次同步：${formatTimeHMS(lanSyncPref.lastSyncAt)}${lanSyncPref.wifiName ? ` · Wi-Fi: ${lanSyncPref.wifiName}` : ""}`);
        showToast(msg);
        return true;
      }

      if (!silent) {
        const errTxt = (res && res.error) || `未发现配对码为 ${pairCode.slice(0, 3)} ${pairCode.slice(3)} 的电脑`;
        updateLanSyncUI(`⚠ ${errTxt}（请确认手机与电脑连在同一个 Wi-Fi）`);
        showToast(`⚠ ${errTxt}`, true);
      }
      return false;
    } finally {
      lanSyncInFlight = false;
      if (topBtn) topBtn.classList.remove("syncing");
    }
  }

  async function pullDesktopProgressIfUpdated() {
    if (isAndroidApp() || !state.progressReady || isDirty) return;
    const now = Date.now();
    if (now - lastDesktopPollAt < 4000) return;
    lastDesktopPollAt = now;
    try {
      const resp = await fetch("/api/progress");
      if (!resp.ok) return;
      const serverProg = await resp.json();
      const sTs = Number(serverProg?.updatedAt || 0);
      const lTs = Number(state.progress.updatedAt || 0);
      if (sTs > lTs + 500) {
        applyMergedProgressFromSync(serverProg);
        showToast("📱 已自动无感接收手机端最新学习记录！");
      }
    } catch (_) {}
  }

  function maybeAutoLanSync() {
    if (!isAndroidApp() || !lanSyncPref.autoSync || !state.progressReady) return;
    const now = Date.now();
    if (now - lastAutoSyncAttemptAt < 12000) return;
    lastAutoSyncAttemptAt = now;
    runLanSync({ silent: true });
  }

  async function saveProgressNow({ showToast: shouldToast = false } = {}) {
    if (saveTimer) {
      clearTimeout(saveTimer);
      saveTimer = null;
    }
    const now = Date.now();
    state.progress.updatedAt = now;
    try {
      localStorage.setItem(STORAGE_KEY, JSON.stringify(state.progress));
    } catch (_) {}

    setSaveUI("saving");
    try {
      const payload = JSON.stringify(state.progress);
      if (isAndroidApp() && typeof window.AndroidBridge.saveProgress === "function") {
        const ok = window.AndroidBridge.saveProgress(payload);
        if (!ok) throw new Error("Android storage write failed");
      } else {
        const resp = await fetch("/api/progress", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: payload,
        });
        if (!resp.ok) throw new Error(`HTTP ${resp.status}`);
      }
      isDirty = false;
      setSaveUI("saved", now);
      if (shouldToast) {
        const vals = Object.values(state.progress.statuses);
        const mCnt = vals.filter((v) => v === "mastered").length;
        const fCnt = vals.filter((v) => v === "fuzzy").length;
        const favCnt = Object.keys(state.progress.favorites).length;
        showToast(`✓ 进度已保存 · 熟记 ${mCnt} 词 · 模糊 ${fCnt} 词 · 收藏 ${favCnt} 词`);
      }
      return true;
    } catch (err) {
      setSaveUI("error");
      if (shouldToast) {
        showToast("⚠ 保存失败（已暂存本地）", true);
      }
      return false;
    }
  }

  function saveProgressSoon() {
    isDirty = true;
    state.progress.updatedAt = Date.now();
    setSaveUI("dirty");
    try {
      localStorage.setItem(STORAGE_KEY, JSON.stringify(state.progress));
    } catch (_) {}
    if (saveTimer) clearTimeout(saveTimer);
    saveTimer = setTimeout(() => {
      saveProgressNow({ showToast: false });
    }, 350);
  }

  function flushProgressBeacon() {
    if (!isDirty) return;
    state.progress.updatedAt = Date.now();
    const payload = JSON.stringify(state.progress);
    try {
      localStorage.setItem(STORAGE_KEY, payload);
    } catch (_) {}
    if (isAndroidApp() && typeof window.AndroidBridge.saveProgress === "function") {
      try {
        if (window.AndroidBridge.saveProgress(payload)) isDirty = false;
      } catch (_) {}
      return;
    }
    if (navigator.sendBeacon) {
      try {
        const blob = new Blob([payload], { type: "application/json" });
        if (navigator.sendBeacon("/api/progress", blob)) {
          isDirty = false;
        }
      } catch (_) {}
    }
  }

  // Audio Engine
  function clearTimers() {
    for (const t of pendingTimers) clearTimeout(t);
    pendingTimers = [];
    if (meterRaf) {
      cancelAnimationFrame(meterRaf);
      meterRaf = null;
    }
    els.pauseMeterFill.style.width = "0%";
  }

  function setSpeakingUI(phase, text) {
    els.cardHeader.classList.toggle("speaking", phase === "word");
    els.btnPlayWord.classList.toggle("playing", phase === "word");
    els.exampleWrap.classList.toggle("speaking", phase === "sentence");
    els.btnPlaySentence.classList.toggle("playing", phase === "sentence");

    els.rhythmPhaseDot.className = "phase-dot " + (phase === "word" || phase === "sentence" ? "speaking" : phase === "shadowing" ? "shadowing" : "idle");
    els.rhythmPhaseText.textContent = text;
  }

  function stopAllAudio() {
    playSessionId += 1;
    clearTimers();
    for (const fn of _androidSpeakWaiters.values()) {
      try { fn(false); } catch (_) {}
    }
    _androidSpeakWaiters.clear();
    if (isAndroidApp() && typeof window.AndroidBridge.stopSpeak === "function") {
      try { window.AndroidBridge.stopSpeak(); } catch (_) {}
    }
    try {
      activeAudio.pause();
      activeAudio.removeAttribute("src");
      activeAudio.load();
    } catch (_) {}
    if (window.speechSynthesis) {
      try { window.speechSynthesis.cancel(); } catch (_) {}
    }
    setSpeakingUI("idle", "准备就绪");
  }

  function waitMs(ms, session, label) {
    return new Promise((resolve) => {
      if (session !== playSessionId) return resolve(false);
      if (label) {
        setSpeakingUI("shadowing", label);
        const start = performance.now();
        const tick = (now) => {
          if (session !== playSessionId) return;
          const pct = Math.min(100, ((now - start) / ms) * 100);
          els.pauseMeterFill.style.width = `${100 - pct}%`;
          if (now - start < ms) {
            meterRaf = requestAnimationFrame(tick);
          }
        };
        meterRaf = requestAnimationFrame(tick);
      }
      const id = setTimeout(() => {
        if (meterRaf) {
          cancelAnimationFrame(meterRaf);
          meterRaf = null;
        }
        els.pauseMeterFill.style.width = "0%";
        resolve(session === playSessionId);
      }, ms);
      pendingTimers.push(id);
    });
  }

  function speakWebSpeech(text, rate, session, langOverride = null) {
    return new Promise((resolve) => {
      if (session !== playSessionId || !window.speechSynthesis) return resolve(false);
      try {
        window.speechSynthesis.cancel();
        const utt = new SpeechSynthesisUtterance(text);
        const isZh = langOverride === "zh-CN" || /[\u4e00-\u9fff]/.test(String(text || ""));
        const isUk = !isZh && state.progress.settings.accent === "uk";
        utt.lang = isZh ? "zh-CN" : isUk ? "en-GB" : "en-US";
        utt.rate = rate;
        const voices = window.speechSynthesis.getVoices() || [];
        const preferred = isZh
          ? (voices.find((v) => v.lang.startsWith("zh") && /Tingting|Sinji|Xiaoxiao|Google|Natural/i.test(v.name)) || voices.find((v) => v.lang.startsWith("zh")))
          : (voices.find((v) => v.lang.startsWith(utt.lang) && /Daniel|Samantha|Karen|Google|Natural/i.test(v.name)) || voices.find((v) => v.lang.startsWith(utt.lang)));
        if (preferred) utt.voice = preferred;
        utt.onend = () => resolve(session === playSessionId);
        utt.onerror = () => resolve(false);
        window.speechSynthesis.speak(utt);
      } catch (_) {
        resolve(false);
      }
    });
  }

  function playAudioUrl(url, fallbackText, session) {
    if (isAndroidApp() && typeof window.AndroidBridge.speakWord === "function") {
      const rate = Number(state.progress.settings.rate) || 1.0;
      const isWord = typeof url === "string" && url.includes("/api/audio/word");
      let accent = state.progress.settings.accent;
      if (typeof url === "string" && url.includes("accent=uk")) accent = "uk";
      else if (typeof url === "string" && url.includes("accent=us")) accent = "us";
      return androidSpeakNative(isWord ? "word" : "sentence", fallbackText, accent, rate, session);
    }
    return new Promise((resolve) => {
      if (session !== playSessionId) return resolve(false);
      const rate = Number(state.progress.settings.rate) || 1.0;

      const onDone = (ok) => {
        cleanup();
        resolve(ok && session === playSessionId);
      };

      const onErr = () => {
        cleanup();
        if (session !== playSessionId) return resolve(false);
        speakWebSpeech(fallbackText, rate, session).then(resolve);
      };

      const cleanup = () => {
        activeAudio.onended = null;
        activeAudio.onerror = null;
      };

      activeAudio.onended = () => onDone(true);
      activeAudio.onerror = onErr;
      activeAudio.src = url;
      activeAudio.playbackRate = rate;

      const p = activeAudio.play();
      if (p && typeof p.then === "function") {
        p.then(() => {
          if (state.needsUnlock) {
            state.needsUnlock = false;
            els.autoplayUnlockBanner.classList.add("hidden");
          }
        }).catch((err) => {
          cleanup();
          if (session !== playSessionId) return resolve(false);
          if (err && err.name === "NotAllowedError") {
            state.needsUnlock = true;
            els.autoplayUnlockBanner.classList.remove("hidden");
            setSpeakingUI("idle", "等待首次交互以解锁声音");
            resolve(false);
          } else {
            speakWebSpeech(fallbackText, rate, session).then(resolve);
          }
        });
      }
    });
  }

  function wordAudioUrl(wordText) {
    const s = state.progress.settings;
    return `/api/audio/word?text=${encodeURIComponent(wordText)}&accent=${encodeURIComponent(s.accent)}&voice=${encodeURIComponent(s.voice)}`;
  }

  function sentenceAudioUrl(sentText) {
    const s = state.progress.settings;
    return `/api/audio/sentence?text=${encodeURIComponent(sentText)}&accent=${encodeURIComponent(s.accent)}&voice=${encodeURIComponent(s.voice)}`;
  }

  async function playSequence(wordItem, { includeExample = true } = {}) {
    if (!wordItem) return;
    stopAllAudio();
    const session = playSessionId;
    const s = state.progress.settings;
    const repeat = Number(s.wordRepeat) || 1;
    const hasExample = Boolean(wordItem.exampleEn && wordItem.exampleEn.trim());

    for (let r = 0; r < repeat; r++) {
      if (session !== playSessionId) return;
      setSpeakingUI("word", `🔊 正在朗读单词 (${r + 1}/${repeat}): ${wordItem.word}`);
      const ok = await playAudioUrl(wordAudioUrl(wordItem.word), wordItem.word, session);
      if (!ok || session !== playSessionId) return;
      if (r + 1 < repeat) {
        const cont = await waitMs(hasExample ? 380 : 220, session, "跟读间隔...");
        if (!cont) return;
      }
    }

    const canPlayExample =
      includeExample &&
      s.playExample &&
      hasExample &&
      (!s.maskMode || state.maskRevealed);

    if (canPlayExample) {
      const pauseMs = Number(s.wordPauseMs) || 800;
      const cont = await waitMs(pauseMs, session, `🗣️ 请跟读单词 (${(pauseMs / 1000).toFixed(1)}s)...`);
      if (!cont) return;

      setSpeakingUI("sentence", "🔊 正在朗读例句...");
      const ok = await playAudioUrl(sentenceAudioUrl(wordItem.exampleEn), wordItem.exampleEn, session);
      if (!ok || session !== playSessionId) return;
    }

    setSpeakingUI("idle", "准备就绪 · 按 → 记住了 / ↓ 模糊");

    if (s.autoAdvance && !state.completedScreen && state.activeQueue.length > 0) {
      if (hasExample && (!s.maskMode || state.maskRevealed)) {
        const nextMs = Number(s.autoNextPauseMs) || 1800;
        const cont = await waitMs(nextMs, session, `🗣️ 跟读例句 · ${(nextMs / 1000).toFixed(1)}s 后自动下一个`);
        if (cont && session === playSessionId) {
          advanceOnly();
        }
      } else {
        // Part 2 (or masked word without example): skip example wait completely
        const p2Ms = Number(s.part2AutoNextMs ?? 300);
        if (p2Ms <= 0) {
          if (session === playSessionId) advanceOnly();
        } else {
          const cont = await waitMs(p2Ms, session, `⚡ 速刷模式 · ${(p2Ms / 1000).toFixed(1)}s 后自动下一个`);
          if (cont && session === playSessionId) {
            advanceOnly();
          }
        }
      }
    }
  }

  async function playWordOnly(wordText) {
    stopAllAudio();
    const session = playSessionId;
    setSpeakingUI("word", `🔊 朗读单词: ${wordText}`);
    await playAudioUrl(wordAudioUrl(wordText), wordText, session);
    if (session === playSessionId) setSpeakingUI("idle", "准备就绪");
  }

  async function playSentenceOnly(sentText) {
    if (!sentText) return;
    stopAllAudio();
    const session = playSessionId;
    setSpeakingUI("sentence", "🔊 朗读例句...");
    await playAudioUrl(sentenceAudioUrl(sentText), sentText, session);
    if (session === playSessionId) setSpeakingUI("idle", "准备就绪");
  }

  async function playDerivationsSequentially(wordItem) {
    if (!wordItem || !wordItem.derivations || !wordItem.derivations.length) return;
    stopAllAudio();
    const session = playSessionId;
    for (const dv of wordItem.derivations) {
      if (session !== playSessionId) return;
      setSpeakingUI("word", `🔊 扩展词: ${dv.word}`);
      const ok = await playAudioUrl(wordAudioUrl(dv.word), dv.word, session);
      if (!ok || session !== playSessionId) return;
      const cont = await waitMs(450, session, "跟读扩展词...");
      if (!cont) return;
    }
    if (session === playSessionId) setSpeakingUI("idle", "准备就绪");
  }

  function prefetchUpcoming() {
    if (isAndroidApp()) return;
    const cur = state.activeQueue[state.currentIndex];
    const ahead = cur && !cur.exampleEn ? 8 : 5;
    const items = [];
    for (let i = state.currentIndex + 1; i <= Math.min(state.activeQueue.length - 1, state.currentIndex + ahead); i++) {
      const w = state.activeQueue[i];
      if (w) {
        items.push({ word: w.word, sentence: w.exampleEn || "" });
      }
    }
    if (!items.length) return;
    const s = state.progress.settings;
    fetch("/api/audio/prefetch", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ items, accent: s.accent, voice: s.voice }),
    }).catch(() => {});
  }

  // Book, Ebbinghaus 1+7, & Navigation Logic
  function getNextDueStage(wordId, now = Date.now()) {
    const rec = state.progress.ebbRecords?.[wordId];
    if (!rec || !rec.s0) return null;
    const base = Number(rec.s0);
    for (let i = 1; i < EBB_STAGES.length; i++) {
      const k = EBB_STAGES[i].key;
      if (!rec[k] && now >= base + EBB_STAGES[i].offsetMs) {
        return i;
      }
    }
    return null;
  }

  function isStageDue(wordId, stageIdx, now = Date.now()) {
    if (stageIdx <= 0) return false;
    const rec = state.progress.ebbRecords?.[wordId];
    if (!rec || !rec.s0) return false;
    const k = EBB_STAGES[stageIdx].key;
    return !rec[k] && now >= Number(rec.s0) + EBB_STAGES[stageIdx].offsetMs;
  }

  function getAllDueEbbItems(now = Date.now()) {
    const due = [];
    for (const item of state.ebbItemById.values()) {
      if (getNextDueStage(item.id, now) !== null) {
        due.push(item);
      }
    }
    return due;
  }

  function autoTickEbbStage(wordId) {
    if (!state.ebbItemById.has(wordId)) return;
    if (!state.progress.ebbRecords) state.progress.ebbRecords = {};
    const now = Date.now();
    const rec = state.progress.ebbRecords[wordId] || {};
    if (!rec.s0) {
      rec.s0 = now;
    } else {
      const dueIdx = getNextDueStage(wordId, now);
      if (dueIdx !== null) {
        rec[EBB_STAGES[dueIdx].key] = now;
      }
    }
    state.progress.ebbRecords[wordId] = rec;
  }

  function indexBook(book) {
    state.book = book;
    state.wordById.clear();
    state.ebbItemById.clear();
    state.ebbLessonItems.clear();
    state.lessonList = [];
    for (const u of book.units) {
      for (const l of u.lessons) {
        state.lessonList.push({ unit: u.unit, lesson: l.lesson, part: u.part, unitObj: u, lessonObj: l });
        const ebbRows = [];
        for (const w of l.words) {
          const coreObj = { ...w, _unit: u.unit, _lesson: l.lesson, _part: u.part, isDerived: false };
          state.wordById.set(w.id, coreObj);
          if (u.part === 1) {
            state.ebbItemById.set(w.id, coreObj);
            ebbRows.push(coreObj);
            for (const dv of w.derivations || []) {
              const did = dv.id || `${w.id}_d_${dv.word}`;
              const derivedObj = {
                id: did,
                num: "*",
                word: dv.word,
                phonetic: dv.phonetic || "",
                pos: dv.pos || "",
                meaning: dv.meaning || "",
                freq: 1,
                tipType: "",
                tip: "",
                exampleEn: "",
                exampleCn: "",
                derivations: [],
                clusterId: w.clusterId,
                clusterTitle: w.clusterTitle,
                mindmap: w.mindmap,
                bookPage: w.bookPage,
                ebbPage: dv.ebbPage || w.ebbPage,
                isDerived: true,
                parentId: w.id,
                parentWord: w.word,
                parentMeaning: w.meaning,
                _unit: u.unit,
                _lesson: l.lesson,
                _part: 1,
              };
              state.wordById.set(did, derivedObj);
              state.ebbItemById.set(did, derivedObj);
              ebbRows.push(derivedObj);
            }
          }
        }
        if (u.part === 1) {
          state.ebbLessonItems.set(`u${u.unit}_l${l.lesson}`, ebbRows);
        }
      }
    }
    const corePlusP2Total = book.units.reduce((a, u) => a + u.lessons.reduce((b, l) => b + l.words.length, 0), 0);
    els.overallTotal.textContent = String(corePlusP2Total);
    populateEbbSelectors();
  }

  function getLessonMeta(unitNum, lessonNum) {
    return state.lessonList.find((x) => x.unit === unitNum && x.lesson === lessonNum);
  }

  function updateGlobalStats() {
    let mastered = 0;
    let fuzzy = 0;
    let p1Mastered = 0;
    let p2Mastered = 0;
    let p1Total = 0;
    let p2Total = 0;

    if (state.book) {
      for (const u of state.book.units) {
        for (const l of u.lessons) {
          for (const w of l.words) {
            if (u.part === 1) p1Total++;
            else p2Total++;
            const st = state.progress.statuses[w.id];
            if (st === "mastered") {
              mastered++;
              if (u.part === 1) p1Mastered++;
              else p2Mastered++;
            } else if (st === "fuzzy") {
              fuzzy++;
            }
          }
        }
      }
    }

    const favCount = Object.keys(state.progress.favorites).filter((id) => state.wordById.has(id)).length;
    const dueCount = getAllDueEbbItems().length;
    const ebbStartedCount = Array.from(state.ebbItemById.keys()).filter((id) => state.progress.ebbRecords?.[id]?.s0).length;

    els.overallMastered.textContent = String(mastered);
    if (els.todayReviewed) {
      const todayStat = state.progress.dailyStats?.[todayKey()];
      els.todayReviewed.textContent = String(todayStat?.reviewed || 0);
    }
    els.fuzzyTotalLabel.textContent = `${fuzzy} 个待巩固单词`;
    els.favTotalLabel.textContent = `${favCount} 个收藏单词`;
    if (els.dueTotalLabel) els.dueTotalLabel.textContent = `${dueCount} 个到期需复习`;
    if (els.ebbDueBadge) els.ebbDueBadge.textContent = String(dueCount);

    // Planner live metrics
    const allSprintTasks = SPRINT_PHASES.flatMap((p) => p.days.flatMap((d) => d.tasks));
    const sprintDone = allSprintTasks.filter((t) => state.progress.planChecklist?.[t.id]).length;
    const sprintPct = allSprintTasks.length ? Math.round((sprintDone / allSprintTasks.length) * 100) : 0;

    if (els.sprintDoneSummary) els.sprintDoneSummary.textContent = `已完成 ${sprintDone} / ${allSprintTasks.length} 项`;
    if (els.metricP1) {
      els.metricP1.textContent = `${p1Mastered} / ${p1Total}`;
      els.metricP1Bar.style.width = `${p1Total ? Math.round((p1Mastered / p1Total) * 100) : 0}%`;
    }
    if (els.metricP2) {
      els.metricP2.textContent = `${p2Mastered} / ${p2Total}`;
      els.metricP2Bar.style.width = `${p2Total ? Math.round((p2Mastered / p2Total) * 100) : 0}%`;
    }
    if (els.metricEbb) {
      const ebbTot = state.ebbItemById.size || 3339;
      els.metricEbb.textContent = `${ebbStartedCount} / ${ebbTot}`;
      els.metricEbbBar.style.width = `${Math.round((ebbStartedCount / ebbTot) * 100)}%`;
    }
    if (els.metricSprint) {
      els.metricSprint.textContent = `${sprintPct}% (${sprintDone}/${allSprintTasks.length})`;
      els.metricSprintBar.style.width = `${sprintPct}%`;
    }
  }

  function renderSidebarTrees() {
    const buildTree = (container, partNum) => {
      const units = state.book.units.filter((u) => u.part === partNum);
      container.innerHTML = units
        .map((u) => {
          const totalWords = u.lessons.reduce((acc, l) => acc + l.words.length, 0);
          const masteredWords = u.lessons.reduce(
            (acc, l) => acc + l.words.filter((w) => state.progress.statuses[w.id] === "mastered").length,
            0
          );
          const isOpen = u.unit === state.currentUnit;
          const lessonsHtml = u.lessons
            .map((l) => {
              const mCnt = l.words.filter((w) => state.progress.statuses[w.id] === "mastered").length;
              const fCnt = l.words.filter((w) => state.progress.statuses[w.id] === "fuzzy").length;
              const active = state.mode === "lesson" && u.unit === state.currentUnit && l.lesson === state.currentLesson;
              const done = l.words.length > 0 && mCnt === l.words.length;
              return `
                <button class="lesson-item ${active ? "active" : ""}" data-unit="${u.unit}" data-lesson="${l.lesson}">
                  <span>Lesson ${l.lesson}</span>
                  <span class="lesson-badges">
                    ${fCnt > 0 ? `<span class="l-fuzzy">${fCnt}糊</span>` : ""}
                    <span class="${done ? "l-done" : "l-cnt"}">${mCnt}/${l.words.length}</span>
                  </span>
                </button>`;
            })
            .join("");

          return `
            <div class="unit-group ${isOpen ? "open" : ""}" data-unit="${u.unit}">
              <button class="unit-header" type="button">
                <span>${escapeHtml(u.title)}</span>
                <span class="unit-prog">${masteredWords}/${totalWords}</span>
              </button>
              <div class="lesson-list">${lessonsHtml}</div>
            </div>`;
        })
        .join("");
    };

    buildTree(els.unitTreePart1, 1);
    buildTree(els.unitTreePart2, 2);
    updateGlobalStats();
  }

  function switchMainView(viewName) {
    if (viewName !== state.activeMainView) stopAllAudio();
    state.activeMainView = viewName;
    els.studyWorkspace.classList.toggle("hidden", viewName !== "study");
    els.ebbWorkspace.classList.toggle("hidden", viewName !== "ebb");
    els.plannerWorkspace.classList.toggle("hidden", viewName !== "planner");
    if (els.writingWorkspace) els.writingWorkspace.classList.toggle("hidden", viewName !== "writing");
    if (els.listeningWorkspace) els.listeningWorkspace.classList.toggle("hidden", viewName !== "listening");
    if (els.readingWorkspace) els.readingWorkspace.classList.toggle("hidden", viewName !== "reading");
    if (els.examWorkspace) els.examWorkspace.classList.toggle("hidden", viewName !== "exam");
    if (els.eargrindWorkspace) els.eargrindWorkspace.classList.toggle("hidden", viewName !== "eargrind");
    if (viewName === "ebb") {
      renderEbbUnitNav();
      renderEbbWorkbookTable();
    } else if (viewName === "planner") {
      updateCountdownDisplay();
      renderSprintCalendar();
      updateGlobalStats();
    }
    if (window.WordFlowTraining && typeof window.WordFlowTraining.onViewChange === "function") {
      window.WordFlowTraining.onViewChange(viewName);
    }
    if (window.WordFlowExams && typeof window.WordFlowExams.onViewChange === "function") {
      window.WordFlowExams.onViewChange(viewName);
    }
    if (window.WordFlowMobile && typeof window.WordFlowMobile.onViewChange === "function") {
      window.WordFlowMobile.onViewChange(viewName);
    }
  }

  function switchSidebarTab(tab, subTab = null) {
    state.activeSidebarTab = tab;
    document.querySelectorAll(".part-tab").forEach((b) => b.classList.toggle("active", b.dataset.tab === tab));
    els.part1Controls.classList.toggle("hidden", tab !== "part1");
    els.unitTreePart1.classList.toggle("hidden", tab !== "part1");
    els.unitTreePart2.classList.toggle("hidden", tab !== "part2");
    els.reviewPanel.classList.toggle("hidden", tab !== "ebb");
    els.plannerSidebarPanel.classList.toggle("hidden", tab !== "planner");
    if (els.writingSidebarPanel) els.writingSidebarPanel.classList.toggle("hidden", tab !== "writing");
    if (els.listeningSidebarPanel) els.listeningSidebarPanel.classList.toggle("hidden", tab !== "listening");
    if (els.readingSidebarPanel) els.readingSidebarPanel.classList.toggle("hidden", tab !== "reading");
    if (els.examSidebarPanel) els.examSidebarPanel.classList.toggle("hidden", tab !== "exam");
    if (els.eargrindSidebarPanel) els.eargrindSidebarPanel.classList.toggle("hidden", tab !== "eargrind");

    if (tab === "ebb") {
      switchMainView("ebb");
    } else if (tab === "planner") {
      switchMainView("planner");
    } else if (tab === "eargrind") {
      switchMainView("eargrind");
    } else if (tab === "writing" || tab === "listening" || tab === "reading") {
      switchMainView(tab);
      if (subTab && window.WordFlowTraining && typeof window.WordFlowTraining.openSubTab === "function") {
        window.WordFlowTraining.openSubTab(tab, subTab);
      }
    } else if (tab === "exam") {
      switchMainView("exam");
      if (subTab && window.WordFlowExams && typeof window.WordFlowExams.openTarget === "function") {
        window.WordFlowExams.openTarget(subTab);
      }
    } else {
      if (state.activeMainView !== "study") switchMainView("study");
    }
  }

  function populateEbbSelectors() {
    if (!els.ebbUnitSelect || !state.book) return;
    const p1Units = state.book.units.filter((u) => u.part === 1);
    els.ebbUnitSelect.innerHTML = p1Units
      .map((u) => `<option value="${u.unit}">Unit ${u.unit}</option>`)
      .join("");
    els.ebbLessonSelect.innerHTML = [1, 2, 3, 4]
      .map((l) => `<option value="${l}">Lesson ${l}</option>`)
      .join("");
    els.ebbUnitSelect.value = String(state.ebbViewUnit);
    els.ebbLessonSelect.value = String(state.ebbViewLesson);
  }

  function renderEbbUnitNav() {
    if (!els.ebbUnitList || !state.book) return;
    const now = Date.now();
    const p1Units = state.book.units.filter((u) => u.part === 1);
    els.ebbUnitList.innerHTML = p1Units
      .map((u) => {
        let total = 0;
        let done = 0;
        let due = 0;
        for (let l = 1; l <= 4; l++) {
          const rows = state.ebbLessonItems.get(`u${u.unit}_l${l}`) || [];
          total += rows.length;
          for (const r of rows) {
            if (state.progress.ebbRecords?.[r.id]?.s0) done++;
            if (getNextDueStage(r.id, now) !== null) due++;
          }
        }
        const active = state.ebbViewUnit === u.unit;
        return `
          <button class="ebb-unit-btn ${active ? "active" : ""}" data-ebb-unit="${u.unit}">
            <span>Unit ${u.unit}</span>
            <small>${due > 0 ? `⏰${due}` : `${done}/${total}`}</small>
          </button>`;
      })
      .join("");
  }

  function renderEbbWorkbookTable() {
    if (!els.ebbTableBody) return;
    const key = `u${state.ebbViewUnit}_l${state.ebbViewLesson}`;
    const allRows = state.ebbLessonItems.get(key) || [];
    const now = Date.now();

    const rows = allRows.filter((r) => {
      if (state.ebbFilter === "core") return !r.isDerived;
      if (state.ebbFilter === "due") return getNextDueStage(r.id, now) !== null;
      if (state.ebbFilter === "unstarted") return !state.progress.ebbRecords?.[r.id]?.s0;
      return true;
    });

    const tableEl = els.ebbTableBody.closest("table");
    if (tableEl) tableEl.classList.toggle("mask-cn", state.ebbMaskCn);
    if (els.btnEbbMaskCn) els.btnEbbMaskCn.classList.toggle("active", state.ebbMaskCn);
    if (els.ebbUnitSelect) els.ebbUnitSelect.value = String(state.ebbViewUnit);
    if (els.ebbLessonSelect) els.ebbLessonSelect.value = String(state.ebbViewLesson);

    if (!rows.length) {
      els.ebbTableBody.innerHTML = `<tr><td colspan="12" style="text-align:center;padding:28px;color:#8a929c;">当前筛选条件下暂无单词</td></tr>`;
      if (els.ebbMobileCards) {
        els.ebbMobileCards.innerHTML = `<div class="ebb-m-empty">当前筛选条件下暂无单词</div>`;
      }
      return;
    }

    els.ebbTableBody.innerHTML = rows
      .map((r) => {
        const rec = state.progress.ebbRecords?.[r.id] || {};
        const stageCells = EBB_STAGES.map((st, idx) => {
          const ts = rec[st.key];
          const due = !ts && isStageDue(r.id, idx, now);
          const cls = ts ? "checked" : due ? "due" : "";
          const symbol = ts ? "✓" : due ? "⏰" : "";
          const tip = ts
            ? `${st.label} 已完成于 ${new Date(ts).toLocaleString()}`
            : due
              ? `${st.label} 已到期，点击打卡！`
              : `点击标记 ${st.label}`;
          return `<td class="col-stage"><button class="stage-cell ${cls}" data-ebb-wid="${escapeHtml(r.id)}" data-stage-idx="${idx}" title="${escapeHtml(tip)}">${symbol}</button></td>`;
        }).join("");

        return `
          <tr class="${r.isDerived ? "is-derived" : ""}">
            <td class="col-num">${r.isDerived ? `<span class="num-star">*</span>` : escapeHtml(r.num)}</td>
            <td class="col-word">
              <div class="ebb-word-cell">
                <button class="ebb-word-btn" data-ebb-speak="${escapeHtml(r.word)}" title="点击朗读 ${escapeHtml(r.word)}">${escapeHtml(r.word)}</button>
                <button class="ebb-jump-btn" data-ebb-jump="${escapeHtml(r.parentId || r.id)}" title="打开详细词卡">↗</button>
              </div>
            </td>
            <td class="col-ipa">${escapeHtml(r.phonetic || "")}</td>
            <td class="col-mean"><span class="mean-span">${escapeHtml(r.meaning || "")}</span></td>
            ${stageCells}
          </tr>`;
      })
      .join("");

    if (els.ebbMobileCards) {
      els.ebbMobileCards.classList.toggle("mask-cn", state.ebbMaskCn);
      els.ebbMobileCards.innerHTML = rows
        .map((r) => {
          const rec = state.progress.ebbRecords?.[r.id] || {};
          const pills = EBB_STAGES.map((st, idx) => {
            const ts = rec[st.key];
            const due = !ts && isStageDue(r.id, idx, now);
            const cls = ts ? "checked" : due ? "due" : "";
            return `<button class="ebb-m-pill ${cls}" data-ebb-wid="${escapeHtml(r.id)}" data-stage-idx="${idx}">${st.label}${ts ? "✓" : due ? "!" : ""}</button>`;
          }).join("");
          return `
            <div class="ebb-m-card ${r.isDerived ? "is-derived" : ""}">
              <div class="ebb-m-top">
                <div class="ebb-m-word-row">
                  <span class="ebb-m-num">${r.isDerived ? "*" : escapeHtml(r.num)}</span>
                  <button class="ebb-word-btn" data-ebb-speak="${escapeHtml(r.word)}">${escapeHtml(r.word)}</button>
                  <span class="ebb-m-ipa">${escapeHtml(r.phonetic || "")}</span>
                </div>
                <button class="ebb-jump-btn" data-ebb-jump="${escapeHtml(r.parentId || r.id)}" title="打开词卡">词卡 ↗</button>
              </div>
              <div class="ebb-m-mean"><span class="mean-span">${escapeHtml(r.meaning || "")}</span></div>
              <div class="ebb-m-stages">${pills}</div>
            </div>`;
        })
        .join("");
    }
    updateGlobalStats();
  }

  function updateCountdownDisplay() {
    const target = new Date(EXAM_TARGET_ISO).getTime();
    const diff = Math.max(0, target - Date.now());
    const days = Math.floor(diff / (24 * 3600 * 1000));
    const hours = Math.floor((diff % (24 * 3600 * 1000)) / (3600 * 1000));
    const mins = Math.floor((diff % (3600 * 1000)) / (60 * 1000));
    if (els.sidebarCountdownText) {
      els.sidebarCountdownText.textContent = diff <= 0 ? "考场必胜！" : `${days} 天`;
    }
    if (els.heroCountdownClock) {
      els.heroCountdownClock.textContent = diff <= 0 ? "🎉 决战时刻 · 稳过六级！" : `${days} 天 ${String(hours).padStart(2, "0")} 小时 ${String(mins).padStart(2, "0")} 分`;
    }
  }

  function switchPlannerSub(sub) {
    state.activePlannerSub = sub;
    document.querySelectorAll(".p-subtab").forEach((b) => b.classList.toggle("active", b.dataset.psub === sub));
    els.plannerSubSprint.classList.toggle("hidden", sub !== "sprint");
    els.plannerSubExam.classList.toggle("hidden", sub !== "exam");
    els.plannerSubOfficial.classList.toggle("hidden", sub !== "official");
  }

  function renderSprintCalendar() {
    if (!els.sprintDaysContainer) return;
    const tk = todayKey();
    els.sprintDaysContainer.innerHTML = SPRINT_PHASES.map((phase) => {
      const cardsHtml = phase.days
        .map((d) => {
          const isToday = d.date === tk;
          const doneCnt = d.tasks.filter((t) => state.progress.planChecklist?.[t.id]).length;
          const tasksHtml = d.tasks
            .map((t) => {
              const checked = Boolean(state.progress.planChecklist?.[t.id]);
              return `
                <label class="day-task-item ${checked ? "done" : ""}">
                  <input type="checkbox" data-plan-task="${t.id}" ${checked ? "checked" : ""} />
                  <span>${escapeHtml(t.text)}</span>
                </label>`;
            })
            .join("");
          const jumpsHtml = (d.jumps || [])
            .map((j) => {
              if (j.unit) {
                return `<button class="jump-chip" data-sprint-unit="${j.unit}">${escapeHtml(j.label)}</button>`;
              }
              return `<button class="jump-chip blue" data-sprint-action="${j.action}">${escapeHtml(j.label)}</button>`;
            })
            .join("");

          const badgeText = d.isExam ? "🎯 考试日" : isToday ? "🔥 TODAY 今日作战" : `Day ${d.day} · ${doneCnt}/${d.tasks.length}`;
          return `
            <div class="day-card ${isToday ? "is-today" : ""} ${d.isExam ? "is-exam" : ""}">
              <div class="day-card-head">
                <div class="day-date">${escapeHtml(d.label)}</div>
                <span class="day-badge">${badgeText}</span>
              </div>
              <div class="day-tasks">${tasksHtml}</div>
              <div class="day-jumps">${jumpsHtml}</div>
            </div>`;
        })
        .join("");

      return `
        <div class="phase-block">
          <div class="phase-header">
            <div>
              <div class="phase-title">${escapeHtml(phase.title)}</div>
              <div class="phase-desc">${escapeHtml(phase.desc)}</div>
            </div>
          </div>
          <div class="sprint-day-grid">${cardsHtml}</div>
        </div>`;
    }).join("");
  }

  function renderCardEbbStrip(wordItem) {
    if (!els.cardEbbStrip) return;
    if (!wordItem || !state.ebbItemById.has(wordItem.id)) {
      els.cardEbbStrip.classList.add("hidden");
      return;
    }
    const now = Date.now();
    const rec = state.progress.ebbRecords?.[wordItem.id] || {};
    els.cardEbbStrip.classList.remove("hidden");
    els.cardEbbStrip.innerHTML = EBB_STAGES.map((st, idx) => {
      const done = Boolean(rec[st.key]);
      const due = !done && isStageDue(wordItem.id, idx, now);
      const cls = done ? "done" : due ? "due" : "";
      return `<button class="mini-ebb-dot ${cls}" data-card-ebb-stage="${idx}" title="点击切换 ${st.label} 打卡">${done ? "✓" : due ? "⏰" : ""}${st.label}</button>`;
    }).join("");
  }

  function loadLesson(unitNum, lessonNum, { index = null, autoSpeak = true, forceIncludeDerived = null } = {}) {
    const meta = getLessonMeta(unitNum, lessonNum);
    if (!meta) return;
    state.mode = "lesson";
    state.currentUnit = unitNum;
    state.currentLesson = lessonNum;
    const useDerived =
      meta.part === 1 &&
      (forceIncludeDerived !== null ? forceIncludeDerived : Boolean(state.progress.settings.includeDerived));
    const posKey = `u${unitNum}_l${lessonNum}`;
    state.activeQueue = useDerived
      ? (state.ebbLessonItems.get(posKey) || meta.lessonObj.words).slice()
      : meta.lessonObj.words.map((w) => state.wordById.get(w.id) || w);

    const targetIdx = index !== null && index !== undefined ? index : (state.progress.lessonPositions?.[posKey] ?? 0);
    state.currentIndex = Math.max(0, Math.min(targetIdx, Math.max(0, state.activeQueue.length - 1)));
    state.roundNum = 1;
    state.roundFuzzyIds = new Set();
    state.roundMasteredIds = new Set();
    state.completedScreen = false;
    state.progress.lastLoc = { unit: unitNum, lesson: lessonNum, index: state.currentIndex };
    state.progress.lessonPositions[posKey] = state.currentIndex;
    saveProgressSoon();

    switchSidebarTab(meta.part === 1 ? "part1" : "part2");
    switchMainView("study");
    renderSidebarTrees();
    renderCurrentCard({ autoSpeak });
  }

  function startDrillQueue(mode, title, words) {
    stopAllAudio();
    switchMainView("study");
    state.mode = mode;
    state.activeQueue = words;
    state.currentIndex = 0;
    state.roundNum = 1;
    state.roundFuzzyIds = new Set();
    state.roundMasteredIds = new Set();
    state.completedScreen = false;
    renderSidebarTrees();
    if (!words.length) {
      els.wordCard.classList.add("hidden");
      els.completePanel.classList.add("hidden");
      els.emptyQueuePanel.classList.remove("hidden");
      els.emptyQueueTitle.textContent = title;
      els.crumbLesson.textContent = title;
      els.crumbCluster.classList.add("hidden");
      els.btnMindmap.classList.add("hidden");
      return;
    }
    renderCurrentCard({ autoSpeak: true });
  }

  function renderCurrentCard({ autoSpeak = true } = {}) {
    els.loadingState.classList.add("hidden");
    els.emptyQueuePanel.classList.add("hidden");

    if (state.completedScreen) {
      renderCompleteScreen();
      return;
    }

    els.completePanel.classList.add("hidden");
    const w = state.activeQueue[state.currentIndex];
    if (!w) {
      els.wordCard.classList.add("hidden");
      return;
    }

    els.wordCard.classList.remove("hidden");
    state.maskRevealed = false;

    const total = state.activeQueue.length;
    const isPart2 = w._part === 2 || (!w.exampleEn && !w.tip);
    els.wordCard.classList.toggle("part2-mode", isPart2);

    // Topbar breadcrumbs
    if (state.mode === "lesson") {
      els.crumbLesson.textContent = `Unit ${state.currentUnit} · Lesson ${state.currentLesson}`;
      state.progress.lastLoc = { unit: state.currentUnit, lesson: state.currentLesson, index: state.currentIndex };
      if (!state.progress.lessonPositions) state.progress.lessonPositions = {};
      state.progress.lessonPositions[`u${state.currentUnit}_l${state.currentLesson}`] = state.currentIndex;
      saveProgressSoon();
    } else if (state.mode === "fuzzy_drill") {
      els.crumbLesson.textContent = "模糊 / 错词回炉本";
    } else if (state.mode === "due_drill") {
      els.crumbLesson.textContent = "⏰ 艾宾浩斯到期复习";
    } else {
      els.crumbLesson.textContent = "我的生词收藏夹";
    }

    if (w.clusterId || w.clusterTitle) {
      els.crumbCluster.textContent = `词以群记 ${w.clusterId || ""} ${w.clusterTitle || ""}`.trim();
      els.crumbCluster.classList.remove("hidden");
    } else {
      els.crumbCluster.classList.add("hidden");
    }

    if (w.mindmap) {
      els.btnMindmap.classList.remove("hidden");
    } else {
      els.btnMindmap.classList.add("hidden");
    }

    // Progress bar
    const pos = state.currentIndex + 1;
    els.progressPos.textContent = `${pos} / ${total}`;
    els.lessonProgressBar.style.width = `${Math.round((pos / total) * 100)}%`;
    els.roundBadge.classList.toggle("hidden", state.roundNum <= 1);
    els.roundBadge.textContent = `回炉第 ${state.roundNum} 轮`;

    const mCount = state.activeQueue.filter((item) => state.progress.statuses[item.id] === "mastered").length;
    const fCount = state.activeQueue.filter((item) => state.progress.statuses[item.id] === "fuzzy").length;
    els.lessonMasteredCount.textContent = String(mCount);
    els.lessonFuzzyCount.textContent = String(fCount);

    // Card header
    els.cardNum.textContent = w.num || String(pos).padStart(2, "0");
    els.cardWord.textContent = w.word;
    els.cardPhonetic.textContent = w.phonetic || "";
    els.cardFlames.textContent = "🔥".repeat(Math.max(1, Math.min(3, w.freq || 1)));
    els.cardFlames.classList.toggle("hidden", isPart2);

    const isFav = Boolean(state.progress.favorites[w.id]);
    els.btnFavorite.textContent = isFav ? "★" : "☆";
    els.btnFavorite.classList.toggle("starred", isFav);

    const st = state.progress.statuses[w.id];
    if (st === "mastered") {
      els.cardStatusPill.textContent = "已记住";
      els.cardStatusPill.className = "status-pill mastered";
    } else if (st === "fuzzy") {
      els.cardStatusPill.textContent = "模糊";
      els.cardStatusPill.className = "status-pill fuzzy";
    } else {
      els.cardStatusPill.className = "status-pill hidden";
    }

    // Meaning
    els.cardMeaning.textContent = w.meaning || "（暂无释义）";

    // Tip
    if (w.tip) {
      els.tipWrap.classList.remove("hidden");
      els.tipTypePill.textContent = w.tipType || "巧记";
      els.cardTip.textContent = w.tip;
    } else {
      els.tipWrap.classList.add("hidden");
    }

    // Example
    if (w.exampleEn) {
      els.exampleWrap.classList.remove("hidden");
      els.cardExEn.innerHTML = highlightTargetWord(w.exampleEn, w.word);
      els.cardExCn.textContent = w.exampleCn || "";
    } else {
      els.exampleWrap.classList.add("hidden");
    }

    // Derivations
    if (w.derivations && w.derivations.length) {
      els.derivWrap.classList.remove("hidden");
      els.cardDerivs.innerHTML = w.derivations
        .map(
          (dv) => `
          <div class="deriv-item" data-speak-word="${escapeHtml(dv.word)}" title="点击朗读 ${escapeHtml(dv.word)}">
            <span class="deriv-word">${escapeHtml(dv.word)}</span>
            <span class="deriv-ipa">${escapeHtml(dv.phonetic || "")}</span>
            <span class="deriv-meaning">${escapeHtml(dv.meaning || "")}</span>
            <span class="deriv-spk">🔊</span>
          </div>`
        )
        .join("");
    } else {
      els.derivWrap.classList.add("hidden");
      els.cardDerivs.innerHTML = "";
    }

    els.cardPageRef.textContent = w.bookPage ? `原书第 ${String(w.bookPage).padStart(3, "0")} 页` : "";
    els.cardPartTag.textContent = w.isDerived
      ? `★ 扩展词 · 源自 ${w.parentWord || ""}`
      : isPart2
        ? "Part 02 · 词以序记"
        : "Part 01 · 词以群记";
    renderCardEbbStrip(w);

    applyMaskVisuals();
    prefetchUpcoming();

    if (autoSpeak && state.progress.settings.autoPlay) {
      playSequence(w, { includeExample: !state.progress.settings.maskMode });
    } else {
      stopAllAudio();
    }
  }

  function applyMaskVisuals() {
    const w = state.activeQueue[state.currentIndex];
    const hasExample = Boolean(w && w.exampleEn && w.exampleEn.trim());
    const masked = state.progress.settings.maskMode && !state.maskRevealed;
    els.cardMeaning.classList.toggle("masked", masked);
    els.maskCover.classList.toggle("hidden", !masked);
    els.tipWrap.classList.toggle("masked", masked);
    els.cardExCn.classList.toggle("masked", masked);
    if (masked) {
      els.replayBtnLabel.textContent = hasExample ? "揭晓答案 & 播例句" : "揭晓释义";
      els.btnRevealMask.innerHTML = hasExample
        ? "按 <kbd>Space</kbd> 或点击揭晓答案 &amp; 播放例句"
        : "按 <kbd>Space</kbd> 或点击揭晓释义";
    } else {
      els.replayBtnLabel.textContent = hasExample ? "重播 (词 + 例句)" : "重播单词";
    }
  }

  function revealMaskAndSpeak() {
    if (!state.progress.settings.maskMode || state.maskRevealed) return;
    state.maskRevealed = true;
    applyMaskVisuals();
    const w = state.activeQueue[state.currentIndex];
    if (w && w.exampleEn && state.progress.settings.playExample) {
      playSentenceOnly(w.exampleEn);
    }
  }

  function markAndNext(status) {
    if (state.completedScreen || !state.activeQueue.length) return;
    const w = state.activeQueue[state.currentIndex];
    if (!w) return;

    state.progress.statuses[w.id] = status;
    if (!state.progress.dailyStats) state.progress.dailyStats = {};
    const dk = todayKey();
    const curDay = state.progress.dailyStats[dk] || { reviewed: 0, mastered: 0, fuzzy: 0 };
    curDay.reviewed += 1;
    if (status === "fuzzy") {
      curDay.fuzzy += 1;
      state.roundFuzzyIds.add(w.id);
      state.roundMasteredIds.delete(w.id);
    } else {
      curDay.mastered += 1;
      state.roundMasteredIds.add(w.id);
      state.roundFuzzyIds.delete(w.id);
      autoTickEbbStage(w.id);
    }
    state.progress.dailyStats[dk] = curDay;
    saveProgressSoon();
    renderSidebarTrees();
    advanceOnly();
  }

  function advanceOnly() {
    if (state.currentIndex + 1 < state.activeQueue.length) {
      state.currentIndex += 1;
      renderCurrentCard({ autoSpeak: true });
    } else {
      stopAllAudio();
      state.completedScreen = true;
      renderCompleteScreen();
    }
  }

  function goPrev() {
    if (state.completedScreen) {
      state.completedScreen = false;
      state.currentIndex = Math.max(0, state.activeQueue.length - 1);
      renderCurrentCard({ autoSpeak: true });
      return;
    }
    if (state.currentIndex > 0) {
      state.currentIndex -= 1;
      renderCurrentCard({ autoSpeak: true });
    }
  }

  function renderCompleteScreen() {
    els.wordCard.classList.add("hidden");
    els.completePanel.classList.remove("hidden");

    const total = state.activeQueue.length;
    const fuzzyList = state.activeQueue.filter((w) => state.roundFuzzyIds.has(w.id) || state.progress.statuses[w.id] === "fuzzy");
    const fuzzyCount = state.roundFuzzyIds.size;
    const masteredCount = Math.max(0, total - fuzzyCount);
    const acc = total > 0 ? Math.round((masteredCount / total) * 100) : 100;

    els.completeTitle.textContent =
      state.mode === "lesson"
        ? `Unit ${state.currentUnit} · Lesson ${state.currentLesson} 刷完啦！`
        : "本轮专项复习已完成！";
    els.completeSubtitle.textContent =
      fuzzyCount > 0
        ? `本轮还有 ${fuzzyCount} 个模糊词，建议趁热回炉巩固一遍！`
        : "全部掌握！手速与记忆效率拉满，继续下一课吧！";

    els.statTotal.textContent = String(total);
    els.statMastered.textContent = String(masteredCount);
    els.statFuzzy.textContent = String(fuzzyCount);
    els.statAccuracy.textContent = `${acc}%`;

    const reviewTargetCount = fuzzyCount > 0 ? fuzzyCount : fuzzyList.length;
    els.fuzzyRoundCount.textContent = String(reviewTargetCount);
    els.btnReviewRound.classList.toggle("hidden", reviewTargetCount === 0);

    const hasNext = state.mode === "lesson" && getNextLessonMeta() !== null;
    els.btnNextLesson.classList.toggle("hidden", !hasNext);
  }

  function startFuzzyRound() {
    const targetIds = state.roundFuzzyIds.size
      ? state.roundFuzzyIds
      : new Set(state.activeQueue.filter((w) => state.progress.statuses[w.id] === "fuzzy").map((w) => w.id));
    const subQueue = state.activeQueue.filter((w) => targetIds.has(w.id));
    if (!subQueue.length) return;
    state.activeQueue = subQueue;
    state.currentIndex = 0;
    state.roundNum += 1;
    state.roundFuzzyIds = new Set();
    state.roundMasteredIds = new Set();
    state.completedScreen = false;
    renderCurrentCard({ autoSpeak: true });
  }

  function getNextLessonMeta() {
    const idx = state.lessonList.findIndex((x) => x.unit === state.currentUnit && x.lesson === state.currentLesson);
    if (idx >= 0 && idx + 1 < state.lessonList.length) {
      return state.lessonList[idx + 1];
    }
    return null;
  }

  function goToNextLesson() {
    const next = getNextLessonMeta();
    if (next) {
      loadLesson(next.unit, next.lesson, { index: 0, autoSpeak: true });
    }
  }

  function restartCurrentQueue() {
    state.currentIndex = 0;
    state.roundNum = 1;
    state.roundFuzzyIds = new Set();
    state.roundMasteredIds = new Set();
    state.completedScreen = false;
    renderCurrentCard({ autoSpeak: true });
  }

  function toggleFavorite() {
    const w = state.activeQueue[state.currentIndex];
    if (!w) return;
    if (state.progress.favorites[w.id]) {
      delete state.progress.favorites[w.id];
    } else {
      state.progress.favorites[w.id] = true;
    }
    saveProgressSoon();
    updateGlobalStats();
    const isFav = Boolean(state.progress.favorites[w.id]);
    els.btnFavorite.textContent = isFav ? "★" : "☆";
    els.btnFavorite.classList.toggle("starred", isFav);
  }

  function applyLayoutAreaSettings() {
    const s = state.progress.settings;
    const mode = s.stageWidthMode || "wide";
    const px = Math.max(720, Math.min(1600, Number(s.stageWidthPx) || 1060));
    const scalePct = Math.max(90, Math.min(125, Number(s.cardScale) || 100));
    const preset = WIDTH_PRESETS[mode];
    const cardMax = preset ? preset.card : `${px}px`;
    const wsMax = preset ? preset.ws : `${Math.min(1800, px + 340)}px`;

    const rootStyle = document.documentElement.style;
    rootStyle.setProperty("--stage-card-max", cardMax);
    rootStyle.setProperty("--stage-ws-max", wsMax);
    rootStyle.setProperty("--card-scale", String(scalePct / 100));

    const btnW = $("btnWidthPreset");
    if (btnW) {
      btnW.textContent = preset ? `↔ ${preset.label}` : `↔ ${px}px`;
    }
    const pills = $("widthPresetPills");
    if (pills) {
      pills.querySelectorAll("[data-width-mode]").forEach((b) => {
        b.classList.toggle("active", b.dataset.widthMode === mode);
      });
    }
    const widthSlider = $("setStageWidth");
    const widthVal = $("stageWidthVal");
    if (widthSlider) widthSlider.value = String(preset ? preset.px : px);
    if (widthVal) widthVal.textContent = mode === "full" ? "96% 铺满" : `${preset ? preset.px : px}px`;

    const scaleSlider = $("setCardScale");
    const scaleVal = $("cardScaleVal");
    if (scaleSlider) scaleSlider.value = String(scalePct);
    if (scaleVal) scaleVal.textContent = `${scalePct}%`;
  }

  function syncSettingsUI() {
    const s = state.progress.settings;
    els.btnMaskMode.classList.toggle("active", s.maskMode);
    els.btnAutoAdvance.classList.toggle("active", s.autoAdvance);
    els.btnAccentToggle.textContent = s.accent === "uk" ? "🇬🇧 英音" : "🇺🇸 美音";
    els.btnSpeedToggle.textContent = `${Number(s.rate).toFixed(s.rate % 1 === 0 ? 1 : 2)}x`;
    els.btnAutoPlayToggle.textContent = `自动出声: ${s.autoPlay ? "开" : "关"}`;
    els.btnAutoPlayToggle.classList.toggle("active", s.autoPlay);

    $("setAccent").value = s.accent;
    $("setVoice").value = s.voice;
    $("setRate").value = String(s.rate);
    $("setWordRepeat").value = String(s.wordRepeat);
    $("setWordPause").value = String(s.wordPauseMs);
    $("setAutoNextPause").value = String(s.autoNextPauseMs);
    $("setPart2AutoNext").value = String(s.part2AutoNextMs ?? 300);
    $("setAutoPlay").checked = Boolean(s.autoPlay);
    $("setPlayExample").checked = Boolean(s.playExample);
    if (els.chkIncludeDerived) els.chkIncludeDerived.checked = Boolean(s.includeDerived);
    applyLayoutAreaSettings();
    updateOtaUI();
  }

  // Modals
  function anyModalOpen() {
    return (
      !els.mindmapModal.classList.contains("hidden") ||
      !els.settingsModal.classList.contains("hidden") ||
      !els.shortcutsModal.classList.contains("hidden")
    );
  }

  function closeAllModals() {
    els.mindmapModal.classList.add("hidden");
    els.settingsModal.classList.add("hidden");
    els.shortcutsModal.classList.add("hidden");
  }

  function openMindmapModal() {
    const w = state.activeQueue[state.currentIndex];
    if (!w || !w.mindmap) return;
    els.mindmapModalTitle.textContent = `词以群记 ${w.clusterId || ""} ${w.clusterTitle || ""} · 思维导图`.trim();
    els.mindmapModalImg.src = w.mindmap;
    els.mindmapModal.classList.remove("hidden");
  }

  // Global Search
  function handleSearchInput() {
    const q = els.searchInput.value.trim().toLowerCase();
    if (!q) {
      els.searchResults.classList.add("hidden");
      els.searchResults.innerHTML = "";
      return;
    }
    const matches = [];
    for (const w of state.wordById.values()) {
      if (
        w.word.toLowerCase().includes(q) ||
        (w.meaning && w.meaning.toLowerCase().includes(q)) ||
        (w.derivations && w.derivations.some((d) => d.word.toLowerCase().includes(q)))
      ) {
        matches.push(w);
        if (matches.length >= 35) break;
      }
    }
    if (!matches.length) {
      els.searchResults.innerHTML = `<div class="sr-item"><span class="sr-meaning">未找到匹配的单词或释义</span></div>`;
    } else {
      els.searchResults.innerHTML = matches
        .map(
          (m) => `
          <div class="sr-item" data-jump-id="${escapeHtml(m.id)}">
            <div>
              <span class="sr-word">${escapeHtml(m.word)}</span>
              <span class="sr-meaning"> ${escapeHtml(m.meaning || "")}</span>
            </div>
            <span class="sr-loc">U${m._unit}·L${m._lesson}</span>
          </div>`
        )
        .join("");
    }
    els.searchResults.classList.remove("hidden");
  }

  function jumpToWordById(wid) {
    const item = state.wordById.get(wid);
    if (!item) return;
    const meta = getLessonMeta(item._unit, item._lesson);
    if (!meta) return;
    const idx = meta.lessonObj.words.findIndex((x) => x.id === wid);
    els.searchResults.classList.add("hidden");
    els.searchInput.blur();
    loadLesson(item._unit, item._lesson, { index: Math.max(0, idx), autoSpeak: true });
  }

  // Event Wiring
  function bindEvents() {
    // Sidebar tabs & Countdown jump
    document.querySelectorAll(".part-tab").forEach((btn) => {
      btn.addEventListener("click", () => switchSidebarTab(btn.dataset.tab));
    });
    if (els.btnCountdownPill) {
      els.btnCountdownPill.addEventListener("click", () => switchSidebarTab("planner"));
    }
    if (els.chkIncludeDerived) {
      els.chkIncludeDerived.addEventListener("change", () => {
        els.chkIncludeDerived.blur();
        state.progress.settings.includeDerived = els.chkIncludeDerived.checked;
        saveProgressSoon();
        if (state.mode === "lesson" && state.currentUnit <= 10) {
          loadLesson(state.currentUnit, state.currentLesson, { index: 0, autoSpeak: false });
        }
      });
    }

    // Unit & lesson clicks (delegated)
    [els.unitTreePart1, els.unitTreePart2].forEach((tree) => {
      tree.addEventListener("click", (e) => {
        const hdr = e.target.closest(".unit-header");
        if (hdr) {
          hdr.parentElement.classList.toggle("open");
          return;
        }
        const lBtn = e.target.closest(".lesson-item");
        if (lBtn) {
          loadLesson(Number(lBtn.dataset.unit), Number(lBtn.dataset.lesson), { autoSpeak: true });
        }
      });
    });

    // Sidebar collapse buttons across all workspaces
    document.querySelectorAll(".js-toggle-sidebar").forEach((b) => {
      b.addEventListener("click", () => els.sidebar.classList.toggle("collapsed"));
    });

    // Ebbinghaus sidebar & workspace interactions
    const launchDueDrill = () => {
      const due = getAllDueEbbItems();
      startDrillQueue("due_drill", "⏰ 艾宾浩斯到期复习", due);
    };
    $("btnDrillDueSidebar").addEventListener("click", launchDueDrill);
    els.btnEbbDrillDue.addEventListener("click", launchDueDrill);
    els.btnEbbBrushLesson.addEventListener("click", () => {
      loadLesson(state.ebbViewUnit, state.ebbViewLesson, { index: 0, autoSpeak: true, forceIncludeDerived: true });
    });
    els.btnEbbSave.addEventListener("click", () => saveProgressNow({ showToast: true }));
    els.btnEbbBack.addEventListener("click", () => switchSidebarTab(state.currentUnit <= 10 ? "part1" : "part2"));

    els.ebbUnitList.addEventListener("click", (e) => {
      const btn = e.target.closest(".ebb-unit-btn");
      if (btn) {
        state.ebbViewUnit = Number(btn.dataset.ebbUnit);
        state.ebbViewLesson = 1;
        renderEbbUnitNav();
        renderEbbWorkbookTable();
      }
    });
    els.ebbUnitSelect.addEventListener("change", () => {
      state.ebbViewUnit = Number(els.ebbUnitSelect.value);
      renderEbbUnitNav();
      renderEbbWorkbookTable();
    });
    els.ebbLessonSelect.addEventListener("change", () => {
      state.ebbViewLesson = Number(els.ebbLessonSelect.value);
      renderEbbWorkbookTable();
    });
    document.querySelectorAll(".ebb-filter").forEach((b) => {
      b.addEventListener("click", () => {
        state.ebbFilter = b.dataset.filter;
        document.querySelectorAll(".ebb-filter").forEach((x) => x.classList.toggle("active", x === b));
        renderEbbWorkbookTable();
      });
    });
    els.btnEbbMaskCn.addEventListener("click", () => {
      state.ebbMaskCn = !state.ebbMaskCn;
      renderEbbWorkbookTable();
    });
    els.btnEbbMarkFirstAll.addEventListener("click", () => {
      const rows = state.ebbLessonItems.get(`u${state.ebbViewUnit}_l${state.ebbViewLesson}`) || [];
      if (!state.progress.ebbRecords) state.progress.ebbRecords = {};
      const now = Date.now();
      let added = 0;
      for (const r of rows) {
        const rec = state.progress.ebbRecords[r.id] || {};
        if (!rec.s0) {
          rec.s0 = now;
          state.progress.ebbRecords[r.id] = rec;
          added++;
        }
      }
      renderEbbUnitNav();
      renderEbbWorkbookTable();
      saveProgressSoon();
      showToast(`✓ 已为本课 ${added} 个单词打上「首次学习」卡，5分钟后将自动提醒复习`);
    });
    const handleEbbClick = (e) => {
      const spk = e.target.closest(".ebb-word-btn");
      if (spk && spk.dataset.ebbSpeak) {
        playWordOnly(spk.dataset.ebbSpeak);
        return;
      }
      const jmp = e.target.closest(".ebb-jump-btn");
      if (jmp && jmp.dataset.ebbJump) {
        jumpToWordById(jmp.dataset.ebbJump);
        return;
      }
      const cell = e.target.closest("[data-ebb-wid][data-stage-idx]");
      if (cell) {
        const wid = cell.dataset.ebbWid;
        const idx = Number(cell.dataset.stageIdx);
        const key = EBB_STAGES[idx].key;
        if (!state.progress.ebbRecords) state.progress.ebbRecords = {};
        const rec = state.progress.ebbRecords[wid] || {};
        if (rec[key]) {
          delete rec[key];
        } else {
          rec[key] = Date.now();
          if (idx > 0 && !rec.s0) rec.s0 = Date.now();
        }
        state.progress.ebbRecords[wid] = rec;
        renderEbbUnitNav();
        renderEbbWorkbookTable();
        saveProgressSoon();
      }
    };
    els.ebbTableBody.addEventListener("click", handleEbbClick);
    if (els.ebbMobileCards) els.ebbMobileCards.addEventListener("click", handleEbbClick);

    // Card footer inline Ebbinghaus stage toggle
    els.cardEbbStrip.addEventListener("click", (e) => {
      const dot = e.target.closest(".mini-ebb-dot");
      const w = state.activeQueue[state.currentIndex];
      if (!dot || !w) return;
      const idx = Number(dot.dataset.cardEbbStage);
      const key = EBB_STAGES[idx].key;
      if (!state.progress.ebbRecords) state.progress.ebbRecords = {};
      const rec = state.progress.ebbRecords[w.id] || {};
      if (rec[key]) delete rec[key];
      else {
        rec[key] = Date.now();
        if (idx > 0 && !rec.s0) rec.s0 = Date.now();
      }
      state.progress.ebbRecords[w.id] = rec;
      renderCardEbbStrip(w);
      updateGlobalStats();
      saveProgressSoon();
    });

    // Planner subtabs & interactions
    document.querySelectorAll(".p-subtab").forEach((b) => {
      b.addEventListener("click", () => switchPlannerSub(b.dataset.psub));
    });
    document.querySelectorAll("[data-planner-tab]").forEach((b) => {
      b.addEventListener("click", () => {
        switchMainView("planner");
        switchPlannerSub(b.dataset.plannerTab);
      });
    });
    els.btnPlannerSave.addEventListener("click", () => saveProgressNow({ showToast: true }));
    els.btnPlannerBack.addEventListener("click", () => switchSidebarTab(state.currentUnit <= 10 ? "part1" : "part2"));
    els.sprintDaysContainer.addEventListener("change", (e) => {
      const inp = e.target.closest("input[data-plan-task]");
      if (!inp) return;
      const tid = inp.dataset.planTask;
      if (!state.progress.planChecklist) state.progress.planChecklist = {};
      if (inp.checked) state.progress.planChecklist[tid] = true;
      else delete state.progress.planChecklist[tid];
      renderSprintCalendar();
      updateGlobalStats();
      saveProgressSoon();
    });
    const handleSprintAction = (act) => {
      if (!act) return;
      if (act === "ebb") switchSidebarTab("ebb");
      else if (act === "due") launchDueDrill();
      else if (act === "fuzzy") $("btnDrillFuzzy").click();
      else if (act === "fav") $("btnDrillFav").click();
      else if (act === "exam") switchPlannerSub("exam");
      else if (act.startsWith("exam:")) {
        const target = act.slice(5);
        switchSidebarTab("exam", target);
      } else if (act.startsWith("writing") || act.startsWith("listening") || act.startsWith("reading")) {
        const [mod, sub] = act.split(":");
        switchSidebarTab(mod, sub || null);
      }
    };
    els.plannerWorkspace.addEventListener("click", (e) => {
      const uBtn = e.target.closest("[data-sprint-unit]");
      if (uBtn) {
        loadLesson(Number(uBtn.dataset.sprintUnit), 1, { autoSpeak: true });
        return;
      }
      const aBtn = e.target.closest("[data-sprint-action]");
      if (aBtn) handleSprintAction(aBtn.dataset.sprintAction);
    });

    // Review Drills
    $("btnDrillFuzzy").addEventListener("click", () => {
      const words = Array.from(state.wordById.values()).filter((w) => state.progress.statuses[w.id] === "fuzzy");
      startDrillQueue("fuzzy_drill", "模糊 / 错词回炉本", words);
    });
    $("btnDrillFav").addEventListener("click", () => {
      const words = Array.from(state.wordById.values()).filter((w) => state.progress.favorites[w.id]);
      startDrillQueue("fav_drill", "我的生词收藏夹", words);
    });
    els.btnBackToStudy.addEventListener("click", () => {
      const loc = state.progress.lastLoc || { unit: 1, lesson: 1, index: 0 };
      loadLesson(loc.unit, loc.lesson, { index: loc.index, autoSpeak: true });
    });

    // Search
    els.searchInput.addEventListener("input", handleSearchInput);
    els.searchInput.addEventListener("focus", () => {
      if (els.searchInput.value.trim()) handleSearchInput();
    });
    els.searchResults.addEventListener("click", (e) => {
      const row = e.target.closest(".sr-item");
      if (row && row.dataset.jumpId) jumpToWordById(row.dataset.jumpId);
    });
    document.addEventListener("click", (e) => {
      if (!e.target.closest(".search-wrap")) els.searchResults.classList.add("hidden");
    });

    // Topbar & Dock Buttons
    els.btnToggleSidebar.addEventListener("click", () => els.sidebar.classList.toggle("collapsed"));
    els.btnMindmap.addEventListener("click", openMindmapModal);
    els.btnMaskMode.addEventListener("click", () => {
      state.progress.settings.maskMode = !state.progress.settings.maskMode;
      syncSettingsUI();
      applyMaskVisuals();
      saveProgressSoon();
    });
    els.btnAutoAdvance.addEventListener("click", () => {
      state.progress.settings.autoAdvance = !state.progress.settings.autoAdvance;
      syncSettingsUI();
      saveProgressSoon();
    });
    els.btnSaveProgress.addEventListener("click", async () => {
      await saveProgressNow({ showToast: true });
      if (isAndroidApp() && lanSyncPref.autoSync) {
        runLanSync({ silent: true });
      }
    });
    const btnLanSyncTop = $("btnLanSyncTop");
    if (btnLanSyncTop) {
      btnLanSyncTop.addEventListener("click", () => runLanSync({ silent: false }));
    }
    const btnLanSyncNow = $("btnLanSyncNow");
    if (btnLanSyncNow) {
      btnLanSyncNow.addEventListener("click", () => runLanSync({ silent: false }));
    }
    const sidebarSyncStrip = $("sidebarSyncStrip");
    if (sidebarSyncStrip) {
      sidebarSyncStrip.addEventListener("click", () => {
        syncSettingsUI();
        updateLanSyncUI();
        els.settingsModal.classList.remove("hidden");
      });
    }
    const lanPairCodeInput = $("lanPairCodeInput");
    if (lanPairCodeInput) {
      const savePair = () => {
        const cleaned = cleanSixDigits(lanPairCodeInput.value);
        if (lanPairCodeInput.value !== cleaned) lanPairCodeInput.value = cleaned;
        lanSyncPref.pairCode = cleaned;
        saveLanSyncPref();
        renderSixDigitTiles($("lanMobilePairDigits"), cleaned);
        updateLanSyncUI();
        // Auto-sync immediately once all 6 digits are typed!
        if (cleaned.length === 6 && isAndroidApp()) {
          runLanSync({ silent: false });
        }
      };
      lanPairCodeInput.addEventListener("input", savePair);
      lanPairCodeInput.addEventListener("change", savePair);
    }
    const btnLanDiscover = $("btnLanDiscover");
    if (btnLanDiscover) {
      btnLanDiscover.addEventListener("click", async () => {
        const pairCode = cleanSixDigits(lanSyncPref.pairCode || $("lanPairCodeInput")?.value || "");
        if (pairCode.length !== 6) {
          updateLanSyncUI("🔒 请先输入完整的 6 位数字配对码");
          showToast("🔒 请先输入电脑上的 6 位数字配对码", true);
          return;
        }
        lanSyncPref.pairCode = pairCode;
        saveLanSyncPref();
        updateLanSyncUI(`🔍 正在同 Wi-Fi 搜寻配对码 ${pairCode.slice(0, 3)} ${pairCode.slice(3)} 对应的电脑…`);
        const found = await androidDiscoverDesktop(pairCode);
        if (found && found.url) {
          lanSyncPref.url = found.url;
          if (found.wifiName) lanSyncPref.wifiName = found.wifiName;
          if (found.host) lanSyncPref.hostName = found.host;
          saveLanSyncPref();
          updateLanSyncUI(`✓ 已匹配到你的电脑${found.wifiName ? ` (${found.wifiName})` : ""}，开始同步…`);
          showToast(`✓ 已匹配到电脑，正在双向同步…`);
          runLanSync({ silent: false });
        } else {
          updateLanSyncUI("⚠ 未搜到该配对码对应的电脑，请确认手机与电脑连接同一个 Wi-Fi");
          showToast("⚠ 未搜到电脑，请核对 6 位数字与 Wi-Fi", true);
        }
      });
    }
    const btnCopyLanPair = $("btnCopyLanPair");
    if (btnCopyLanPair) {
      btnCopyLanPair.addEventListener("click", () => {
        const txt = cleanSixDigits($("lanDesktopPairCode")?.textContent || "");
        if (txt.length !== 6) return;
        if (navigator.clipboard && navigator.clipboard.writeText) {
          navigator.clipboard.writeText(txt).then(() => showToast(`📋 已复制 6 位数字配对码：${txt}`)).catch(() => {});
        }
      });
    }
    const btnResetLanPair = $("btnResetLanPair");
    if (btnResetLanPair) {
      btnResetLanPair.addEventListener("click", async () => {
        if (!confirm("更换新的 6 位数字配对码后，手机端需输入新数字重新绑定。确定更换？")) return;
        try {
          const r = await fetch("/api/sync/reset-code", { method: "POST", headers: { "Content-Type": "application/json" }, body: "{}" });
          if (r.ok) {
            const d = await r.json();
            updateLanSyncUI();
            showToast(`🔄 已生成新 6 位数字配对码：${d.pairCode}`);
          }
        } catch (_) {}
      });
    }
    const lanSyncUrlInput = $("lanSyncUrlInput");
    if (lanSyncUrlInput) {
      lanSyncUrlInput.addEventListener("change", () => {
        lanSyncPref.url = lanSyncUrlInput.value.trim();
        saveLanSyncPref();
      });
    }
    const chkLanAutoSync = $("chkLanAutoSync");
    if (chkLanAutoSync) {
      chkLanAutoSync.addEventListener("change", () => {
        lanSyncPref.autoSync = chkLanAutoSync.checked;
        saveLanSyncPref();
      });
    }
    const btnCopyLanUrl = $("btnCopyLanUrl");
    if (btnCopyLanUrl) {
      btnCopyLanUrl.addEventListener("click", () => {
        const txt = $("lanDesktopUrlText")?.textContent?.trim() || "";
        if (!txt.startsWith("http")) return;
        if (navigator.clipboard && navigator.clipboard.writeText) {
          navigator.clipboard.writeText(txt).then(() => showToast(`📋 已复制 ${txt}`)).catch(() => {});
        }
      });
    }

    // OTA Auto-Update Panel Events
    const btnOtaDesktopRefresh = $("btnOtaDesktopRefresh");
    if (btnOtaDesktopRefresh) {
      btnOtaDesktopRefresh.addEventListener("click", () => {
        updateOtaUI();
        showToast("🔄 已刷新本机安卓安装包信息");
      });
    }
    document.querySelectorAll("[data-ota-mode]").forEach((btn) => {
      btn.addEventListener("click", () => {
        otaPref.mode = btn.dataset.otaMode === "cloud" ? "cloud" : "lan";
        saveOtaPref();
        otaLatestRelease = null;
        const btnInst = $("btnOtaInstall");
        const relCard = $("otaReleaseCard");
        if (btnInst) btnInst.classList.add("hidden");
        if (relCard) relCard.classList.add("hidden");
        updateOtaUI();
      });
    });
    const otaCloudUrlInput = $("otaCloudUrlInput");
    if (otaCloudUrlInput) {
      otaCloudUrlInput.addEventListener("change", () => {
        otaPref.cloudUrl = otaCloudUrlInput.value.trim();
        saveOtaPref();
      });
    }
    const btnOtaCheck = $("btnOtaCheck");
    if (btnOtaCheck) {
      btnOtaCheck.addEventListener("click", async () => {
        const st = $("otaStatusText");
        const relCard = $("otaReleaseCard");
        const btnInst = $("btnOtaInstall");
        const progWrap = $("otaProgressWrap");
        if (progWrap) progWrap.classList.add("hidden");
        if (relCard) relCard.classList.add("hidden");
        if (btnInst) btnInst.classList.add("hidden");
        otaLatestRelease = null;

        let sourceUrl = "";
        if (otaPref.mode === "cloud") {
          sourceUrl = (otaCloudUrlInput?.value || otaPref.cloudUrl || "").trim();
          otaPref.cloudUrl = sourceUrl;
          saveOtaPref();
          if (!sourceUrl) {
            if (st) st.textContent = "⚠ 请先输入 GitHub 仓库名（如 用户名/CET6-WordFlow）或 version.json 链接";
            showToast("⚠ 请先填写云端更新地址", true);
            return;
          }
        } else {
          sourceUrl = (lanSyncPref.url || "").trim();
          const pairCode = cleanSixDigits(lanSyncPref.pairCode || "");
          if (!sourceUrl && pairCode.length === 6) {
            if (st) st.textContent = "🔍 正在同 Wi-Fi 自动搜寻你的电脑...";
            const found = await androidDiscoverDesktop(pairCode);
            if (found && found.url) {
              sourceUrl = found.url;
              lanSyncPref.url = sourceUrl;
              if (found.wifiName) lanSyncPref.wifiName = found.wifiName;
              if (found.host) lanSyncPref.hostName = found.host;
              saveLanSyncPref();
            }
          }
          if (!sourceUrl) {
            if (st) st.textContent = "⚠ 尚未连接电脑，请先在上方输入电脑 6 位配对码或局域网地址";
            showToast("⚠ 请先绑定电脑再检查局域网更新", true);
            return;
          }
        }

        btnOtaCheck.disabled = true;
        if (st) st.textContent = `🔍 正在从 ${otaPref.mode === "cloud" ? "云端仓库" : "局域网电脑"} 检查最新版本...`;
        const res = await androidCheckAppUpdate(sourceUrl);
        btnOtaCheck.disabled = false;

        if (!res || !res.ok) {
          const msg = res?.error || "检查更新失败，请确认网络或电脑服务已开启";
          if (st) st.textContent = `⚠ ${msg}`;
          showToast(`⚠ ${msg}`, true);
          return;
        }
        if (!res.available) {
          if (st) st.textContent = "ℹ️ 更新源暂时没有提供可用的 APK 文件";
          return;
        }

        const cur = getInstalledAppVersion();
        const isNewer = isRemoteVersionNewer(cur, res);
        const mb = res.apkSize ? `${(Number(res.apkSize) / (1024 * 1024)).toFixed(2)} MB` : "";
        if (relCard) {
          relCard.innerHTML = `
            <div class="ota-rel-top">
              <strong>${isNewer ? "🎉 发现新版本" : "✅ 已是最新版本"} · v${escapeHtml(res.versionName || "?")} (${res.versionCode || "?"})</strong>
              ${mb ? `<span>${mb}</span>` : ""}
            </div>
            ${res.releaseNotes ? `<div class="ota-rel-notes">${escapeHtml(res.releaseNotes)}</div>` : ""}
          `;
          relCard.classList.remove("hidden");
        }

        if (isNewer) {
          otaLatestRelease = res;
          if (btnInst) btnInst.classList.remove("hidden");
          if (st) st.textContent = "点击「立即下载并安装」，完成后将自动弹出系统更新确认框";
          showToast(`🎉 发现新版本 v${res.versionName}`);
        } else {
          if (st) st.textContent = `✅ 当前版本 v${cur.versionName} (${cur.versionCode}) 已是最新`;
          showToast("✅ 当前已是最新版本");
        }
      });
    }
    const btnOtaInstall = $("btnOtaInstall");
    if (btnOtaInstall) {
      btnOtaInstall.addEventListener("click", () => {
        if (!otaLatestRelease || !otaLatestRelease.downloadUrl) return;
        if (!isAndroidApp() || typeof window.AndroidBridge.downloadAndInstallUpdate !== "function") {
          showToast("当前版本内核过旧，请先手动覆盖安装新版 APK", true);
          return;
        }
        btnOtaInstall.disabled = true;
        if (btnOtaCheck) btnOtaCheck.disabled = true;
        window.AndroidBridge.downloadAndInstallUpdate(
          otaLatestRelease.downloadUrl,
          otaLatestRelease.sha256 || ""
        );
      });
    }

    window.addEventListener("pagehide", flushProgressBeacon);
    window.addEventListener("beforeunload", flushProgressBeacon);
    window.addEventListener("focus", () => {
      if (isAndroidApp()) maybeAutoLanSync();
      else pullDesktopProgressIfUpdated();
    });
    document.addEventListener("visibilitychange", () => {
      if (document.visibilityState === "hidden") {
        flushProgressBeacon();
      } else if (document.visibilityState === "visible") {
        if (isAndroidApp()) maybeAutoLanSync();
        else pullDesktopProgressIfUpdated();
      }
    });
    els.btnSettings.addEventListener("click", () => {
      syncSettingsUI();
      updateLanSyncUI();
      els.settingsModal.classList.remove("hidden");
    });
    els.btnShortcuts.addEventListener("click", () => els.shortcutsModal.classList.remove("hidden"));

    // Unlock banner
    els.autoplayUnlockBanner.addEventListener("click", () => {
      const w = state.activeQueue[state.currentIndex];
      if (w) playSequence(w, { includeExample: !state.progress.settings.maskMode });
    });

    // Card Audio Clicks
    els.btnPlayWord.addEventListener("click", () => {
      const w = state.activeQueue[state.currentIndex];
      if (w) playWordOnly(w.word);
    });
    els.btnPlaySentence.addEventListener("click", (e) => {
      e.stopPropagation();
      const w = state.activeQueue[state.currentIndex];
      if (w && w.exampleEn) playSentenceOnly(w.exampleEn);
    });
    els.exampleWrap.addEventListener("click", () => {
      const w = state.activeQueue[state.currentIndex];
      if (w && w.exampleEn) playSentenceOnly(w.exampleEn);
    });
    els.cardDerivs.addEventListener("click", (e) => {
      const item = e.target.closest(".deriv-item");
      if (item && item.dataset.speakWord) playWordOnly(item.dataset.speakWord);
    });
    els.btnFavorite.addEventListener("click", toggleFavorite);
    els.btnRevealMask.addEventListener("click", revealMaskAndSpeak);

    // Bottom Dock Controls
    els.btnPrev.addEventListener("click", goPrev);
    els.btnFuzzy.addEventListener("click", () => markAndNext("fuzzy"));
    els.btnMastered.addEventListener("click", () => markAndNext("mastered"));
    els.btnReplay.addEventListener("click", () => {
      if (state.progress.settings.maskMode && !state.maskRevealed) {
        revealMaskAndSpeak();
      } else {
        const w = state.activeQueue[state.currentIndex];
        if (w) playSequence(w, { includeExample: true });
      }
    });

    // Quick Rhythm Controls
    els.btnAccentToggle.addEventListener("click", () => {
      const s = state.progress.settings;
      s.accent = s.accent === "us" ? "uk" : "us";
      s.voice = s.accent === "us" ? "en-US-AndrewNeural" : "en-GB-RyanNeural";
      syncSettingsUI();
      saveProgressSoon();
      const w = state.activeQueue[state.currentIndex];
      if (w) playWordOnly(w.word);
    });
    els.btnSpeedToggle.addEventListener("click", () => {
      const rates = [0.75, 0.9, 1.0, 1.15, 1.25];
      const cur = Number(state.progress.settings.rate);
      const idx = rates.findIndex((r) => Math.abs(r - cur) < 0.02);
      state.progress.settings.rate = rates[(idx + 1) % rates.length];
      syncSettingsUI();
      saveProgressSoon();
    });
    els.btnAutoPlayToggle.addEventListener("click", () => {
      state.progress.settings.autoPlay = !state.progress.settings.autoPlay;
      syncSettingsUI();
      saveProgressSoon();
    });

    // Complete screen buttons
    els.btnReviewRound.addEventListener("click", startFuzzyRound);
    els.btnNextLesson.addEventListener("click", goToNextLesson);
    els.btnRestartLesson.addEventListener("click", restartCurrentQueue);

    // Modal close
    document.querySelectorAll("[data-close]").forEach((el) => {
      el.addEventListener("click", () => closeAllModals());
    });

    // Settings inputs
    const bindSetting = (id, key, parseFn = (v) => v) => {
      $(id).addEventListener("change", (e) => {
        state.progress.settings[key] = parseFn(e.target.type === "checkbox" ? e.target.checked : e.target.value);
        syncSettingsUI();
        saveProgressSoon();
      });
    };
    bindSetting("setAccent", "accent");
    bindSetting("setVoice", "voice");
    bindSetting("setRate", "rate", Number);
    bindSetting("setWordRepeat", "wordRepeat", Number);
    bindSetting("setWordPause", "wordPauseMs", Number);
    bindSetting("setAutoNextPause", "autoNextPauseMs", Number);
    bindSetting("setPart2AutoNext", "part2AutoNextMs", Number);
    bindSetting("setAutoPlay", "autoPlay", Boolean);
    bindSetting("setPlayExample", "playExample", Boolean);

    // Desktop Center Area Width & Scale Controls
    const btnWidthPreset = $("btnWidthPreset");
    if (btnWidthPreset) {
      btnWidthPreset.addEventListener("click", () => {
        const cur = state.progress.settings.stageWidthMode || "wide";
        const idx = WIDTH_ORDER.indexOf(cur);
        const next = WIDTH_ORDER[(idx + 1) % WIDTH_ORDER.length];
        state.progress.settings.stageWidthMode = next;
        state.progress.settings.stageWidthPx = WIDTH_PRESETS[next].px;
        applyLayoutAreaSettings();
        saveProgressSoon();
        showToast(`🖥 中间显示宽度已切换为「${WIDTH_PRESETS[next].label}」(${WIDTH_PRESETS[next].card})`);
      });
    }
    const widthPresetPills = $("widthPresetPills");
    if (widthPresetPills) {
      widthPresetPills.addEventListener("click", (e) => {
        const b = e.target.closest("[data-width-mode]");
        if (!b) return;
        const m = b.dataset.widthMode;
        if (!WIDTH_PRESETS[m]) return;
        state.progress.settings.stageWidthMode = m;
        state.progress.settings.stageWidthPx = WIDTH_PRESETS[m].px;
        applyLayoutAreaSettings();
        saveProgressSoon();
      });
    }
    const setStageWidth = $("setStageWidth");
    if (setStageWidth) {
      setStageWidth.addEventListener("input", () => {
        state.progress.settings.stageWidthMode = "custom";
        state.progress.settings.stageWidthPx = Number(setStageWidth.value);
        applyLayoutAreaSettings();
      });
      setStageWidth.addEventListener("change", () => saveProgressSoon());
    }
    const setCardScale = $("setCardScale");
    if (setCardScale) {
      setCardScale.addEventListener("input", () => {
        state.progress.settings.cardScale = Number(setCardScale.value);
        applyLayoutAreaSettings();
      });
      setCardScale.addEventListener("change", () => saveProgressSoon());
    }

    $("btnExportProgress").addEventListener("click", () => {
      const jsonStr = JSON.stringify(state.progress, null, 2);
      const fname = `cet6-wordflow-backup-${new Date().toISOString().slice(0, 10)}.json`;
      if (isAndroidApp() && typeof window.AndroidBridge.exportProgress === "function") {
        window.AndroidBridge.exportProgress(jsonStr, fname);
        return;
      }
      const blob = new Blob([jsonStr], { type: "application/json" });
      const a = document.createElement("a");
      a.href = URL.createObjectURL(blob);
      a.download = fname;
      a.click();
    });
    $("importProgressFile").addEventListener("change", async (e) => {
      const file = e.target.files?.[0];
      if (!file) return;
      try {
        const parsed = JSON.parse(await file.text());
        mergeProgress(parsed);
        saveProgressSoon();
        syncSettingsUI();
        renderSidebarTrees();
        renderCurrentCard({ autoSpeak: false });
        closeAllModals();
      } catch (err) {
        alert("导入失败，请检查 JSON 文件格式：" + err.message);
      }
      e.target.value = "";
    });
    $("btnResetCurrentLesson").addEventListener("click", () => {
      if (!confirm(`确定清空 Unit ${state.currentUnit} Lesson ${state.currentLesson} 的掌握记录吗？`)) return;
      const meta = getLessonMeta(state.currentUnit, state.currentLesson);
      if (meta) {
        for (const w of meta.lessonObj.words) delete state.progress.statuses[w.id];
        saveProgressSoon();
        renderSidebarTrees();
        restartCurrentQueue();
        closeAllModals();
      }
    });

    // Global Keyboard Controller
    document.addEventListener("keydown", (e) => {
      if ((e.metaKey || e.ctrlKey) && !e.altKey && e.key.toLowerCase() === "s") {
        e.preventDefault();
        saveProgressNow({ showToast: true });
        return;
      }
      const tag = (e.target && e.target.tagName) || "";
      if (tag === "INPUT" || tag === "TEXTAREA" || tag === "SELECT") {
        if (e.key === "Escape") {
          els.searchResults.classList.add("hidden");
          e.target.blur();
        }
        return;
      }
      if (e.metaKey || e.ctrlKey || e.altKey) return;

      if (e.key === "Escape") {
        closeAllModals();
        return;
      }
      if (e.key === "?") {
        e.preventDefault();
        if (els.shortcutsModal.classList.contains("hidden")) {
          closeAllModals();
          els.shortcutsModal.classList.remove("hidden");
        } else {
          closeAllModals();
        }
        return;
      }
      if (e.key.toLowerCase() === "g") {
        e.preventDefault();
        if (els.mindmapModal.classList.contains("hidden")) {
          closeAllModals();
          openMindmapModal();
        } else {
          closeAllModals();
        }
        return;
      }

      if (anyModalOpen()) return;

      if (e.key === "/") {
        e.preventDefault();
        els.sidebar.classList.remove("collapsed");
        els.searchInput.focus();
        return;
      }

      if (state.activeMainView !== "study") return;

      if (state.completedScreen) {
        if (e.key === "Enter") {
          e.preventDefault();
          if (!els.btnReviewRound.classList.contains("hidden")) startFuzzyRound();
          else goToNextLesson();
        } else if (e.key === "ArrowRight") {
          e.preventDefault();
          goToNextLesson();
        } else if (e.key === "ArrowLeft") {
          e.preventDefault();
          goPrev();
        }
        return;
      }

      const key = e.key;
      const low = key.toLowerCase();
      const w = state.activeQueue[state.currentIndex];

      if (key === "ArrowRight" || key === "Enter" || low === "j") {
        e.preventDefault();
        markAndNext("mastered");
      } else if (key === "ArrowDown" || low === "x" || low === "k") {
        e.preventDefault();
        markAndNext("fuzzy");
      } else if (key === "ArrowLeft" || low === "h") {
        e.preventDefault();
        goPrev();
      } else if (key === " ") {
        e.preventDefault();
        if (state.progress.settings.maskMode && !state.maskRevealed) {
          revealMaskAndSpeak();
        } else if (w) {
          playSequence(w, { includeExample: true });
        }
      } else if (low === "r") {
        e.preventDefault();
        if (w) playSequence(w, { includeExample: true });
      } else if (low === "w") {
        e.preventDefault();
        if (w) playWordOnly(w.word);
      } else if (low === "s") {
        e.preventDefault();
        if (w && w.exampleEn) playSentenceOnly(w.exampleEn);
      } else if (low === "e") {
        e.preventDefault();
        if (w) playDerivationsSequentially(w);
      } else if (low === "m") {
        e.preventDefault();
        state.progress.settings.maskMode = !state.progress.settings.maskMode;
        syncSettingsUI();
        applyMaskVisuals();
        saveProgressSoon();
      } else if (low === "a") {
        e.preventDefault();
        state.progress.settings.autoAdvance = !state.progress.settings.autoAdvance;
        syncSettingsUI();
        saveProgressSoon();
      } else if (low === "f") {
        e.preventDefault();
        toggleFavorite();
      } else if (low === "b") {
        e.preventDefault();
        els.sidebar.classList.toggle("collapsed");
      }
    });
  }

  const readyListeners = [];

  window.WordFlowBridge = {
    getSettings() {
      return { ...state.progress.settings };
    },
    getTrainingProgress() {
      if (!state.progress.training) state.progress.training = defaultTrainingProgress();
      return state.progress.training;
    },
    updateTrainingProgress(mutator) {
      if (!state.progress.training) state.progress.training = defaultTrainingProgress();
      mutator(state.progress.training);
      saveProgressSoon();
    },
    saveProgressNow(opts) {
      return saveProgressNow(opts || { showToast: true });
    },
    showToast,
    stopAllAudio,
    toggleSidebar() {
      els.sidebar.classList.toggle("collapsed");
    },
    isSidebarCollapsed() {
      return els.sidebar.classList.contains("collapsed");
    },
    setSidebarCollapsed(collapsed) {
      els.sidebar.classList.toggle("collapsed", Boolean(collapsed));
    },
    getActiveView() {
      return state.activeMainView;
    },
    isAndroidApp,
    getBook() {
      return state.book;
    },
    getProgress() {
      return state.progress;
    },
    getCurrentLocation() {
      return {
        unit: state.currentUnit,
        lesson: state.currentLesson,
        mode: state.mode,
        index: state.currentIndex,
        total: state.activeQueue.length,
        currentWord: state.activeQueue[state.currentIndex] || null,
      };
    },
    getLessonWords(unit, lesson, includeDerived = state.progress.settings.includeDerived) {
      const meta = getLessonMeta(unit, lesson);
      if (!meta) return [];
      const base = meta.lessonObj.words.map((w) => state.wordById.get(w.id) || w);
      if (!includeDerived || meta.part !== 1) return base;
      const expanded = [];
      for (const w of base) {
        expanded.push(w);
        for (const dv of w.derivations || []) {
          const did = dv.id || `${w.id}_d_${dv.word}`;
          const item = state.wordById.get(did);
          if (item) expanded.push(item);
        }
      }
      return expanded;
    },
    getUnitWords(unit, includeDerived = false) {
      if (!state.book) return [];
      const u = state.book.units.find((x) => x.unit === Number(unit));
      if (!u) return [];
      const all = [];
      for (const l of u.lessons) {
        all.push(...this.getLessonWords(u.unit, l.lesson, includeDerived));
      }
      return all;
    },
    getAllPart1CoreWords(includeDerived = false) {
      if (!state.book) return [];
      const all = [];
      for (const u of state.book.units) {
        if (u.part !== 1) continue;
        for (const l of u.lessons) {
          all.push(...this.getLessonWords(u.unit, l.lesson, includeDerived));
        }
      }
      return all;
    },
    getDueWords() {
      return getAllDueEbbItems();
    },
    getFuzzyWords() {
      const list = [];
      for (const w of state.wordById.values()) {
        if (!w.isDerived && state.progress.statuses[w.id] === "fuzzy") list.push(w);
      }
      return list;
    },
    getFavoriteWords() {
      const list = [];
      for (const w of state.wordById.values()) {
        if (state.progress.favorites[w.id]) list.push(w);
      }
      return list;
    },
    loadLesson,
    jumpToWordById,
    startDrillByKind(kind) {
      if (kind === "due") {
        startDrillQueue("due_drill", "⏰ 艾宾浩斯到期复习", getAllDueEbbItems());
      } else if (kind === "fuzzy") {
        startDrillQueue("fuzzy_drill", "模糊 / 错词回炉本", this.getFuzzyWords());
      } else if (kind === "fav") {
        startDrillQueue("fav_drill", "我的生词收藏夹", this.getFavoriteWords());
      }
    },
    markWordStatusById(wordId, status) {
      if (!wordId) return;
      state.progress.statuses[wordId] = status;
      if (status === "mastered") autoTickEbbStage(wordId);
      saveProgressSoon();
      renderSidebarTrees();
      if (state.activeMainView === "study") renderCurrentCard({ autoSpeak: false });
    },
    toggleFavoriteById(wordId) {
      if (!wordId) return false;
      if (state.progress.favorites[wordId]) delete state.progress.favorites[wordId];
      else state.progress.favorites[wordId] = true;
      saveProgressSoon();
      updateGlobalStats();
      if (state.activeMainView === "study") {
        const cur = state.activeQueue[state.currentIndex];
        if (cur && cur.id === wordId) {
          const isFav = Boolean(state.progress.favorites[wordId]);
          els.btnFavorite.textContent = isFav ? "★" : "☆";
          els.btnFavorite.classList.toggle("starred", isFav);
        }
      }
      return Boolean(state.progress.favorites[wordId]);
    },
    markCurrentAndNext(status) {
      markAndNext(status);
    },
    goPrevWord() {
      goPrev();
    },
    openSettingsModal() {
      syncSettingsUI();
      els.settingsModal.classList.remove("hidden");
    },
    closeAllModals,
    anyModalOpen,
    async speakChinese(text, rate = 1.0) {
      if (!text) return false;
      if (isAndroidApp() && typeof window.AndroidBridge.speakText === "function") {
        stopAllAudio();
        const session = playSessionId;
        return androidSpeakNative("zh", text, "us", rate, session);
      }
      // Desktop: high-quality studio Edge Neural TTS (zh-CN-XiaoxiaoNeural) with Web Speech fallback
      stopAllAudio();
      const session = playSessionId;
      const s = state.progress.settings;
      const prevRate = s.rate;
      try {
        if (rate) s.rate = Number(rate);
        const url = `/api/audio/sentence?text=${encodeURIComponent(text)}&accent=us&voice=zh-CN-XiaoxiaoNeural`;
        return await playAudioUrl(url, text, session);
      } finally {
        s.rate = prevRate;
      }
    },
    backToStudy() {
      switchSidebarTab(state.currentUnit <= 10 ? "part1" : "part2");
    },
    switchSidebarTab,
    openExam(target) {
      switchSidebarTab("exam", target);
    },
    openListeningDrill(drillId) {
      switchSidebarTab("listening", "drills");
      if (window.WordFlowTraining && typeof window.WordFlowTraining.selectListeningDrill === "function") {
        window.WordFlowTraining.selectListeningDrill(drillId);
      }
    },
    openImageModal(title, src) {
      els.mindmapModalTitle.textContent = title;
      els.mindmapModalImg.src = src;
      els.mindmapModal.classList.remove("hidden");
    },
    async playWord(text, { accent, voice } = {}) {
      if (!text) return false;
      stopAllAudio();
      const session = playSessionId;
      const s = state.progress.settings;
      const acc = accent || s.accent;
      const v = voice || (acc === "uk" ? "en-GB-RyanNeural" : "en-US-AndrewNeural");
      const url = `/api/audio/word?text=${encodeURIComponent(text)}&accent=${encodeURIComponent(acc)}&voice=${encodeURIComponent(v)}`;
      return playAudioUrl(url, text, session);
    },
    async playSentence(text, { accent, voice, rate } = {}) {
      if (!text) return false;
      stopAllAudio();
      const session = playSessionId;
      const s = state.progress.settings;
      const acc = accent || s.accent;
      const v = voice || s.voice;
      const prevRate = s.rate;
      try {
        if (rate) s.rate = Number(rate);
        const url = `/api/audio/sentence?text=${encodeURIComponent(text)}&accent=${encodeURIComponent(acc)}&voice=${encodeURIComponent(v)}`;
        return await playAudioUrl(url, text, session);
      } finally {
        s.rate = prevRate;
      }
    },
    prefetchSentences(items) {
      if (isAndroidApp() || !items || !items.length) return;
      const groups = new Map();
      for (const it of items) {
        const v = it.voice || state.progress.settings.voice;
        const acc = v.startsWith("en-GB") ? "uk" : "us";
        const k = `${acc}|${v}`;
        if (!groups.has(k)) groups.set(k, { acc, v, list: [] });
        groups.get(k).list.push({ sentence: it.text });
      }
      for (const g of groups.values()) {
        fetch("/api/audio/prefetch", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ items: g.list.slice(0, 6), accent: g.acc, voice: g.v }),
        }).catch(() => {});
      }
    },
    prefetchEarGrindBatch(items) {
      if (isAndroidApp() || !items || !items.length) return;
      const s = state.progress.settings;
      const enSentenceVoice = s.voice && s.voice.startsWith("en-") ? s.voice : "en-US-AndrewNeural";
      const enSentenceAcc = enSentenceVoice.startsWith("en-GB") ? "uk" : "us";
      const ukWords = [];
      const usWords = [];
      const cnSents = [];
      const enSents = [];
      for (const it of items.slice(0, 2)) {
        if (it.kind === "word" && it.word) {
          ukWords.push({ word: it.word });
          usWords.push({ word: it.word });
        }
        if (it.meaningSpeech) cnSents.push({ sentence: it.meaningSpeech });
        if (it.exampleEn) enSents.push({ sentence: it.exampleEn });
      }
      if (ukWords.length) {
        fetch("/api/audio/prefetch", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ items: ukWords, accent: "uk", voice: "en-GB-RyanNeural" }),
        }).catch(() => {});
      }
      if (usWords.length) {
        fetch("/api/audio/prefetch", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ items: usWords, accent: "us", voice: "en-US-AndrewNeural" }),
        }).catch(() => {});
      }
      if (cnSents.length) {
        fetch("/api/audio/prefetch", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ items: cnSents, accent: "us", voice: "zh-CN-XiaoxiaoNeural" }),
        }).catch(() => {});
      }
      if (enSents.length) {
        fetch("/api/audio/prefetch", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ items: enSents, accent: enSentenceAcc, voice: enSentenceVoice }),
        }).catch(() => {});
      }
    },
    onReady(fn) {
      if (state.progressReady) fn();
      else readyListeners.push(fn);
    },
  };

  async function init() {
    if (isAndroidApp()) {
      document.documentElement.classList.add("is-android-app");
    }
    bindEvents();
    updateCountdownDisplay();
    setInterval(updateCountdownDisplay, 60000);
    try {
      const bookResp = await fetch("/api/book");
      const book = await bookResp.json();
      let serverProg = null;
      if (isAndroidApp() && typeof window.AndroidBridge.loadProgress === "function") {
        try {
          const raw = window.AndroidBridge.loadProgress();
          if (raw && raw.trim().startsWith("{")) serverProg = JSON.parse(raw);
        } catch (_) {}
      } else {
        const progResp = await fetch("/api/progress").catch(() => null);
        if (progResp && progResp.ok) serverProg = await progResp.json();
      }

      indexBook(book);
      mergeProgress(serverProg);
      state.progressReady = true;
      for (const fn of readyListeners) {
        try { fn(); } catch (_) {}
      }
      syncSettingsUI();
      renderEbbUnitNav();
      renderSprintCalendar();

      const loc = state.progress.lastLoc || { unit: 1, lesson: 1, index: 0 };
      const validMeta = getLessonMeta(loc.unit, loc.lesson) || state.lessonList[0];
      loadLesson(validMeta.unit, validMeta.lesson, { index: loc.index || 0, autoSpeak: !isAndroidApp() });
      updateLanSyncUI();
      updateOtaUI();
      if (isAndroidApp()) {
        setTimeout(() => maybeAutoLanSync(), 900);
      } else {
        setInterval(pullDesktopProgressIfUpdated, 15000);
      }
    } catch (err) {
      els.loadingState.innerHTML = `<p style="color:#dc2626">载入词库失败：${escapeHtml(err.message)}</p>`;
    }
  }

  init();
})();
