#!/usr/bin/env python3
"""
Parse work/ocr_pages.jsonl (extracted from 英语六级你还在背单词吗.pdf)
into clean structured data/book_data.json.
"""
from __future__ import annotations

import json
import os
import re
import subprocess
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
OCR_JSONL = BASE_DIR / "work" / "ocr_pages.jsonl"
OUT_JSON = BASE_DIR / "data" / "book_data.json"
REF_WORDS_JS = Path(os.environ.get("CET6_REF_WORDS_JS") or (BASE_DIR / "work" / "ref_words_data.js"))
SYS_DICT = Path("/usr/share/dict/words")

PART1_TOC = [
    (1, "Unit 1 · 词以群记", [(1, 2, 5), (2, 6, 11), (3, 12, 17), (4, 18, 22)]),
    (2, "Unit 2 · 词以群记", [(1, 23, 31), (2, 32, 37), (3, 38, 41), (4, 42, 47)]),
    (3, "Unit 3 · 词以群记", [(1, 48, 54), (2, 55, 59), (3, 60, 67), (4, 68, 72)]),
    (4, "Unit 4 · 词以群记", [(1, 73, 78), (2, 79, 85), (3, 86, 92), (4, 93, 103)]),
    (5, "Unit 5 · 词以群记", [(1, 104, 110), (2, 111, 117), (3, 118, 124), (4, 125, 132)]),
    (6, "Unit 6 · 词以群记", [(1, 133, 143), (2, 144, 149), (3, 150, 155), (4, 156, 160)]),
    (7, "Unit 7 · 词以群记", [(1, 161, 168), (2, 169, 176), (3, 177, 183), (4, 184, 189)]),
    (8, "Unit 8 · 词以群记", [(1, 190, 197), (2, 198, 204), (3, 205, 212), (4, 213, 218)]),
    (9, "Unit 9 · 词以群记", [(1, 219, 225), (2, 226, 232), (3, 233, 239), (4, 240, 246)]),
    (10, "Unit 10 · 词以群记", [(1, 247, 256), (2, 257, 266), (3, 267, 275), (4, 276, 284)]),
]

PART2_TOC = [
    (11, "Unit 11 · 词以序记 (A–D)", [(1, 286, 289), (2, 290, 293), (3, 294, 297), (4, 298, 301)]),
    (12, "Unit 12 · 词以序记 (E–L)", [(1, 302, 305), (2, 306, 309), (3, 310, 313), (4, 314, 317)]),
    (13, "Unit 13 · 词以序记 (M–R)", [(1, 318, 321), (2, 322, 325), (3, 326, 329), (4, 330, 333)]),
    (14, "Unit 14 · 词以序记 (S–Z)", [(1, 334, 337), (2, 338, 341)]),
]


def load_reference_dicts() -> tuple[dict[str, str], set[str]]:
    known: set[str] = set()
    ipa_map: dict[str, str] = {}

    if SYS_DICT.exists():
        for line in SYS_DICT.read_text("utf-8", errors="ignore").splitlines():
            w = line.strip().lower()
            if w:
                known.add(w)

    if REF_WORDS_JS.exists():
        node_script = r"""
const fs = require("fs");
const vm = require("vm");
const code = fs.readFileSync(process.argv[1], "utf8");
const sandbox = { window: {} };
vm.runInNewContext(code, sandbox);
const d = sandbox.window.CET6_DATA;
const ipa = {};
const words = new Set();
for (const u of (d.coreUnits || [])) {
  for (const l of (u.lessons || [])) {
    for (const w of (l.words || [])) {
      if (w.word) {
        words.add(w.word.toLowerCase());
        if (w.phonetic) ipa[w.word.toLowerCase()] = w.phonetic;
      }
      for (const dv of (w.derivations || [])) {
        if (dv.word) {
          words.add(dv.word.toLowerCase());
          if (dv.phonetic) ipa[dv.word.toLowerCase()] = dv.phonetic;
        }
      }
    }
  }
}
for (const fu of (d.flashUnits || [])) {
  const list = fu.words || (fu.lessons || []).flatMap(l => l.words || []);
  for (const w of list) {
    if (w.word) {
      words.add(w.word.toLowerCase());
      if (w.phonetic && !ipa[w.word.toLowerCase()]) ipa[w.word.toLowerCase()] = w.phonetic;
    }
  }
}
for (const deck of Object.values(d.flashCardDecks || {})) {
  for (const c of (deck.words || deck.cards || [])) {
    if (c.word) words.add(c.word.toLowerCase());
  }
}
console.log(JSON.stringify({ ipa, words: Array.from(words) }));
"""
        proc = subprocess.run(
            ["node", "-e", node_script, str(REF_WORDS_JS)],
            capture_output=True,
            text=True,
            check=False,
        )
        if proc.returncode == 0 and proc.stdout.strip():
            payload = json.loads(proc.stdout)
            ipa_map.update(payload.get("ipa", {}))
            known.update(payload.get("words", []))

    return ipa_map, known


