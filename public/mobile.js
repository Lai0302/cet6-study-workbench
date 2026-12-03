(() => {
  "use strict";

  const bridge = window.WordFlowBridge;
  if (!bridge) return;

  const $ = (id) => document.getElementById(id);

  function esc(str) {
    return String(str || "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }

  function cleanMeaningForSpeech(raw) {
    return String(raw || "")
      .replace(/\b(?:n|v|vt|vi|adj|adv|prep|conj|pron|num|art|int)\./gi, "")
      .replace(/[【】\[\]()（）]/g, " ")
      .replace(/[；;]/g, "，")
      .replace(/\s+/g, " ")
      .trim()
      .slice(0, 48);
  }

  function fmtMMSS(sec) {
    const s = Math.max(0, Math.floor(sec));
    const m = Math.floor(s / 60);
    const r = s % 60;
    return `${String(m).padStart(2, "0")}:${String(r).padStart(2, "0")}`;
  }

  const EG_MEM_LS_KEY = "cet6_eargrind_mem_v1";

  const eg = {
    source: "all10_shuffle", // all10_shuffle | all10_seq | lesson | unit | due | fuzzy | fav | listening
    unit: 1,
    lesson: 1,
    mode: "uk_us_cn_ex", // uk_us_cn_ex | en_cn | en_cn_ex | en_ex | en_only
    repeat: 2,
    rate: 1.0,
    shuffle: false,
    sleepMin: 0, // 0 | 15 | 30 | 60
    queue: [],
    index: 0,
    playing: false,
    paused: false,
    phase: "准备就绪",
    remainingSec: 0,
    runToken: 0,
    sleepTimer: null,
    sleepEndTs: 0,
    trainingData: null,
    all10ShuffledIds: [],
    resumedFrom: null,
    memLoaded: false,
    memSaveTimer: null,
    sheetPart: 1,
    sheetSearch: "",
    lastTrainingTab: "writing",
  };

  function getBookmarkKey(src = eg.source, u = eg.unit, l = eg.lesson, shuf = eg.shuffle) {
    if (src === "all10_shuffle") return "all10_shuffle";
    if (src === "all10_seq") return "all10_seq";
    if (src === "listening") return "listening";
    const orderTag = shuf ? "shuf" : "seq";
    if (src === "lesson") return `lesson:${u}:${l}:${orderTag}`;
    if (src === "unit") return `unit:${u}:${orderTag}`;
    return `${src}:${orderTag}`;
  }

  function readEarGrindMem() {
    let ls = null;
    try {
      const raw = localStorage.getItem(EG_MEM_LS_KEY);
      if (raw && raw.trim().startsWith("{")) ls = JSON.parse(raw);
    } catch (_) {}
    let tr = null;
    try {
      if (typeof bridge.getTrainingProgress === "function") {
        tr = bridge.getTrainingProgress().earGrindMem || null;
      }
    } catch (_) {}
    if (!ls && !tr) return { bookmarks: {}, all10ShuffledIds: [] };
    if (!ls) return { ...tr, bookmarks: { ...(tr.bookmarks || {}) }, all10ShuffledIds: [...(tr.all10ShuffledIds || [])] };
    if (!tr) return { ...ls, bookmarks: { ...(ls.bookmarks || {}) }, all10ShuffledIds: [...(ls.all10ShuffledIds || [])] };
    const useLs = (Number(ls.updatedAt) || 0) >= (Number(tr.updatedAt) || 0);
    const top = useLs ? { ...tr, ...ls } : { ...ls, ...tr };
    const mergedBm = {};
    const lBm = ls.bookmarks || {};
    const tBm = tr.bookmarks || {};
    for (const k of new Set([...Object.keys(lBm), ...Object.keys(tBm)])) {
      const lv = lBm[k];
      const tv = tBm[k];
      if (lv && tv) {
        mergedBm[k] = (Number(tv.updatedAt) || 0) > (Number(lv.updatedAt) || 0) ? { ...tv } : { ...lv };
      } else {
        mergedBm[k] = { ...(lv || tv) };
      }
    }
    top.bookmarks = mergedBm;
    top.all10ShuffledIds = Array.isArray(top.all10ShuffledIds) && top.all10ShuffledIds.length
      ? [...top.all10ShuffledIds]
      : Array.isArray(tr.all10ShuffledIds) && tr.all10ShuffledIds.length
        ? [...tr.all10ShuffledIds]
        : [...(ls.all10ShuffledIds || [])];
    return top;
  }

  function hydrateEarGrindMem() {
    const mem = readEarGrindMem();
    const validSrc = new Set(["all10_shuffle", "all10_seq", "lesson", "unit", "due", "fuzzy", "fav", "listening"]);
    const validMode = new Set(["uk_us_cn_ex", "en_cn", "en_cn_ex", "en_ex", "en_only"]);
    if (mem.source && validSrc.has(mem.source)) eg.source = mem.source;
    if (Number(mem.unit) >= 1) eg.unit = Number(mem.unit);
    if (Number(mem.lesson) >= 1) eg.lesson = Number(mem.lesson);
    if (mem.mode && validMode.has(mem.mode)) eg.mode = mem.mode;
    if ([1, 2, 3].includes(Number(mem.repeat))) eg.repeat = Number(mem.repeat);
    if (Number(mem.rate) >= 0.5 && Number(mem.rate) <= 2.0) eg.rate = Number(mem.rate);
    if (typeof mem.shuffle === "boolean") eg.shuffle = mem.shuffle;
    if ([0, 15, 30, 60].includes(Number(mem.sleepMin))) eg.sleepMin = Number(mem.sleepMin);
    if (Array.isArray(mem.all10ShuffledIds)) eg.all10ShuffledIds = [...mem.all10ShuffledIds];
    eg.memLoaded = Boolean(mem.source || (mem.bookmarks && Object.keys(mem.bookmarks).length));
  }

  function persistEarGrindMem({ immediate = false, updateBookmark = true } = {}) {
    const mem = readEarGrindMem();
    const now = Date.now();
    mem.source = eg.source;
    mem.unit = eg.unit;
    mem.lesson = eg.lesson;
    mem.mode = eg.mode;
    mem.repeat = eg.repeat;
    mem.rate = eg.rate;
    mem.shuffle = eg.shuffle;
    mem.sleepMin = eg.sleepMin;
    mem.updatedAt = now;
    if (Array.isArray(eg.all10ShuffledIds) && eg.all10ShuffledIds.length) {
      mem.all10ShuffledIds = [...eg.all10ShuffledIds];
    }
    if (!mem.bookmarks) mem.bookmarks = {};
    if (updateBookmark && eg.queue.length > 0) {
      const cur = eg.queue[eg.index];
      mem.bookmarks[getBookmarkKey()] = {
        index: eg.index,
        wordId: cur ? cur.id : "",
        word: cur ? cur.word : "",
        updatedAt: now,
      };
    }
    try {
      localStorage.setItem(EG_MEM_LS_KEY, JSON.stringify(mem));
    } catch (_) {}

    const writeTr = () => {
      eg.memSaveTimer = null;
      if (typeof bridge.updateTrainingProgress === "function") {
        bridge.updateTrainingProgress((tr) => {
          tr.earGrindMem = {
            ...mem,
            bookmarks: { ...mem.bookmarks },
            all10ShuffledIds: [...(mem.all10ShuffledIds || [])],
          };
        });
      }
    };
    if (immediate) {
      if (eg.memSaveTimer) clearTimeout(eg.memSaveTimer);
      writeTr();
    } else if (!eg.memSaveTimer) {
      eg.memSaveTimer = setTimeout(writeTr, 1200);
    }
  }

  function hasNativeEarGrind() {
    return (
      typeof bridge.isAndroidApp === "function" &&
      bridge.isAndroidApp() &&
      window.AndroidBridge &&
      typeof window.AndroidBridge.startEarGrind === "function"
    );
  }

  async function ensureTrainingData() {
    if (eg.trainingData) return eg.trainingData;
    try {
      const resp = await fetch("/training_data.json");
      if (resp.ok) eg.trainingData = await resp.json();
    } catch (_) {}
    return eg.trainingData;
  }

  function mapWordToQueueItem(w, subLabel) {
    return {
      id: w.id,
      kind: "word",
      word: w.word,
      phonetic: w.phonetic || "",
      meaning: w.meaning || "",
      meaningSpeech: cleanMeaningForSpeech(w.meaning),
      exampleEn: w.exampleEn || "",
      exampleCn: w.exampleCn || "",
      sub: subLabel || `Unit ${w.unit || "?"} · Lesson ${w.lesson || "?"}`,
    };
  }

  function fisherYatesShuffle(arr) {
    const out = [...arr];
    for (let i = out.length - 1; i > 0; i--) {
      const j = Math.floor(Math.random() * (i + 1));
      [out[i], out[j]] = [out[j], out[i]];
    }
    return out;
  }

  async function buildQueue({ restoreBookmark = true } = {}) {
    let items = [];
    if (eg.source === "all10_seq" || eg.source === "all10_shuffle") {
      const coreWords = typeof bridge.getAllPart1CoreWords === "function" ? bridge.getAllPart1CoreWords(false) : [];
      if (eg.source === "all10_seq") {
        items = coreWords.map((w) => mapWordToQueueItem(w, `Unit ${w.unit || "?"} · Lesson ${w.lesson || "?"}`));
      } else {
        const byId = new Map(coreWords.map((w) => [w.id, w]));
        let ids = Array.isArray(eg.all10ShuffledIds) ? eg.all10ShuffledIds.filter((id) => byId.has(id)) : [];
        if (ids.length < coreWords.length * 0.9) {
          ids = fisherYatesShuffle(coreWords.map((w) => w.id));
          eg.all10ShuffledIds = ids;
        } else {
          const seen = new Set(ids);
          const extra = coreWords.filter((w) => !seen.has(w.id)).map((w) => w.id);
          if (extra.length) {
            ids = [...ids, ...fisherYatesShuffle(extra)];
            eg.all10ShuffledIds = ids;
          }
        }
        items = ids.map((id) => {
          const w = byId.get(id);
          return mapWordToQueueItem(w, `🔀 10单元汇总乱序 · U${w.unit || "?"}L${w.lesson || "?"}`);
        });
      }
    } else if (eg.source === "lesson") {
      items = bridge.getLessonWords(eg.unit, eg.lesson, false).map((w) => mapWordToQueueItem(w, `Unit ${eg.unit} · Lesson ${eg.lesson}`));
    } else if (eg.source === "unit") {
      items = bridge.getUnitWords(eg.unit, false).map((w) => mapWordToQueueItem(w, `Unit ${eg.unit} 整单元`));
    } else if (eg.source === "due") {
      items = bridge.getDueWords().map((w) => mapWordToQueueItem(w, "⏰ 艾宾浩斯到期词"));
    } else if (eg.source === "fuzzy") {
      items = bridge.getFuzzyWords().map((w) => mapWordToQueueItem(w, "🔥 模糊 / 错词本"));
    } else if (eg.source === "fav") {
      items = bridge.getFavoriteWords().map((w) => mapWordToQueueItem(w, "★ 我的生词收藏夹"));
    } else if (eg.source === "listening") {
      const td = await ensureTrainingData();
      const drills = td?.listening?.drills || [];
      for (const d of drills) {
        const lines = d.script || [];
        lines.forEach((ln, idx) => {
          items.push({
            id: `${d.id}_${idx}`,
            kind: "listening",
            word: `${d.badge || "真题听力"} · ${ln.speaker || "Audio"}`,
            phonetic: d.title || "",
            meaning: ln.cn || "",
            meaningSpeech: "",
            exampleEn: ln.en || "",
            exampleCn: ln.cn || "",
            sub: `${d.title || "六级真题"} (${idx + 1}/${lines.length})`,
          });
        });
      }
    }

    if (
      eg.shuffle &&
      items.length > 1 &&
      eg.source !== "listening" &&
      eg.source !== "all10_seq" &&
      eg.source !== "all10_shuffle"
    ) {
      items = fisherYatesShuffle(items);
    }

    eg.queue = items;
    eg.resumedFrom = null;

    if (restoreBookmark && items.length > 0) {
      const mem = readEarGrindMem();
      const bm = mem.bookmarks?.[getBookmarkKey()];
      let foundIdx = 0;
      if (bm) {
        if (bm.wordId) {
          const idxById = items.findIndex((it) => it.id === bm.wordId);
          if (idxById >= 0) foundIdx = idxById;
          else if (typeof bm.index === "number") foundIdx = Math.max(0, Math.min(items.length - 1, bm.index));
        } else if (typeof bm.index === "number") {
          foundIdx = Math.max(0, Math.min(items.length - 1, bm.index));
        }
      }
      eg.index = foundIdx;
      if (foundIdx > 0 && items[foundIdx]) {
        eg.resumedFrom = { index: foundIdx, word: items[foundIdx].word };
      }
    } else if (eg.index >= eg.queue.length) {
      eg.index = 0;
    }
    return items;
  }

  async function reshuffleAll10() {
    const wasPlaying = eg.playing && !eg.paused;
    const coreWords = typeof bridge.getAllPart1CoreWords === "function" ? bridge.getAllPart1CoreWords(false) : [];
    eg.source = "all10_shuffle";
    eg.all10ShuffledIds = fisherYatesShuffle(coreWords.map((w) => w.id));
    eg.index = 0;
    eg.resumedFrom = null;
    await buildQueue({ restoreBookmark: false });
    persistEarGrindMem({ immediate: true, updateBookmark: true });
    bridge.showToast(`🔀 已重新洗牌 10 单元 ${eg.queue.length} 个核心词`);
    if (wasPlaying && eg.queue.length) {
      startOrResumeEarGrind(0);
    } else {
      renderEarGrindWorkspace();
    }
  }

  function updateMediaSession(item) {
    if (!("mediaSession" in navigator) || !item) return;
    try {
      navigator.mediaSession.metadata = new MediaMetadata({
        title: item.kind === "listening" ? item.phonetic || item.word : item.word,
        artist: item.meaning || item.sub || "六级磨耳朵",
        album: "CET6 WordFlow · 磨耳朵",
      });
      navigator.mediaSession.setActionHandler("play", () => startOrResumeEarGrind());
      navigator.mediaSession.setActionHandler("pause", () => pauseEarGrind());
      navigator.mediaSession.setActionHandler("previoustrack", () => stepEarGrind(-1));
      navigator.mediaSession.setActionHandler("nexttrack", () => stepEarGrind(1));
    } catch (_) {}
  }

  function clearSleepTimer() {
    if (eg.sleepTimer) {
      clearInterval(eg.sleepTimer);
      eg.sleepTimer = null;
    }
    eg.remainingSec = 0;
    eg.sleepEndTs = 0;
  }

  function startWebSleepTimer() {
    clearSleepTimer();
    if (!eg.sleepMin) return;
    eg.sleepEndTs = Date.now() + eg.sleepMin * 60 * 1000;
    eg.remainingSec = eg.sleepMin * 60;
    eg.sleepTimer = setInterval(() => {
      const left = Math.max(0, Math.round((eg.sleepEndTs - Date.now()) / 1000));
      eg.remainingSec = left;
      const badge = $("egSleepBadge");
      if (badge) badge.textContent = left > 0 ? `⏱ ${fmtMMSS(left)}` : "";
      if (left <= 0) {
        stopEarGrind();
        bridge.showToast("🌙 定时磨耳朵已结束，注意休息哦");
      }
    }, 1000);
  }

  function sleepMs(ms, token) {
    return new Promise((resolve) => {
      setTimeout(() => resolve(token === eg.runToken && eg.playing && !eg.paused), ms);
    });
  }

  async function runWebEarGrindLoop(token) {
    const accent = bridge.getSettings().accent || "us";
    while (token === eg.runToken && eg.playing && !eg.paused && eg.queue.length > 0) {
      if (eg.index < 0) eg.index = eg.queue.length - 1;
      if (eg.index >= eg.queue.length) eg.index = 0;
      const item = eg.queue[eg.index];
      updateMediaSession(item);
      persistEarGrindMem({ immediate: false, updateBookmark: true });
      if (typeof bridge.prefetchEarGrindBatch === "function") {
        bridge.prefetchEarGrindBatch(eg.queue.slice(eg.index + 1, eg.index + 3));
      }
      syncEarGrindCardLive();

      if (item.kind === "listening") {
        eg.phase = "🎧 正在精听真题原音...";
        syncEarGrindCardLive();
        await bridge.playSentence(item.exampleEn, { accent, rate: eg.rate });
        if (token !== eg.runToken || !eg.playing || eg.paused) break;
        const ok = await sleepMs(550, token);
        if (!ok) break;
      } else if (eg.mode === "uk_us_cn_ex") {
        // Default: 1x UK -> 1x US -> Chinese meaning -> Scene example
        eg.phase = "🇬🇧 英音朗读单词";
        syncEarGrindCardLive();
        await bridge.playWord(item.word, { accent: "uk" });
        if (token !== eg.runToken || !eg.playing || eg.paused) break;

        let ok = await sleepMs(280, token);
        if (!ok) break;
        eg.phase = "🇺🇸 美音朗读单词";
        syncEarGrindCardLive();
        await bridge.playWord(item.word, { accent: "us" });
        if (token !== eg.runToken || !eg.playing || eg.paused) break;

        if (item.meaningSpeech) {
          ok = await sleepMs(280, token);
          if (!ok) break;
          eg.phase = "🇨🇳 播报中文释义";
          syncEarGrindCardLive();
          await bridge.speakChinese(item.meaningSpeech, Math.min(1.25, eg.rate + 0.05));
          if (token !== eg.runToken || !eg.playing || eg.paused) break;
        }

        if (item.exampleEn) {
          ok = await sleepMs(320, token);
          if (!ok) break;
          eg.phase = "📖 朗读场景例句";
          syncEarGrindCardLive();
          await bridge.playSentence(item.exampleEn, { accent, rate: eg.rate });
          if (token !== eg.runToken || !eg.playing || eg.paused) break;
        }

        eg.phase = "✨ 准备切下一个词...";
        syncEarGrindCardLive();
        ok = await sleepMs(850, token);
        if (!ok) break;
      } else {
        // Speak English word N times
        for (let r = 0; r < eg.repeat; r++) {
          if (token !== eg.runToken || !eg.playing || eg.paused) break;
          eg.phase = `🔊 朗读单词 (${r + 1}/${eg.repeat})`;
          syncEarGrindCardLive();
          await bridge.playWord(item.word, { accent });
          if (token !== eg.runToken || !eg.playing || eg.paused) break;
          if (r + 1 < eg.repeat) {
            const ok = await sleepMs(380, token);
            if (!ok) break;
          }
        }
        if (token !== eg.runToken || !eg.playing || eg.paused) break;

        // Speak Chinese meaning if mode includes cn
        if ((eg.mode === "en_cn" || eg.mode === "en_cn_ex") && item.meaningSpeech) {
          const ok = await sleepMs(260, token);
          if (!ok) break;
          eg.phase = "🇨🇳 播报中文释义";
          syncEarGrindCardLive();
          await bridge.speakChinese(item.meaningSpeech, Math.min(1.25, eg.rate + 0.05));
          if (token !== eg.runToken || !eg.playing || eg.paused) break;
        }

        // Speak English example if mode includes ex
        if ((eg.mode === "en_cn_ex" || eg.mode === "en_ex") && item.exampleEn) {
          const ok = await sleepMs(320, token);
          if (!ok) break;
          eg.phase = "📖 朗读场景例句";
          syncEarGrindCardLive();
          await bridge.playSentence(item.exampleEn, { accent, rate: eg.rate });
          if (token !== eg.runToken || !eg.playing || eg.paused) break;
        }

        eg.phase = "✨ 准备切下一个词...";
        syncEarGrindCardLive();
        const waitNext = eg.mode === "en_only" ? 520 : 850;
        const ok = await sleepMs(waitNext, token);
        if (!ok) break;
      }

      if (token !== eg.runToken || !eg.playing || eg.paused) break;
      eg.index = (eg.index + 1) % eg.queue.length;
    }
  }

  async function startOrResumeEarGrind(restartFromIndex = null) {
    if (!eg.queue.length) await buildQueue({ restoreBookmark: restartFromIndex === null });
    if (!eg.queue.length) {
      bridge.showToast("当前歌单为空，请先切换其他单元或词库", true);
      return;
    }
    if (restartFromIndex !== null) {
      eg.index = Math.max(0, Math.min(eg.queue.length - 1, restartFromIndex));
      eg.resumedFrom = null;
    }

    bridge.stopAllAudio();
    persistEarGrindMem({ immediate: true, updateBookmark: true });

    if (hasNativeEarGrind()) {
      if (eg.paused && restartFromIndex === null && window.AndroidBridge.resumeEarGrind) {
        eg.playing = true;
        eg.paused = false;
        window.AndroidBridge.resumeEarGrind();
        renderEarGrindWorkspace();
        return;
      }
      const cfg = {
        mode: eg.mode,
        repeat: eg.repeat,
        rate: eg.rate,
        accent: bridge.getSettings().accent || "us",
        sleepMin: eg.sleepMin,
        startIndex: eg.index,
      };
      eg.playing = true;
      eg.paused = false;
      eg.phase = "🎧 后台服务启动中...";
      try {
        window.AndroidBridge.startEarGrind(JSON.stringify(eg.queue), JSON.stringify(cfg));
      } catch (err) {
        bridge.showToast("启动后台磨耳朵失败：" + err.message, true);
      }
      renderEarGrindWorkspace();
      return;
    }

    eg.runToken += 1;
    const token = eg.runToken;
    eg.playing = true;
    eg.paused = false;
    if (eg.sleepMin && !eg.sleepTimer) startWebSleepTimer();
    renderEarGrindWorkspace();
    runWebEarGrindLoop(token);
  }

  function pauseEarGrind() {
    if (!eg.playing) return;
    eg.paused = true;
    eg.phase = "⏸ 已暂停";
    if (hasNativeEarGrind() && window.AndroidBridge.pauseEarGrind) {
      window.AndroidBridge.pauseEarGrind();
    } else {
      eg.runToken += 1;
      bridge.stopAllAudio();
    }
    persistEarGrindMem({ immediate: true, updateBookmark: true });
    renderEarGrindWorkspace();
  }

  function stopEarGrind() {
    eg.playing = false;
    eg.paused = false;
    eg.phase = "准备就绪";
    eg.runToken += 1;
    clearSleepTimer();
    if (hasNativeEarGrind() && window.AndroidBridge.stopEarGrind) {
      window.AndroidBridge.stopEarGrind();
    } else {
      bridge.stopAllAudio();
    }
    persistEarGrindMem({ immediate: true, updateBookmark: true });
    renderEarGrindWorkspace();
  }

  function stepEarGrind(delta) {
    if (!eg.queue.length) return;
    if (hasNativeEarGrind() && eg.playing) {
      if (delta > 0 && window.AndroidBridge.earGrindNext) window.AndroidBridge.earGrindNext();
      else if (delta < 0 && window.AndroidBridge.earGrindPrev) window.AndroidBridge.earGrindPrev();
      return;
    }
    eg.index = (eg.index + delta + eg.queue.length) % eg.queue.length;
    eg.resumedFrom = null;
    persistEarGrindMem({ immediate: true, updateBookmark: true });
    if (eg.playing && !eg.paused) {
      startOrResumeEarGrind(eg.index);
    } else {
      renderEarGrindWorkspace();
    }
  }

  // Receive live background state updates from Android EarGrindService
  window.onAndroidEarGrindState = (stateJson) => {
    try {
      const s = typeof stateJson === "string" ? JSON.parse(stateJson) : stateJson;
      if (!s) return;
      eg.playing = Boolean(s.playing);
      eg.paused = Boolean(s.paused);
      let idxChanged = false;
      if (typeof s.index === "number" && s.index >= 0 && s.index < eg.queue.length) {
        idxChanged = s.index !== eg.index;
        eg.index = s.index;
      }
      if (s.phase) eg.phase = s.phase;
      if (typeof s.remainingSec === "number") eg.remainingSec = s.remainingSec;
      if (idxChanged) persistEarGrindMem({ immediate: false, updateBookmark: true });
      syncEarGrindCardLive();
      updateBottomNavEarBadge();
    } catch (_) {}
  };

  function updateBottomNavEarBadge() {
    const btn = document.querySelector('#mobileBottomNav [data-mnav="eargrind"]');
    if (btn) btn.classList.toggle("eg-live", eg.playing && !eg.paused);
  }

  function syncEarGrindCardLive() {
    const item = eg.queue[eg.index];
    if (!item) return;
    const wEl = $("egCurWord");
    if (!wEl) {
      if (bridge.getActiveView() === "eargrind") renderEarGrindWorkspace();
      return;
    }
    wEl.textContent = item.kind === "listening" ? item.phonetic || item.word : item.word;
    const ipaEl = $("egCurIpa");
    if (ipaEl) ipaEl.textContent = item.kind === "listening" ? item.word : item.phonetic || "";
    const cnEl = $("egCurCn");
    if (cnEl) cnEl.textContent = item.kind === "listening" ? item.exampleEn : item.meaning;
    const exEl = $("egCurEx");
    if (exEl) {
      exEl.textContent = item.kind === "listening" ? item.exampleCn : item.exampleEn || "（本词无例句，极速轮播）";
    }
    const phEl = $("egCurPhase");
    if (phEl) phEl.textContent = eg.phase;
    const posEl = $("egCurPos");
    if (posEl) posEl.textContent = `${eg.index + 1} / ${eg.queue.length}`;
    const barEl = $("egProgFill");
    if (barEl) barEl.style.width = `${eg.queue.length ? Math.round(((eg.index + 1) / eg.queue.length) * 100) : 0}%`;
    const sleepEl = $("egSleepBadge");
    if (sleepEl) sleepEl.textContent = eg.remainingSec > 0 ? `⏱ ${fmtMMSS(eg.remainingSec)}` : "";

    const playBtn = $("egPlayToggleBtn");
    if (playBtn) playBtn.textContent = eg.playing && !eg.paused ? "⏸ 暂停磨耳朵" : "▶ 开始磨耳朵";
    const card = $("egHeroCard");
    if (card) card.classList.toggle("is-playing", eg.playing && !eg.paused);

    // Sync active row highlight in playlist
    document.querySelectorAll(".eg-q-row").forEach((row) => {
      row.classList.toggle("active", Number(row.dataset.egIdx) === eg.index);
    });
    updateBottomNavEarBadge();
  }

  function renderEarGrindSidebar() {
    const sb = $("eargrindSidebarPanel");
    if (!sb) return;
    sb.innerHTML = `
      <div class="review-section">
        <div class="review-heading">🎧 磨耳朵 · 上班/通勤听词</div>
        <div class="ex-side-summary">
          <div><span>当前状态</span><strong class="${eg.playing && !eg.paused ? "ok" : ""}">${eg.playing && !eg.paused ? "播报中" : eg.paused ? "已暂停" : "待机"}</strong></div>
          <div><span>队列进度</span><strong>${eg.queue.length ? `${eg.index + 1} / ${eg.queue.length}` : "0 项"}</strong></div>
          <div><span>安卓锁屏</span><strong class="ok">${hasNativeEarGrind() ? "支持后台常驻" : "浏览器模式"}</strong></div>
        </div>
      </div>
      <div class="review-section">
        <div class="review-heading">快捷歌单切换</div>
        <button class="review-action-card ${eg.source === "all10_shuffle" ? "tr-side-active" : ""}" data-eg-src="all10_shuffle">
          <div class="rac-left"><span class="rac-icon due">🔀</span><div><div class="rac-title">10单元汇总乱序</div><div class="rac-sub">Unit 1–10 全部 2,158 词混播</div></div></div><span class="rac-go">→</span>
        </button>
        <button class="review-action-card ${eg.source === "all10_seq" ? "tr-side-active" : ""}" data-eg-src="all10_seq">
          <div class="rac-left"><span class="rac-icon fav">📚</span><div><div class="rac-title">10单元全量顺序</div><div class="rac-sub">U1→U10 顺贯通听与跟读</div></div></div><span class="rac-go">→</span>
        </button>
        <button class="review-action-card ${eg.source === "lesson" ? "tr-side-active" : ""}" data-eg-src="lesson">
          <div class="rac-left"><span class="rac-icon fav">📘</span><div><div class="rac-title">按课时磨耳朵</div><div class="rac-sub">Unit ${eg.unit} · Lesson ${eg.lesson}</div></div></div><span class="rac-go">→</span>
        </button>
        <button class="review-action-card ${eg.source === "unit" ? "tr-side-active" : ""}" data-eg-src="unit">
          <div class="rac-left"><span class="rac-icon fav">📖</span><div><div class="rac-title">单单元循环洗耳</div><div class="rac-sub">Unit ${eg.unit} 整单元</div></div></div><span class="rac-go">→</span>
        </button>
        <button class="review-action-card ${eg.source === "fuzzy" ? "tr-side-active" : ""}" data-eg-src="fuzzy">
          <div class="rac-left"><span class="rac-icon fuzzy">🔥</span><div><div class="rac-title">模糊 / 错词专攻</div><div class="rac-sub">反复磨掉高频易忘词</div></div></div><span class="rac-go">→</span>
        </button>
        <button class="review-action-card ${eg.source === "listening" ? "tr-side-active" : ""}" data-eg-src="listening">
          <div class="rac-left"><span class="rac-icon due">🎙️</span><div><div class="rac-title">真题听力磨耳朵</div><div class="rac-sub">2025.12 &amp; 2024.06 9套</div></div></div><span class="rac-go">→</span>
        </button>
      </div>
    `;
  }

  function renderEarGrindWorkspace() {
    const el = $("eargrindWorkspace");
    if (!el) return;
    renderEarGrindSidebar();
    const book = bridge.getBook();
    const prog = bridge.getProgress();
    const units = book ? book.units : [];
    const curItem = eg.queue[eg.index] || null;
    const isFav = curItem && curItem.kind === "word" && Boolean(prog?.favorites?.[curItem.id]);
    const isFuzzy = curItem && curItem.kind === "word" && prog?.statuses?.[curItem.id] === "fuzzy";
    const isNative = hasNativeEarGrind();

    const sourceTabs = [
      { key: "all10_shuffle", label: "🔀 10单元汇总乱序" },
      { key: "all10_seq", label: "📚 10单元全量顺序" },
      { key: "lesson", label: "📘 课时词" },
      { key: "unit", label: "📖 整单元" },
      { key: "due", label: "⏰ 到期词" },
      { key: "fuzzy", label: "🔥 模糊词" },
      { key: "fav", label: "★ 收藏夹" },
      { key: "listening", label: "🎙 真题听力" },
    ];

    const modeTabs = [
      { key: "uk_us_cn_ex", label: "🇬🇧英音 + 🇺🇸美音 + 中文 + 例句" },
      { key: "en_cn_ex", label: "英词 + 中文 + 例句" },
      { key: "en_cn", label: "英词 + 中文释义" },
      { key: "en_ex", label: "纯英 (词+例句)" },
      { key: "en_only", label: "极速纯单词" },
    ];

    const winStart = eg.queue.length > 120 ? Math.max(0, eg.index - 20) : 0;
    const winEnd = Math.min(eg.queue.length, winStart + 120);
    const playlistSlice = eg.queue.slice(winStart, winEnd);
    const showOrderGrid = !["listening", "all10_shuffle", "all10_seq"].includes(eg.source);

    el.innerHTML = `
      <header class="ws-header eg-header">
        <div class="ws-title-group">
          <button class="icon-btn desktop-only" id="egToggleSb" title="展开/收起目录">☰</button>
          <div>
            <h2>🎧 磨耳朵 · 上班/通勤随身听词台</h2>
            <p class="ws-sub">${
              isNative
                ? "安卓原生前台媒体引擎已就绪 · 自动记忆进度 · 锁屏 / 切微信均持续后台播报"
                : "戴上耳机闭眼循环听 · 自动记忆听词进度 · 支持英音→美音→中文→场景例句连播"
            }</p>
          </div>
        </div>
        <div class="ws-actions">
          <button class="pill-btn save-btn" id="egSaveNow">💾 保存</button>
          <button class="pill-btn desktop-only" id="egBackStudy">← 返回刷词</button>
        </div>
      </header>

      <div class="tr-scroll eg-scroll">
        <!-- Audio Hero Studio Card -->
        <section id="egHeroCard" class="eg-hero-card ${eg.playing && !eg.paused ? "is-playing" : ""}">
          <div class="eg-hero-top">
            <span class="eg-live-pill">
              <span class="eg-eq-bars"><i></i><i></i><i></i><i></i></span>
              <span id="egCurPhase">${esc(eg.phase)}</span>
            </span>
            <div class="eg-top-right">
              <span id="egSleepBadge" class="eg-sleep-badge">${eg.remainingSec > 0 ? `⏱ ${fmtMMSS(eg.remainingSec)}` : ""}</span>
              <span id="egCurPos" class="eg-pos-pill">${eg.queue.length ? `${eg.index + 1} / ${eg.queue.length}` : "0 / 0"}</span>
            </div>
          </div>

          <div class="eg-hero-main">
            <div id="egCurWord" class="eg-word">${
              curItem ? esc(curItem.kind === "listening" ? curItem.phonetic || curItem.word : curItem.word) : "请选择磨耳朵歌单"
            }</div>
            <div id="egCurIpa" class="eg-ipa">${
              curItem ? esc(curItem.kind === "listening" ? curItem.word : curItem.phonetic || "") : ""
            }</div>
            <div id="egCurCn" class="eg-cn">${
              curItem ? esc(curItem.kind === "listening" ? curItem.exampleEn : curItem.meaning) : "点击下方开始，解放双手磨耳朵"
            }</div>
            <div id="egCurEx" class="eg-ex">${
              curItem
                ? esc(curItem.kind === "listening" ? curItem.exampleCn : curItem.exampleEn || "（本词暂无例句）")
                : ""
            }</div>
            ${
              eg.queue.length > 0 && eg.index > 0
                ? `<div class="eg-resume-bar">
                    <span>🧠 已记住进度：第 ${eg.index + 1} / ${eg.queue.length} 词</span>
                    <button class="eg-resume-btn" data-eg-reset="1">↺ 从头听</button>
                  </div>`
                : ""
            }
          </div>

          <div class="eg-prog-track">
            <div id="egProgFill" class="eg-prog-fill" style="width:${eg.queue.length ? Math.round(((eg.index + 1) / eg.queue.length) * 100) : 0}%"></div>
          </div>

          <div class="eg-transport">
            <button class="eg-ctrl-btn" data-eg-step="-1" title="上一个">⏮</button>
            <button id="egPlayToggleBtn" class="eg-play-btn" data-eg-toggle="1">${eg.playing && !eg.paused ? "⏸ 暂停磨耳朵" : eg.index > 0 ? "▶ 继续磨耳朵" : "▶ 开始磨耳朵"}</button>
            <button class="eg-ctrl-btn" data-eg-step="1" title="下一个">⏭</button>
            ${eg.playing ? `<button class="eg-ctrl-btn stop" data-eg-stop="1" title="停止后台播报">⏹</button>` : ""}
          </div>

          ${
            curItem && curItem.kind === "word"
              ? `
            <div class="eg-quick-tags">
              <button class="eg-tag-btn ${isFav ? "active" : ""}" data-eg-fav="${esc(curItem.id)}">${isFav ? "★ 已收藏" : "☆ 收藏此词"}</button>
              <button class="eg-tag-btn ${isFuzzy ? "warn" : ""}" data-eg-fuzzy="${esc(curItem.id)}">${isFuzzy ? "🟠 已标模糊" : "🟠 听不懂·标模糊"}</button>
              <button class="eg-tag-btn" data-eg-jump="${esc(curItem.id)}">📖 看详情词卡</button>
            </div>`
              : ""
          }
        </section>

        <!-- Playlist Source & Rhythm Configuration -->
        <section class="tr-card eg-config-card">
          <div class="eg-cfg-block">
            <div class="tr-sub-label">1. 选择磨耳朵内容源</div>
            <div class="eg-chip-row">
              ${sourceTabs
                .map((t) => `<button class="ebb-filter ${eg.source === t.key ? "active" : ""}" data-eg-src="${t.key}">${t.label}</button>`)
                .join("")}
            </div>
            ${
              eg.source === "all10_shuffle"
                ? `<div class="eg-unit-row">
                    <span class="tr-hint">已汇总 Unit 1–10 全部核心词共 ${eg.queue.length} 个（打乱顺序已记住）</span>
                    <button class="eg-reshuffle-btn" data-eg-reshuffle="1">🔀 重新洗牌</button>
                  </div>`
                : eg.source === "all10_seq"
                  ? `<div class="eg-unit-row"><span class="tr-hint">按 Unit 1 L1 → Unit 10 L4 顺序连播，共 ${eg.queue.length} 个核心词，支持跟读与长期打卡</span></div>`
                  : ""
            }
            ${
              eg.source === "lesson" || eg.source === "unit"
                ? `
              <div class="eg-unit-row">
                <select id="egUnitSel" class="tr-select">
                  ${units.map((u) => `<option value="${u.unit}" ${u.unit === eg.unit ? "selected" : ""}>${esc(u.title)} (${u.part === 1 ? "核心" : "基础"})</option>`).join("")}
                </select>
                ${
                  eg.source === "lesson"
                    ? `<select id="egLessonSel" class="tr-select">
                         ${[1, 2, 3, 4].map((l) => `<option value="${l}" ${l === eg.lesson ? "selected" : ""}>Lesson ${l}</option>`).join("")}
                       </select>`
                    : ""
                }
              </div>`
                : ""
            }
          </div>

          ${
            eg.source !== "listening"
              ? `
            <div class="eg-cfg-block">
              <div class="tr-sub-label">2. 播报顺序（默认：英音 → 美音 → 中文 → 场景例句）</div>
              <div class="eg-chip-row">
                ${modeTabs
                  .map((m) => `<button class="ebb-filter ${eg.mode === m.key ? "active" : ""}" data-eg-mode="${m.key}">${m.label}</button>`)
                  .join("")}
              </div>
            </div>`
              : ""
          }

          <div class="eg-cfg-grid">
            ${
              eg.source !== "listening" && eg.mode !== "uk_us_cn_ex"
                ? `
              <div class="eg-cfg-mini">
                <span class="tr-hint">单词重复</span>
                <div class="tr-btn-row">
                  ${[1, 2, 3].map((n) => `<button class="mini-pill ${eg.repeat === n ? "active" : ""}" data-eg-rep="${n}">${n}遍</button>`).join("")}
                </div>
              </div>`
                : ""
            }
            <div class="eg-cfg-mini">
              <span class="tr-hint">语速</span>
              <div class="tr-btn-row">
                ${[0.8, 0.9, 1.0, 1.15, 1.3].map((r) => `<button class="mini-pill ${Math.abs(eg.rate - r) < 0.02 ? "active" : ""}" data-eg-rate="${r}">${r}x</button>`).join("")}
              </div>
            </div>
            <div class="eg-cfg-mini">
              <span class="tr-hint">定时关闭</span>
              <div class="tr-btn-row">
                ${[
                  { v: 0, l: "不限" },
                  { v: 15, l: "15分" },
                  { v: 30, l: "30分" },
                  { v: 60, l: "60分" },
                ]
                  .map((t) => `<button class="mini-pill ${eg.sleepMin === t.v ? "active" : ""}" data-eg-sleep="${t.v}">${t.l}</button>`)
                  .join("")}
              </div>
            </div>
            ${
              showOrderGrid
                ? `
              <div class="eg-cfg-mini">
                <span class="tr-hint">播放顺序</span>
                <div class="tr-btn-row">
                  <button class="mini-pill ${!eg.shuffle ? "active" : ""}" data-eg-shuf="0">顺序</button>
                  <button class="mini-pill ${eg.shuffle ? "active" : ""}" data-eg-shuf="1">🔀 随机</button>
                </div>
              </div>`
                : ""
            }
          </div>
        </section>

        <!-- Queue Preview List -->
        <section class="tr-card">
          <div class="tr-card-head">
            <h3 class="tr-title">📋 当前磨耳朵歌单（点击任意一条立即开播）</h3>
            <span class="tr-hint">${eg.queue.length ? `当前第 ${eg.index + 1} / 共 ${eg.queue.length} 条` : "共 0 条"}</span>
          </div>
          <div class="eg-queue-list">
            ${
              playlistSlice.length
                ? playlistSlice
                    .map((it, offset) => {
                      const realIdx = winStart + offset;
                      return `
                    <button class="eg-q-row ${realIdx === eg.index ? "active" : ""}" data-eg-idx="${realIdx}">
                      <span class="eg-q-num">${String(realIdx + 1).padStart(2, "0")}</span>
                      <div class="eg-q-text">
                        <div class="eg-q-w">${esc(it.kind === "listening" ? it.exampleEn.slice(0, 72) : it.word)}</div>
                        <div class="eg-q-m">${esc(it.kind === "listening" ? it.exampleCn : it.meaning)}</div>
                      </div>
                      <span class="eg-q-go">${realIdx === eg.index && eg.playing && !eg.paused ? "🔊" : "▶"}</span>
                    </button>`;
                    })
                    .join("")
                : `<div class="ebb-m-empty">该歌单目前暂无单词，试试切换「10单元汇总乱序」或「课时词」吧！</div>`
            }
          </div>
        </section>
      </div>
    `;
  }

  // ==================== MOBILE BOTTOM SHEET (UNIT / LESSON / SEARCH) ====================
  function openMobileUnitSheet() {
    const sheet = $("mobileUnitSheet");
    if (!sheet) return;
    renderMobileUnitSheetBody();
    sheet.classList.remove("hidden");
  }

  function closeMobileUnitSheet() {
    const sheet = $("mobileUnitSheet");
    if (sheet) sheet.classList.add("hidden");
  }

  function renderMobileUnitSheetBody() {
    const body = $("mobileUnitSheetBody");
    const book = bridge.getBook();
    const prog = bridge.getProgress();
    const loc = bridge.getCurrentLocation();
    if (!body || !book) return;

    const q = eg.sheetSearch.trim().toLowerCase();
    let contentHtml = "";

    if (q) {
      const hits = [];
      for (const u of book.units) {
        for (const l of u.lessons) {
          for (const w of l.words) {
            if (w.word.toLowerCase().includes(q) || (w.meaning && w.meaning.toLowerCase().includes(q))) {
              hits.push({ w, u: u.unit, l: l.lesson });
              if (hits.length >= 30) break;
            }
          }
          if (hits.length >= 30) break;
        }
        if (hits.length >= 30) break;
      }
      contentHtml = hits.length
        ? `<div class="ms-search-list">${hits
            .map(
              (h) => `
            <button class="ms-sr-row" data-ms-jump="${esc(h.w.id)}">
              <div><strong>${esc(h.w.word)}</strong><span>${esc(h.w.meaning || "")}</span></div>
              <small>U${h.u}·L${h.l}</small>
            </button>`
            )
            .join("")}</div>`
        : `<div class="ebb-m-empty">未找到匹配单词</div>`;
    } else {
      const units = book.units.filter((u) => u.part === eg.sheetPart);
      contentHtml = `
        <div class="ms-part-switch">
          <button class="ebb-filter ${eg.sheetPart === 1 ? "active" : ""}" data-ms-part="1">Part 1 核心词 (U1–10)</button>
          <button class="ebb-filter ${eg.sheetPart === 2 ? "active" : ""}" data-ms-part="2">Part 2 基础词 (U11–14)</button>
        </div>
        <div class="ms-unit-cards">
          ${units
            .map((u) => {
              const lessonBtns = u.lessons
                .map((l) => {
                  const mCnt = l.words.filter((w) => prog?.statuses?.[w.id] === "mastered").length;
                  const active = loc.mode === "lesson" && loc.unit === u.unit && loc.lesson === l.lesson;
                  return `
                    <button class="ms-lesson-pill ${active ? "active" : ""}" data-ms-ul="${u.unit}:${l.lesson}">
                      <span>L${l.lesson}</span>
                      <small>${mCnt}/${l.words.length}</small>
                    </button>`;
                })
                .join("");
              return `
                <div class="ms-unit-card">
                  <div class="ms-uc-title">${esc(u.title)}</div>
                  <div class="ms-lesson-grid">${lessonBtns}</div>
                </div>`;
            })
            .join("")}
        </div>`;
    }

    const dueCnt = bridge.getDueWords().length;
    const fzCnt = bridge.getFuzzyWords().length;
    const favCnt = bridge.getFavoriteWords().length;

    body.innerHTML = `
      <input id="msSearchInput" type="search" class="ms-search" value="${esc(eg.sheetSearch)}" placeholder="🔍 搜索全书 7,600+ 单词或中文释义..." />
      <div class="ms-drill-row">
        <button class="ms-drill-chip due" data-ms-drill="due">⏰ 到期复习 (${dueCnt})</button>
        <button class="ms-drill-chip fuzzy" data-ms-drill="fuzzy">🔥 模糊本 (${fzCnt})</button>
        <button class="ms-drill-chip fav" data-ms-drill="fav">★ 收藏夹 (${favCnt})</button>
      </div>
      ${contentHtml}
    `;
  }

  // ==================== MOBILE BOTTOM NAV & SWIPE GESTURES ====================
  function syncMobileNav(viewName) {
    const nav = $("mobileBottomNav");
    const trBar = $("mobileTrainingBar");
    const isTraining = ["writing", "listening", "reading", "exam"].includes(viewName);
    if (isTraining) eg.lastTrainingTab = viewName;

    if (nav) {
      nav.querySelectorAll(".mbn-item").forEach((b) => {
        const k = b.dataset.mnav;
        const active = k === viewName || (k === "training" && isTraining);
        b.classList.toggle("active", active);
      });
    }
    if (trBar) {
      trBar.classList.toggle("hidden", !isTraining);
      trBar.querySelectorAll(".mtb-btn").forEach((b) => {
        b.classList.toggle("active", b.dataset.mtab === viewName);
      });
    }
    updateBottomNavEarBadge();
  }

  function bindSwipeOnWordCard() {
    const card = $("wordCard");
    if (!card) return;
    let startX = 0;
    let startY = 0;
    let dragging = false;
    let lockedAxis = null;

    card.addEventListener(
      "touchstart",
      (e) => {
        if (e.touches.length !== 1) return;
        startX = e.touches[0].clientX;
        startY = e.touches[0].clientY;
        dragging = true;
        lockedAxis = null;
        card.style.transition = "none";
      },
      { passive: true }
    );

    card.addEventListener(
      "touchmove",
      (e) => {
        if (!dragging || e.touches.length !== 1) return;
        const dx = e.touches[0].clientX - startX;
        const dy = e.touches[0].clientY - startY;
        if (!lockedAxis) {
          if (Math.abs(dx) > 12 || Math.abs(dy) > 12) {
            lockedAxis = Math.abs(dx) > Math.abs(dy) * 1.2 ? "x" : "y";
          }
        }
        if (lockedAxis === "x") {
          const clamped = Math.max(-130, Math.min(130, dx));
          card.style.transform = `translateX(${clamped}px) rotate(${(clamped / 45).toFixed(2)}deg)`;
          card.classList.toggle("swipe-right-hint", dx > 48);
          card.classList.toggle("swipe-left-hint", dx < -48);
        }
      },
      { passive: true }
    );

    const endTouch = (e) => {
      if (!dragging) return;
      dragging = false;
      card.style.transition = "transform 0.18s ease";
      card.style.transform = "";
      card.classList.remove("swipe-right-hint", "swipe-left-hint");
      if (lockedAxis === "x" && e.changedTouches && e.changedTouches[0]) {
        const dx = e.changedTouches[0].clientX - startX;
        if (dx > 72) {
          bridge.markCurrentAndNext("mastered");
        } else if (dx < -72) {
          bridge.markCurrentAndNext("fuzzy");
        }
      }
      lockedAxis = null;
    };

    card.addEventListener("touchend", endTouch, { passive: true });
    card.addEventListener("touchcancel", endTouch, { passive: true });
  }

  // Android Hardware Back Button Handler
  window.__handleAndroidBack = () => {
    const sheet = $("mobileUnitSheet");
    if (sheet && !sheet.classList.contains("hidden")) {
      closeMobileUnitSheet();
      return true;
    }
    if (typeof bridge.anyModalOpen === "function" && bridge.anyModalOpen()) {
      bridge.closeAllModals();
      return true;
    }
    if (bridge.getActiveView() !== "study") {
      bridge.backToStudy();
      return true;
    }
    return false;
  };

  function bindMobileAndEarGrindEvents() {
    // Mobile crumb tap -> open sleek bottom sheet unit picker
    const crumb = $("crumbLesson");
    if (crumb) {
      crumb.addEventListener("click", () => {
        if (window.innerWidth <= 820 || bridge.isAndroidApp()) {
          openMobileUnitSheet();
        }
      });
    }

    // Intercept sidebar toggle on mobile to open bottom sheet instead of cramped drawer
    const sbToggle = $("btnToggleSidebar");
    if (sbToggle) {
      sbToggle.addEventListener(
        "click",
        (e) => {
          if (window.innerWidth <= 820 || bridge.isAndroidApp()) {
            e.preventDefault();
            e.stopImmediatePropagation();
            openMobileUnitSheet();
          }
        },
        true
      );
    }

    // Mobile bottom nav
    const nav = $("mobileBottomNav");
    if (nav) {
      nav.addEventListener("click", (e) => {
        const btn = e.target.closest("[data-mnav]");
        if (!btn) return;
        const target = btn.dataset.mnav;
        if (target === "study") {
          bridge.backToStudy();
        } else if (target === "training") {
          bridge.switchSidebarTab(eg.lastTrainingTab || "writing");
        } else {
          bridge.switchSidebarTab(target);
        }
      });
    }

    // Mobile training strip
    const trBar = $("mobileTrainingBar");
    if (trBar) {
      trBar.addEventListener("click", (e) => {
        const btn = e.target.closest("[data-mtab]");
        if (!btn) return;
        eg.lastTrainingTab = btn.dataset.mtab;
        bridge.switchSidebarTab(btn.dataset.mtab);
      });
    }

    // Mobile bottom sheet interactions
    document.addEventListener("click", (e) => {
      if (e.target.closest("[data-close-msheet]")) {
        closeMobileUnitSheet();
        return;
      }
      const pBtn = e.target.closest("[data-ms-part]");
      if (pBtn) {
        eg.sheetPart = Number(pBtn.dataset.msPart);
        renderMobileUnitSheetBody();
        return;
      }
      const ulBtn = e.target.closest("[data-ms-ul]");
      if (ulBtn) {
        const [u, l] = ulBtn.dataset.msUl.split(":").map(Number);
        closeMobileUnitSheet();
        bridge.loadLesson(u, l, { index: 0, autoSpeak: true });
        return;
      }
      const dBtn = e.target.closest("[data-ms-drill]");
      if (dBtn) {
        closeMobileUnitSheet();
        bridge.startDrillByKind(dBtn.dataset.msDrill);
        return;
      }
      const jBtn = e.target.closest("[data-ms-jump]");
      if (jBtn) {
        closeMobileUnitSheet();
        bridge.jumpToWordById(jBtn.dataset.msJump);
        return;
      }

      // Ear-Grind workspace & sidebar clicks
      if (!e.target.closest("#eargrindWorkspace, #eargrindSidebarPanel")) return;

      if (e.target.closest("#egToggleSb")) {
        bridge.toggleSidebar();
        return;
      }
      if (e.target.closest("#egSaveNow")) {
        bridge.saveProgressNow({ showToast: true });
        return;
      }
      if (e.target.closest("#egBackStudy")) {
        bridge.backToStudy();
        return;
      }

      if (e.target.closest("[data-eg-toggle]")) {
        if (eg.playing && !eg.paused) pauseEarGrind();
        else startOrResumeEarGrind();
        return;
      }
      if (e.target.closest("[data-eg-stop]")) {
        stopEarGrind();
        return;
      }
      const stepBtn = e.target.closest("[data-eg-step]");
      if (stepBtn) {
        stepEarGrind(Number(stepBtn.dataset.egStep));
        return;
      }

      if (e.target.closest("[data-eg-reset]")) {
        const wasPlaying = eg.playing && !eg.paused;
        eg.index = 0;
        eg.resumedFrom = null;
        persistEarGrindMem({ immediate: true, updateBookmark: true });
        bridge.showToast("↺ 已重置为从第 1 词开始播放");
        if (wasPlaying && eg.queue.length) startOrResumeEarGrind(0);
        else renderEarGrindWorkspace();
        return;
      }
      if (e.target.closest("[data-eg-reshuffle]")) {
        reshuffleAll10();
        return;
      }

      const srcBtn = e.target.closest("[data-eg-src]");
      if (srcBtn) {
        const wasPlaying = eg.playing && !eg.paused;
        eg.source = srcBtn.dataset.egSrc;
        buildQueue({ restoreBookmark: true }).then(() => {
          persistEarGrindMem({ immediate: true, updateBookmark: false });
          if (wasPlaying && eg.queue.length) startOrResumeEarGrind(eg.index);
          else renderEarGrindWorkspace();
        });
        return;
      }
      const modeBtn = e.target.closest("[data-eg-mode]");
      if (modeBtn) {
        eg.mode = modeBtn.dataset.egMode;
        persistEarGrindMem({ immediate: true, updateBookmark: false });
        if (eg.playing && !eg.paused) startOrResumeEarGrind(eg.index);
        else renderEarGrindWorkspace();
        return;
      }
      const repBtn = e.target.closest("[data-eg-rep]");
      if (repBtn) {
        eg.repeat = Number(repBtn.dataset.egRep);
        persistEarGrindMem({ immediate: true, updateBookmark: false });
        if (eg.playing && !eg.paused) startOrResumeEarGrind(eg.index);
        else renderEarGrindWorkspace();
        return;
      }
      const rateBtn = e.target.closest("[data-eg-rate]");
      if (rateBtn) {
        eg.rate = Number(rateBtn.dataset.egRate);
        persistEarGrindMem({ immediate: true, updateBookmark: false });
        if (eg.playing && !eg.paused) startOrResumeEarGrind(eg.index);
        else renderEarGrindWorkspace();
        return;
      }
      const sleepBtn = e.target.closest("[data-eg-sleep]");
      if (sleepBtn) {
        eg.sleepMin = Number(sleepBtn.dataset.egSleep);
        persistEarGrindMem({ immediate: true, updateBookmark: false });
        if (eg.playing && !eg.paused) {
          if (hasNativeEarGrind()) startOrResumeEarGrind(eg.index);
          else {
            startWebSleepTimer();
            renderEarGrindWorkspace();
          }
        } else {
          renderEarGrindWorkspace();
        }
        return;
      }
      const shufBtn = e.target.closest("[data-eg-shuf]");
      if (shufBtn) {
        eg.shuffle = shufBtn.dataset.egShuf === "1";
        buildQueue({ restoreBookmark: true }).then(() => {
          persistEarGrindMem({ immediate: true, updateBookmark: false });
          if (eg.playing && !eg.paused) startOrResumeEarGrind(eg.index);
          else renderEarGrindWorkspace();
        });
        return;
      }
      const rowBtn = e.target.closest("[data-eg-idx]");
      if (rowBtn) {
        startOrResumeEarGrind(Number(rowBtn.dataset.egIdx));
        return;
      }
      const favBtn = e.target.closest("[data-eg-fav]");
      if (favBtn) {
        const added = bridge.toggleFavoriteById(favBtn.dataset.egFav);
        bridge.showToast(added ? "★ 已加入生词收藏夹" : "已取消收藏");
        renderEarGrindWorkspace();
        return;
      }
      const fzBtn = e.target.closest("[data-eg-fuzzy]");
      if (fzBtn) {
        bridge.markWordStatusById(fzBtn.dataset.egFuzzy, "fuzzy");
        bridge.showToast("🟠 已加入模糊错词本，稍后重点回炉");
        renderEarGrindWorkspace();
        return;
      }
      const jumpBtn = e.target.closest("[data-eg-jump]");
      if (jumpBtn) {
        bridge.jumpToWordById(jumpBtn.dataset.egJump);
        return;
      }
    });

    document.addEventListener("change", (e) => {
      if (e.target.id === "egUnitSel") {
        eg.unit = Number(e.target.value);
        buildQueue({ restoreBookmark: true }).then(() => {
          persistEarGrindMem({ immediate: true, updateBookmark: false });
          if (eg.playing && !eg.paused) startOrResumeEarGrind(eg.index);
          else renderEarGrindWorkspace();
        });
      } else if (e.target.id === "egLessonSel") {
        eg.lesson = Number(e.target.value);
        buildQueue({ restoreBookmark: true }).then(() => {
          persistEarGrindMem({ immediate: true, updateBookmark: false });
          if (eg.playing && !eg.paused) startOrResumeEarGrind(eg.index);
          else renderEarGrindWorkspace();
        });
      }
    });

    document.addEventListener("input", (e) => {
      if (e.target.id === "msSearchInput") {
        eg.sheetSearch = e.target.value;
        const pos = e.target.selectionStart;
        renderMobileUnitSheetBody();
        const inp = $("msSearchInput");
        if (inp) {
          inp.focus();
          inp.setSelectionRange(pos, pos);
        }
      }
    });

    window.addEventListener("beforeunload", () => {
      if (eg.queue.length > 0) persistEarGrindMem({ immediate: true, updateBookmark: true });
    });
    document.addEventListener("visibilitychange", () => {
      if (document.visibilityState === "hidden" && eg.queue.length > 0) {
        persistEarGrindMem({ immediate: true, updateBookmark: true });
      }
    });
  }

  function onViewChange(viewName) {
    syncMobileNav(viewName);
    if (viewName === "eargrind") {
      const loc = bridge.getCurrentLocation();
      if (!eg.playing && !eg.memLoaded && eg.source === "lesson") {
        eg.unit = loc.unit || 1;
        eg.lesson = loc.lesson || 1;
      }
      if (!eg.queue.length || !eg.playing) {
        buildQueue({ restoreBookmark: true }).then(() => renderEarGrindWorkspace());
      } else {
        renderEarGrindWorkspace();
      }
    }
  }

  function onProgressSynced() {
    if (eg.playing) return;
    hydrateEarGrindMem();
    buildQueue({ restoreBookmark: true }).then(() => {
      if (bridge.getActiveView() === "eargrind") {
        renderEarGrindWorkspace();
      } else {
        renderEarGrindSidebar();
      }
    });
  }

  window.WordFlowMobile = {
    onViewChange,
    onProgressSynced,
    openUnitSheet: openMobileUnitSheet,
  };

  bridge.onReady(() => {
    const loc = bridge.getCurrentLocation();
    eg.unit = loc.unit || 1;
    eg.lesson = loc.lesson || 1;
    hydrateEarGrindMem();
    bindMobileAndEarGrindEvents();
    bindSwipeOnWordCard();
    syncMobileNav(bridge.getActiveView());
    buildQueue({ restoreBookmark: true }).then(() => renderEarGrindSidebar());
  });
})();