OCR_WORD_FIXES = {
    "parllament": "parliament",
    "barrler": "barrier",
    "crlcket": "cricket",
    "manoeurvre": "manoeuvre",
    "200": "zoo",
    "200m": "zoom",
    "zero": "zero",
    "wrlsi": "wrist",
    "wrlling": "writing",
    "wortbwhile": "worthwhile",
    "wortby": "worthy",
    "yeuh": "yeah",
    "vold": "void",
    "ag(e)ing": "ag(e)ing",
}


def repair_english_word(raw: str, known: set[str], meaning_hint: str = "") -> str:
    w = raw.strip().strip(".,;:!?\"'").replace("’", "'").replace("‘", "'")
    w = w.replace("（", "(").replace("）", ")")
    w = re.sub(r"\s+", " ", w)
    # Clean "manoeurvre, maneuver" -> "manoeuvre / maneuver"
    if "," in w and "/" not in w:
        parts = [p.strip() for p in w.split(",") if p.strip()]
        if len(parts) == 2 and all(re.fullmatch(r"[A-Za-z\-']+", p) for p in parts):
            w = " / ".join(repair_english_word(p, known, meaning_hint) for p in parts)
            return w

    low = w.lower()
    if low in OCR_WORD_FIXES:
        return OCR_WORD_FIXES[low]

    if w.endswith("s") and "adj." in meaning_hint and "n." not in meaning_hint:
        for cand in (w[:-1] + "us", w[:-2] + "us", w[:-3] + "ous", w[:-2] + "ous"):
            if cand.lower() in known:
                return cand

    if low in known:
        return w

    if "/" in w or "(" in w:
        return w

    if re.fullmatch(r"[A-Za-z0-9\-']+", w):
        candidates = []
        if w.startswith("2"):
            candidates.append("z" + w[1:])
        if "l" in w:
            candidates.append(w.replace("l", "i"))
            for m in re.finditer("l", w):
                candidates.append(w[: m.start()] + "i" + w[m.end() :])
        if "i" in w:
            for m in re.finditer("i", w):
                candidates.append(w[: m.start()] + "l" + w[m.end() :])
        if "1" in w:
            candidates.append(w.replace("1", "l"))
            candidates.append(w.replace("1", "i"))
        if "0" in w:
            candidates.append(w.replace("0", "o"))
        if "rn" in w:
            candidates.append(w.replace("rn", "m"))
        if "cl" in w:
            candidates.append(w.replace("cl", "d"))
        if "b" in w:
            for m in re.finditer("b", w):
                candidates.append(w[: m.start()] + "h" + w[m.end() :])
        if "I" in w:
            candidates.append(w.replace("I", "t"))
            candidates.append(w.replace("I", "l"))
        if w.endswith("s") and "adj." in meaning_hint and "n." not in meaning_hint:
            if w[:-1].lower() + "us" in known:
                candidates.append(w[:-1] + "us")
            if w[:-2].lower() + "ous" in known:
                candidates.append(w[:-2] + "ous")
        for cand in candidates:
            if cand.lower() in known:
                return cand
    return w


def normalize_ipa(raw_ipa: str) -> str:
    if not raw_ipa:
        return ""
    s = raw_ipa.strip().replace("／", "/").replace("（", "(").replace("）", ")").replace("'", "ˈ").replace("，", ",").replace(":", "ː")
    if not s.startswith("/"):
        s = "/" + s
    if not s.endswith("/"):
        s = s + "/"
    inner = s[1:-1].strip()
    inner = inner.replace("cem", "æm").replace("aː", "ɑː").replace("oː", "ɔː").replace("3ː", "ɜː")
    inner = re.sub(r"\s+", " ", inner)
    return f"/{inner}/"


def lookup_or_clean_ipa(word: str, raw_ipa: str, ipa_map: dict[str, str]) -> str:
    low = word.lower().strip()
    if low in ipa_map:
        return ipa_map[low]
    if "/" in low:
        first = low.split("/")[0].strip()
        if first in ipa_map:
            return ipa_map[first]
    clean = re.sub(r"\(([^)]+)\)", r"\1", low)
    if clean in ipa_map:
        return ipa_map[clean]
    return normalize_ipa(raw_ipa)


def has_cjk(text: str) -> bool:
    return bool(re.search(r"[\u4e00-\u9fff]", text))


def is_banner_noise(line: dict) -> bool:
    t = line["text"].strip()
    y = line["y"]
    if y < 0.14 and re.match(r"^(Lesson\s*\d+|Unit\s*\d+|PART\s*\d+|词以群记.*抓核心|学函|晓艳英语)", t, re.I):
        return True
    if re.search(r"本单元已学习|个词群|个扩展词|Congratulations", t):
        return True
    return False


def split_en_cn(text: str) -> tuple[str, str]:
    # Strip any stray CJK/symbol OCR artifact of the blue 例 icon at the very beginning before an English sentence
    cleaned = re.sub(r"^(?:[\u4e00-\u9fff]{1,2}[）)\s]*|[（(\[]?[\u4e00-\u9fff][）)\]]\s*)+(?=[A-Z\"'“‘])", "", text.strip())
    # Also strip stray lowercase/digit/symbol prefix before a capitalized English sentence
    cleaned = re.sub(r"^(?:[例@©®①②③④⑤⑥●•·♥♦♣♠&\d]+[）)\s]*|[^\x00-\x7f]{1,2}\s+)(?=[A-Z\"'“‘])", "", cleaned)

    # Find Chinese translation: first CJK char that appears AFTER at least 4 ASCII letters
    ascii_seen = 0
    for i, ch in enumerate(cleaned):
        if ("a" <= ch <= "z") or ("A" <= ch <= "Z"):
            ascii_seen += 1
        elif "\u4e00" <= ch <= "\u9fff" and ascii_seen >= 4:
            return cleaned[:i].strip(), cleaned[i:].strip()
    if ascii_seen >= 4:
        return cleaned.strip(), ""
    m = re.search(r"[\u4e00-\u9fff]", cleaned)
    if not m:
        return cleaned.strip(), ""
    return cleaned[: m.start()].strip(), cleaned[m.start() :].strip()


def clean_tip_lines(lines: list[str]) -> tuple[str, str]:
    # Filter out standalone OCR icon noise lines like "（2（音", "KC", "（2組", "（2（位）"
    filtered = []
    for raw in lines:
        s = raw.strip()
        if not s:
            continue
        if re.fullmatch(r"[（(\[【]?[0-9A-Za-z]{1,3}[）)\]】]?", s):
            continue
        if re.fullmatch(r"[（(\[【]?2?[（(]?[音位組组腿态商包内闻正望]{1,3}[）)\]】]?", s):
            continue
        filtered.append(s)

    joined = " ".join(filtered)
    joined = re.sub(r"\s+", " ", joined).strip()
    tip_type = ""
    for kw in ["谐音", "构词", "联想", "对照"]:
        if kw in joined:
            tip_type = kw
            break
    m = re.search(r"(谐音|构词|联想|对照)", joined)
    if m and m.start() < 18:
        rest = joined[m.end() :].lstrip(")）】] ：:>")
        tip_text = rest
    else:
        tip_text = re.sub(r"^(?:[（(\[【@©®\dA-Za-z]{1,4}[）)\]】]?\s*)+", "", joined)
        if not tip_text or len(tip_text) < len(joined) * 0.4:
            tip_text = joined
    # Strip trailing icon noise like " （2（音"
    tip_text = re.sub(r"\s*[（(]?2[（(][音位組组][）)]?$", "", tip_text).strip()
    if not tip_type:
        if "发音类似" in tip_text or "音似" in tip_text:
            tip_type = "谐音"
        elif "+" in tip_text and any(k in tip_text for k in ("前缀", "后缀", "词根")):
            tip_type = "构词"
        elif "联想" in tip_text:
            tip_type = "联想"
    return tip_type, tip_text


def clean_example_lines(lines: list[str]) -> tuple[str, str]:
    if not lines:
        return "", ""
    cleaned_lines = []
    for idx, raw in enumerate(lines):
        s = raw.strip()
        if idx == 0:
            s = re.sub(r"^[例@©®①②③④⑤⑥●•·♥♦♣♠&\d]+\s*[）)]*\s*", "", s)
            m = re.match(r"^([B-HJ-Zbcdfghjklmnpqrstuvwxyz])\s+([A-Z\"'“].*)$", s)
            if m:
                s = m.group(2)
        cleaned_lines.append(s)

    joined = ""
    for part in cleaned_lines:
        if not joined:
            joined = part
        elif joined.endswith("-") and part and part[0].isalpha():
            joined = joined[:-1] + part
        elif has_cjk(joined[-1:]) and has_cjk(part[:1]):
            joined += part
        else:
            joined += " " + part

    en, cn = split_en_cn(joined)
    cn = re.sub(r"\s+", "", cn)
    en = re.sub(r"\s+([,.!?;:])", r"\1", en).strip()
    if len(en.split()) < 3 and "→" in joined:
        return "", ""
    return en, cn


def parse_derivations(lines: list[str], ipa_map: dict[str, str], known: set[str]) -> list[dict]:
    if not lines:
        return []
    cleaned = []
    for idx, raw in enumerate(lines):
        s = raw.strip()
        if idx == 0:
            s = re.sub(r"^[扩@©®①②③④⑤●•·]+\s*", "", s)
            m = re.match(r"^([A-Z0-9]{1,2})\s+([a-z]{2,}.*)$", s)
            if m:
                s = m.group(2)
            m2 = re.match(r"^[a-z]\s+([a-z]{3,}.*)$", s)
            if m2 and m2.group(1).split()[0].lower() in known:
                s = m2.group(1)
        cleaned.append(s)

    entries: list[str] = []
    for s in cleaned:
        s_norm = s.replace("／", "/")
        if re.match(r"^[A-Za-z][A-Za-z\-\/()]{1,}\s*(?:\/|[a-z]+\.)", s_norm) and (
            "/" in s_norm or re.search(r"\b(n|v|vt|vi|adj|adv|prep|conj|pron|num|pl)\.", s_norm)
        ):
            entries.append(s_norm)
        elif entries:
            prev = entries[-1]
            if prev.endswith("-"):
                entries[-1] = prev[:-1] + s_norm
            elif has_cjk(prev[-1:]) and has_cjk(s_norm[:1]):
                entries[-1] = prev + s_norm
            else:
                entries[-1] = prev + " " + s_norm
        else:
            entries.append(s_norm)

    out = []
    for ent in entries:
        m = re.match(r"^([A-Za-z][A-Za-z\-\/()]*)\s*(?:\/([^\/]+)\/)?\s*(.*)$", ent)
        if not m:
            continue
        raw_w, raw_ipa, rest = m.group(1), m.group(2) or "", m.group(3).strip()
        w = repair_english_word(raw_w, known, rest)
        ipa = lookup_or_clean_ipa(w, raw_ipa, ipa_map)
        pos_m = re.match(r"^((?:n|v|vt|vi|adj|adv|prep|conj|pron|num|pl|art)\.(?:\s*&\s*(?:n|v|vt|vi|adj|adv|prep|conj)\.)?)\s*(.*)$", rest)
        pos = pos_m.group(1) if pos_m else ""
        out.append({"word": w, "phonetic": ipa, "pos": pos, "meaning": rest})
    return out


def clean_meaning_lines(lines: list[str]) -> tuple[str, str]:
    joined = ""
    for raw in lines:
        s = raw.strip().replace("／", "/")
        if not s:
            continue
        if not joined:
            joined = s
        elif has_cjk(joined[-1:]) and has_cjk(s[:1]):
            joined += s
        else:
            joined += " " + s
    joined = re.sub(r"\s+", " ", joined).strip()
    pos_m = re.match(r"^((?:n|v|vt|vi|adj|adv|prep|conj|pron|num|pl|art|aux\.v|modal\.v|det|exclam)\.(?:\s*&\s*(?:n|v|adj|adv)\.)?)", joined)
    pos = pos_m.group(1) if pos_m else ""
    return pos, joined


def parse_header_text(text: str) -> tuple[str, str, str]:
    s = text.strip().replace("／", "/").replace("（", "(").replace("）", ")")
    num = ""
    m_num = re.match(r"^[\.\s]*(\d{1,2})[\.\s]+([A-Za-z].*)$", s)
    if m_num:
        num = m_num.group(1).zfill(2)
        s = m_num.group(2).strip()
    else:
        # Strip OCR garbage of red badge like "wigl bald" or ".5.0.円 bold"
        m_noise = re.match(r"^(?:[a-z]{1,4}|[.\dA-Za-z\u4e00-\u9fff]{1,6})\s+([A-Za-z][A-Za-z\-\/()'\s]*\s+\/.*)$", s)
        if m_noise and "/" in m_noise.group(1):
            s = m_noise.group(1).strip()

    m_ipa = re.search(r"^(.*?)\s*(\/[^\/]+\/(?:\s*[,;]\s*\/[^\/]+\/)?)\s*(.*)$", s)
    if m_ipa:
        return num, m_ipa.group(1).strip(), m_ipa.group(2).strip()
    m_open_ipa = re.match(r"^([A-Za-z][A-Za-z\-\/(),'\s]*?)\s+(\/[A-Za-zˈˌːəɪʊɒɔɑɜɛæʌθðʃʒŋɡɪə\s;:'\-()]+)$", s)
    if m_open_ipa:
        return num, m_open_ipa.group(1).strip(), m_open_ipa.group(2).strip() + "/"
    return num, s, ""


def extract_cluster_info(page: dict, mm: dict) -> tuple[int | None, str]:
    y0 = mm["yTop"] - 0.01
    y1 = mm["bannerY"] + 0.055
    texts = [
        l["text"].strip()
        for l in sorted(page["lines"], key=lambda x: (x["y"], x["x"]))
        if y0 <= (l["y"] + l["h"] * 0.5) <= y1
    ]
    joined = " ".join(texts)
    m = re.search(r"(?:词以群记|以群记)\s*(\d+)", joined)
    cid = int(m.group(1)) if m else None
    title = ""
    for t in texts:
        if "词以群记" in t or "以群记" in t:
            after = re.sub(r".*(?:词以群记|以群记)\s*\d*\s*", "", t).strip()
            if after:
                title = after
        elif not title and len(t) >= 2 and has_cjk(t) and "Lesson" not in t and "Unit" not in t:
            title = t
    title = title.replace("™", "”").strip()
    return cid, title


def parse_part1(pages_by_book: dict[int, dict], ipa_map: dict[str, str], known: set[str]) -> list[dict]:
    units_out = []
    global_seq = 0

    for unit_num, unit_title, lessons_spec in PART1_TOC:
        lessons_out = []
        current_cluster = {"id": None, "title": "", "mindmap": ""}

        for lesson_num, p_start, p_end in lessons_spec:
            words: list[dict] = []
            active: dict | None = None

            def flush_active():
                nonlocal active, global_seq
                if not active:
                    return
                raw_word = active["raw_word"]
                pos, meaning = clean_meaning_lines(active["meaning_lines"])
                raw_ipa = active["raw_ipa"]
                if not raw_ipa and active["meaning_lines"]:
                    m_first_ipa = re.match(r"^(\/[^\/]+\/)", active["meaning_lines"][0].strip().replace("／", "/"))
                    if m_first_ipa:
                        raw_ipa = m_first_ipa.group(1)

                word = repair_english_word(raw_word, known, meaning)
                phonetic = lookup_or_clean_ipa(word, raw_ipa, ipa_map)
                tip_type, tip = clean_tip_lines(active["tip_lines"])
                ex_en, ex_cn = clean_example_lines(active["ex_lines"])
                derivs = parse_derivations(active["ext_lines"], ipa_map, known)

                global_seq += 1
                num_str = active["num"] or str(len(words) + 1).zfill(2)
                words.append(
                    {
                        "id": f"u{unit_num}_l{lesson_num}_{len(words)+1:03d}",
                        "bookIndex": global_seq,
                        "num": num_str,
                        "word": word,
                        "phonetic": phonetic,
                        "pos": pos,
                        "meaning": meaning,
                        "freq": active["freq"],
                        "tipType": tip_type,
                        "tip": tip,
                        "exampleEn": ex_en,
                        "exampleCn": ex_cn,
                        "derivations": derivs,
                        "clusterId": active["cluster_id"],
                        "clusterTitle": active["cluster_title"],
                        "mindmap": active["mindmap"],
                        "bookPage": active["book_page"],
                    }
                )
                active = None

            for bpage in range(p_start, p_end + 1):
                page = pages_by_book.get(bpage)
                if not page:
                    continue
                gutter = page["gutterX"]
                mindmaps = sorted(page.get("mindmaps", []), key=lambda m: m["yTop"])

                bands: list[tuple[float, float, dict | None]] = []
                cur_y = 0.04
                for mm in mindmaps:
                    if mm["yTop"] - cur_y > 0.03:
                        bands.append((cur_y, mm["yTop"], None))
                    bands.append((mm["yTop"], mm["yBottom"], mm))
                    cur_y = mm["yBottom"]
                if 0.955 - cur_y > 0.02:
                    bands.append((cur_y, 0.955, None))

                for band_top, band_bot, mm in bands:
                    if mm is not None:
                        cid, ctitle = extract_cluster_info(page, mm)
                        current_cluster = {
                            "id": cid,
                            "title": ctitle,
                            "mindmap": f"/assets/mindmaps/{mm['image']}",
                        }
                        continue

                    for col in (0, 1):
                        # Filter icons strictly to left edge of each column!
                        def valid_icon_x(ic_x: float) -> bool:
                            if col == 0:
                                return 0.04 <= ic_x <= 0.175
                            return (gutter - 0.005) <= ic_x <= (gutter + 0.085)

                        col_badges = [
                            b
                            for b in page.get("badges", [])
                            if b["col"] == col and band_top - 0.006 <= b["y"] <= band_bot + 0.006
                        ]
                        col_ex = [
                            ic
                            for ic in page.get("exIcons", [])
                            if valid_icon_x(ic["x"]) and band_top - 0.008 <= ic["y"] <= band_bot + 0.008
                        ]
                        col_ext = [
                            ic
                            for ic in page.get("extIcons", [])
                            if valid_icon_x(ic["x"]) and band_top - 0.008 <= ic["y"] <= band_bot + 0.008
                        ]

                        # Filter out corrupted tipBoxes that span across a badge, exIcon, or extIcon
                        raw_tips = [
                            tb
                            for tb in page.get("tipBoxes", [])
                            if tb["col"] == col and tb["yBottom"] >= band_top and tb["yTop"] <= band_bot
                        ]
                        col_tips = []
                        for tb in raw_tips:
                            yt, yb = tb["yTop"] + 0.006, tb["yBottom"] - 0.006
                            if any(yt <= b["y"] <= yb for b in col_badges):
                                continue
                            if any(yt <= ic["y"] <= yb for ic in col_ex):
                                continue
                            if any(yt <= ic["y"] <= yb for ic in col_ext):
                                continue
                            col_tips.append(tb)

                        col_lines = [
                            l
                            for l in page["lines"]
                            if not is_banner_noise(l)
                            and band_top <= (l["y"] + l["h"] * 0.5) <= band_bot
                            and ((l["x"] + l["w"] * 0.5) < gutter if col == 0 else (l["x"] + l["w"] * 0.5) >= gutter)
                        ]
                        col_lines.sort(key=lambda l: (l["y"], l["x"]))

                        # Estimate column left edge for detecting missed faded badges & flame noise
                        col_x_samples = (
                            [b["x"] for b in col_badges]
                            + [ic["x"] for ic in col_ex]
                            + [ic["x"] for ic in col_ext]
                        )
                        if col_x_samples:
                            col_x0 = sorted(col_x_samples)[len(col_x_samples) // 2]
                        else:
                            col_x0 = 0.10 if col == 0 else (gutter + 0.025)

                        # Filter out right-edge flame OCR noise (like "化ん", "4んん", "ル＆ん")
                        flame_min_x = col_x0 + 0.25
                        col_lines = [
                            l
                            for l in col_lines
                            if not (l["x"] >= flame_min_x and l["w"] < 0.08 and not re.search(r"[A-Za-z]{2,}", l["text"]))
                        ]

                        # Map badges to header lines
                        badge_to_lines: dict[int, list[int]] = {bi: [] for bi in range(len(col_badges))}
                        line_to_badge: dict[int, int] = {}
                        for bi, b in enumerate(col_badges):
                            b_cy = b["y"] + b["h"] * 0.5
                            for li, ln in enumerate(col_lines):
                                if li in line_to_badge:
                                    continue
                                l_cy = ln["y"] + ln["h"] * 0.5
                                if abs(l_cy - b_cy) <= 0.013 and ln["x"] >= b["x"] + b["w"] * 0.35 and ln["x"] <= b["x"] + b["w"] + 0.12:
                                    badge_to_lines[bi].append(li)
                                    line_to_badge[li] = bi

                        consumed_indices: set[int] = set()
                        for li, ln in enumerate(col_lines):
                            if li in consumed_indices:
                                continue
                            l_cy = ln["y"] + ln["h"] * 0.5
                            txt = ln["text"].strip()

                            in_tip = any(tb["yTop"] - 0.008 <= l_cy <= tb["yBottom"] + 0.008 for tb in col_tips)
                            near_ex = any(abs(ic["y"] - ln["y"]) <= 0.013 for ic in col_ex)
                            near_ext = any(abs(ic["y"] - ln["y"]) <= 0.013 for ic in col_ext)

                            # Detect missed faded badge by x-indentation, badge-number prefix, or headword /ipa/ pattern without Chinese
                            is_synthetic_header = False
                            if (
                                li not in line_to_badge
                                and not in_tip
                                and not near_ex
                                and not near_ext
                                and not has_cjk(txt)
                            ):
                                txt_slash = txt.replace("／", "/").replace("（", "(").replace("）", ")")
                                indented_header = (col_x0 + 0.025) <= ln["x"] <= (col_x0 + 0.105)
                                has_badge_prefix = bool(re.match(r"^(?:\d{1,2}|[a-z]{2,5})\s+[A-Za-z][A-Za-z\-']+\s+\/", txt_slash))
                                if (indented_header or has_badge_prefix) and active is not None and active["section"] in ("example", "derivations", "tip"):
                                    if re.match(r"^(?:\d{1,2}\s+|[a-z]{2,5}\s+)?[A-Za-z][A-Za-z\-\/(),'\s]{1,34}\s+\/[^\/]+", txt_slash):
                                        is_synthetic_header = True
                                elif indented_header and re.match(r"^[A-Za-z][A-Za-z\-']{2,24}$", txt_slash) and li + 1 < len(col_lines):
                                    nxt = col_lines[li + 1]["text"].strip().replace("／", "/")
                                    if nxt.startswith("/") and active is not None and active["section"] != "meaning":
                                        is_synthetic_header = True

                            if li in line_to_badge or is_synthetic_header:
                                if li in line_to_badge:
                                    bi = line_to_badge[li]
                                    badge = col_badges[bi]
                                    sibling_idxs = sorted(badge_to_lines[bi])
                                    combined = " ".join(col_lines[si]["text"].strip() for si in sibling_idxs)
                                    for si in sibling_idxs:
                                        consumed_indices.add(si)
                                    freq = badge["freq"]
                                else:
                                    combined = txt
                                    consumed_indices.add(li)
                                    freq = 1

                                flush_active()
                                num_str, raw_w, raw_ipa = parse_header_text(combined)
                                active = {
                                    "num": num_str,
                                    "raw_word": raw_w,
                                    "raw_ipa": raw_ipa,
                                    "freq": freq,
                                    "cluster_id": current_cluster["id"],
                                    "cluster_title": current_cluster["title"],
                                    "mindmap": current_cluster["mindmap"],
                                    "book_page": bpage,
                                    "meaning_lines": [],
                                    "tip_lines": [],
                                    "ex_lines": [],
                                    "ext_lines": [],
                                    "section": "meaning",
                                }
                                continue

                            if active is None:
                                continue

                            if in_tip:
                                active["section"] = "tip"
                            elif near_ext:
                                active["section"] = "derivations"
                            elif near_ex:
                                active["section"] = "example"
                            else:
                                # Detect start of 记 box even when border lines were not detected
                                is_pos_cont = bool(re.match(r"^(?:n|v|vt|vi|adj|adv|prep|conj|pron|num|pl|art|aux|modal|det)\.", txt))
                                is_tip_text = bool(
                                    re.search(r"(?:谐音|构词|联想|对照|对用|遺音|遗音|发音类似|单词发音|→)", txt)
                                    or (
                                        active["section"] == "meaning"
                                        and not is_pos_cont
                                        and ln["x"] >= col_x0 + 0.068
                                        and not txt.startswith("/")
                                        and len(active["meaning_lines"]) >= 1
                                    )
                                )
                                if active["section"] == "meaning" and is_tip_text:
                                    active["section"] = "tip"
                                elif active["section"] in ("meaning", "tip") and re.match(
                                    r"^(?:[\u4e00-\u9fff]{1,2}[）)\s]*|[例@©®①●•·♥♦♣♠]\s*)?(?:[A-Z][a-z]+|[A-Z]\s+[A-Z])[A-Za-z\s,'\";:\-]{8,}", txt
                                ) and not has_cjk(txt[2:18]):
                                    active["section"] = "example"
                                elif active["section"] == "example" and re.match(
                                    r"^(?:[扩G0]\s+)?[a-z][a-z\-\/]+\s+\/[^\/]+\/", txt.replace("／", "/")
                                ):
                                    active["section"] = "derivations"

                            sec = active["section"]
                            if sec == "meaning":
                                active["meaning_lines"].append(txt)
                            elif sec == "tip":
                                active["tip_lines"].append(txt)
                            elif sec == "example":
                                active["ex_lines"].append(txt)
                            else:
                                active["ext_lines"].append(txt)

            flush_active()
            lessons_out.append(
                {
                    "lesson": lesson_num,
                    "title": f"Lesson {lesson_num}",
                    "pageRange": [p_start, p_end],
                    "words": words,
                }
            )

        units_out.append(
            {
                "unit": unit_num,
                "part": 1,
                "title": unit_title,
                "lessons": lessons_out,
            }
        )

    return units_out


def parse_part2(pages_by_book: dict[int, dict], ipa_map: dict[str, str], known: set[str]) -> list[dict]:
    units_out = []
    global_seq = 0

    for unit_num, unit_title, lessons_spec in PART2_TOC:
        lessons_out = []
        for lesson_num, p_start, p_end in lessons_spec:
            words: list[dict] = []
            active: dict | None = None

            def flush_p2():
                nonlocal active, global_seq
                if not active:
                    return
                raw = active["text"].strip().replace("／", "/").replace("（", "(").replace("）", ")")
                raw = re.sub(r"^(?:[口□D○●•·\[\]]\s*)+", "", raw).strip()
                # Also strip stray single leading digit '0' misread from checkbox (e.g. "0a/an")
                raw = re.sub(r"^0(?=[A-Za-z])", "", raw)

                # Match whitespace before /ipa/ first so slash-words like "a/an /ə;ən/" don't split early
                m = re.match(r"^([A-Za-z0-9\-\/()'\.\s]{1,38}?)\s+(\/[^\/]+\/)\s*(.*)$", raw)
                if not m:
                    m = re.match(r"^([A-Za-z0-9\-()'\.\s]{1,38}?)\s*(\/[^\/]+\/)\s*(.*)$", raw)
                if m:
                    raw_w, raw_ipa, meaning = m.group(1).strip(), m.group(2).strip(), m.group(3).strip()
                else:
                    m2 = re.match(
                        r"^([A-Za-z0-9\-\/()'\.\s]{1,38}?)\s+((?:n|v|vt|vi|adj|adv|prep|conj|pron|num|pl|art|det|aux|modal|exclam)\..*)$",
                        raw,
                    )
                    if m2:
                        raw_w, raw_ipa, meaning = m2.group(1).strip(), "", m2.group(2).strip()
                    else:
                        parts = raw.split(None, 1)
                        raw_w = parts[0] if parts else raw
                        raw_ipa = ""
                        meaning = parts[1] if len(parts) > 1 else ""

                word = repair_english_word(raw_w, known, meaning)
                phonetic = lookup_or_clean_ipa(word, raw_ipa, ipa_map)
                global_seq += 1
                words.append(
                    {
                        "id": f"u{unit_num}_l{lesson_num}_{len(words)+1:03d}",
                        "bookIndex": global_seq,
                        "num": str(len(words) + 1).zfill(3),
                        "word": word,
                        "phonetic": phonetic,
                        "pos": "",
                        "meaning": re.sub(r"\s+", " ", meaning).strip(),
                        "freq": 1,
                        "tipType": "",
                        "tip": "",
                        "exampleEn": "",
                        "exampleCn": "",
                        "derivations": [],
                        "clusterId": None,
                        "clusterTitle": "",
                        "mindmap": "",
                        "bookPage": active["book_page"],
                    }
                )
                active = None

            for bpage in range(p_start, p_end + 1):
                page = pages_by_book.get(bpage)
                if not page:
                    continue
                gutter = page["gutterX"]
                for col in (0, 1):
                    col_lines = [
                        l
                        for l in page["lines"]
                        if not is_banner_noise(l)
                        and ((l["x"] + l["w"] * 0.5) < gutter if col == 0 else (l["x"] + l["w"] * 0.5) >= gutter)
                    ]
                    col_lines.sort(key=lambda l: (l["y"], l["x"]))
                    merged_rows: list[tuple[float, float, str]] = []
                    for ln in col_lines:
                        txt = ln["text"].strip().replace("／", "/").replace("（", "(").replace("）", ")")
                        if not txt:
                            continue
                        # Do NOT merge if the new line clearly starts with a checkbox!
                        is_new_box = bool(re.match(r"^[口□D○●•·\[\]]\s*[A-Za-z0-9\(]", txt))
                        if merged_rows and not is_new_box and abs(ln["y"] - merged_rows[-1][0]) < 0.0065:
                            py, px, ptxt = merged_rows[-1]
                            merged_rows[-1] = (py, px, f"{ptxt} {txt}")
                        else:
                            merged_rows.append((ln["y"], ln["x"], txt))

                    col_min_x = min((r[1] for r in merged_rows), default=0.1)
                    for _, rx, txt in merged_rows:
                        starts_with_box = bool(re.match(r"^[口□D○●•·\[\]]\s*[A-Za-z0-9\(]", txt))
                        starts_0_word = bool(re.match(r"^0[A-Za-z]", txt)) and "/" in txt
                        starts_word_at_margin = (
                            abs(rx - col_min_x) < 0.018
                            and bool(re.match(r"^[A-Za-z\(][A-Za-z\-\/()'\s]{0,30}\s*\/", txt))
                        )
                        if starts_with_box or starts_0_word or starts_word_at_margin:
                            flush_p2()
                            active = {"text": txt, "book_page": bpage}
                        elif active is not None:
                            if has_cjk(active["text"][-1:]) and has_cjk(txt[:1]):
                                active["text"] += txt
                            else:
                                active["text"] += " " + txt

            flush_p2()
            lessons_out.append(
                {
                    "lesson": lesson_num,
                    "title": f"Lesson {lesson_num}",
                    "pageRange": [p_start, p_end],
                    "words": words,
                }
            )

        units_out.append(
            {
                "unit": unit_num,
                "part": 2,
                "title": unit_title,
                "lessons": lessons_out,
            }
        )

    return units_out


def main() -> None:
    if not OCR_JSONL.exists():
        raise FileNotFoundError(f"Missing {OCR_JSONL}")
    ipa_map, known = load_reference_dicts()
    print(f"Loaded reference IPA entries: {len(ipa_map)}, known English words: {len(known)}")

    pages_by_book: dict[int, dict] = {}
    with OCR_JSONL.open("r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            d = json.loads(line)
            pages_by_book[d["bookPage"]] = d
    print(f"Loaded OCR pages: {len(pages_by_book)}")

    part1_units = parse_part1(pages_by_book, ipa_map, known)
    part2_units = parse_part2(pages_by_book, ipa_map, known)
    all_units = part1_units + part2_units

    p1_count = sum(len(l["words"]) for u in part1_units for l in u["lessons"])
    p2_count = sum(len(l["words"]) for u in part2_units for l in u["lessons"])

    payload = {
        "meta": {
            "title": "英语六级你还在背单词吗",
            "part1Words": p1_count,
            "part2Words": p2_count,
            "totalWords": p1_count + p2_count,
        },
        "units": all_units,
    }
    OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    OUT_JSON.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Wrote {OUT_JSON}: Part1={p1_count}, Part2={p2_count}, Total={p1_count + p2_count}")


if __name__ == "__main__":
    main()
