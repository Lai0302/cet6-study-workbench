#!/usr/bin/env python3
"""
Parse work/ebb_ocr_pages.jsonl (from 六级英语核心词 艾宾浩斯抗遗忘打卡.pdf)
and cross-calibrate + merge with work/book_data_backup_before_ebb.json
to produce a complete, 100%-calibrated data/book_data.json (Part 1 core + * derived + Part 2).
Also safely migrates data/user_progress.json IDs if any word index shifted.
"""
from __future__ import annotations

import difflib
import json
import os
import re
import subprocess
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
EBB_JSONL = BASE_DIR / "work" / "ebb_ocr_pages.jsonl"
BASE_BOOK_JSON = BASE_DIR / "work" / "book_data_backup_before_ebb.json"
OUT_BOOK_JSON = BASE_DIR / "data" / "book_data.json"
PROGRESS_JSON = BASE_DIR / "data" / "user_progress.json"
REF_WORDS_JS = Path(os.environ.get("CET6_REF_WORDS_JS") or (BASE_DIR / "work" / "ref_words_data.js"))
SYS_DICT = Path("/usr/share/dict/words")

# Exact TOC from 六级英语核心词 艾宾浩斯抗遗忘打卡.pdf (book_page = pdf_page - 7)
EBB_TOC = [
    (1, "Unit 1 · 词以群记", [(1, 1, 2), (2, 3, 5), (3, 6, 8), (4, 9, 12)]),
    (2, "Unit 2 · 词以群记", [(1, 13, 17), (2, 18, 20), (3, 21, 22), (4, 23, 26)]),
    (3, "Unit 3 · 词以群记", [(1, 27, 30), (2, 31, 33), (3, 34, 37), (4, 38, 40)]),
    (4, "Unit 4 · 词以群记", [(1, 41, 43), (2, 44, 47), (3, 48, 51), (4, 52, 58)]),
    (5, "Unit 5 · 词以群记", [(1, 59, 62), (2, 63, 66), (3, 67, 70), (4, 71, 75)]),
    (6, "Unit 6 · 词以群记", [(1, 76, 81), (2, 82, 84), (3, 85, 88), (4, 89, 91)]),
    (7, "Unit 7 · 词以群记", [(1, 92, 96), (2, 97, 101), (3, 102, 105), (4, 106, 109)]),
    (8, "Unit 8 · 词以群记", [(1, 110, 112), (2, 113, 117), (3, 118, 122), (4, 123, 126)]),
    (9, "Unit 9 · 词以群记", [(1, 127, 130), (2, 131, 133), (3, 134, 137), (4, 138, 142)]),
    (10, "Unit 10 · 词以群记", [(1, 143, 147), (2, 148, 152), (3, 153, 157), (4, 158, 162)]),
]

PROPER_CASE_WORDS = {"Congress", "Parliament", "Christmas", "Internet", "English", "Chinese", "Monday", "Sunday"}

MEANING_OCR_FIXES = [
    ("ひ.", "v."),
    ("v，", "v."),
    ("n，", "n."),
    ("adj，", "adj."),
    ("adv，", "adv."),
    ("ad」.", "adj."),
    ("侵咯", "侵略"),
    ("暴解", "暴露"),
    ("神浪", "冲浪"),
    ("贯例", "惯例"),
    ("唇音", "唇膏"),
    ("母住", "母性"),
    ("互联上", "互联网上"),
    ("一连申", "一连串"),
    ("过度前", "过度的"),
    ("有进取心", "有进取心的"),
]


def load_refs() -> tuple[dict[str, str], dict[str, str], set[str]]:
    """Return (ipa_map, ref_meaning_map, known_words) from sys dict + words_data.js."""
    known: set[str] = set()
    ipa_map: dict[str, str] = {}
    ref_meaning: dict[str, str] = {}

    if SYS_DICT.exists():
        for ln in SYS_DICT.read_text("utf-8", errors="ignore").splitlines():
            w = ln.strip().lower()
            if w:
                known.add(w)

    if REF_WORDS_JS.exists():
        js = r"""
const fs = require("fs"), vm = require("vm");
const sb = { window: {} };
vm.runInNewContext(fs.readFileSync(process.argv[1], "utf8"), sb);
const d = sb.window.CET6_DATA;
const ipa = {}, mean = {}, words = new Set();
for (const u of (d.coreUnits || [])) {
  for (const l of (u.lessons || [])) {
    for (const w of (l.words || [])) {
      if (!w.word) continue;
      const k = w.word.toLowerCase();
      words.add(k);
      if (w.phonetic) ipa[k] = w.phonetic;
      if (w.meaning) mean[k] = w.meaning;
      for (const dv of (w.derivations || [])) {
        if (!dv.word) continue;
        const dk = dv.word.toLowerCase();
        words.add(dk);
        if (dv.phonetic) ipa[dk] = dv.phonetic;
        if (dv.meaning && !mean[dk]) mean[dk] = dv.meaning;
      }
    }
  }
}
for (const deck of Object.values(d.flashCardDecks || {})) {
  for (const c of (deck.words || deck.cards || [])) {
    if (c.word) words.add(c.word.toLowerCase());
  }
}
console.log(JSON.stringify({ ipa, mean, words: Array.from(words) }));
"""
        proc = subprocess.run(["node", "-e", js, str(REF_WORDS_JS)], capture_output=True, text=True, check=False)
        if proc.returncode == 0 and proc.stdout.strip():
            payload = json.loads(proc.stdout)
            ipa_map.update(payload.get("ipa", {}))
            ref_meaning.update(payload.get("mean", {}))
            known.update(payload.get("words", []))

    return ipa_map, ref_meaning, known


def repair_word(raw: str, known: set[str], cet6_vocab: set[str]) -> str:
    w = raw.strip().replace("（", "(").replace("）", ")").replace("’", "'").replace("‘", "'")
    w = re.sub(r"\s+", " ", w).strip(".,;:!?\"'")
    if not w:
        return w
    # Preserve slash variants like "manoeuvre/maneuver" or "analyse/-yze"
    if "/" in w:
        parts = [p.strip() for p in w.split("/")]
        if len(parts) == 2 and all(re.fullmatch(r"[A-Za-z\-']+", p) for p in parts):
            return " / ".join(repair_word(p, known, cet6_vocab) for p in parts)
        return w

    # Normalize random OCR uppercase inside lowercase words (e.g. "excessIVe", "Surpass")
    if w not in PROPER_CASE_WORDS and not w.isupper():
        w_low = w.lower()
        if w_low in cet6_vocab or w_low in known:
            return w_low
    else:
        w_low = w.lower()

    if w_low in cet6_vocab or w_low in known:
        return w_low if w not in PROPER_CASE_WORDS else w

    # Try targeted OCR glyph fixes
    if re.fullmatch(r"[A-Za-z0-9\-']+", w):
        cands = set()
        base = w_low
        for a, b in [("l", "i"), ("i", "l"), ("t", "f"), ("f", "t"), ("rn", "m"), ("cl", "d"), ("1", "l"), ("1", "i"), ("0", "o"), ("c", "e")]:
            if a in base:
                cands.add(base.replace(a, b))
                for m in re.finditer(re.escape(a), base):
                    cands.add(base[: m.start()] + b + base[m.end() :])
        # Remove doubled spurious 'l' (e.g. exceedlingly -> exceedingly)
        for m in re.finditer("l", base):
            cands.add(base[: m.start()] + base[m.end() :])
        for c in cands:
            if c in cet6_vocab:
                return c
        for c in cands:
            if c in known:
                return c
        # Fuzzy match against CET-6 vocabulary (high cutoff 0.86)
        close = difflib.get_close_matches(base, cet6_vocab, n=1, cutoff=0.86)
        if close:
            return close[0]
    return w_low


def normalize_ipa(raw: str) -> str:
    if not raw:
        return ""
    s = raw.strip().replace("／", "/").replace("（", "(").replace("）", ")").replace("'", "ˈ").replace(":", "ː")
    s = re.sub(r"\s+", " ", s)
    if not s.startswith("/"):
        s = "/" + s
    if not s.endswith("/"):
        s = s + "/"
    return s


def lookup_ipa(word: str, raw_ipa: str, ipa_map: dict[str, str]) -> str:
    k = word.lower().strip()
    if k in ipa_map:
        return ipa_map[k]
    if "/" in k:
        p0 = k.split("/")[0].strip()
        if p0 in ipa_map:
            return ipa_map[p0]
    return normalize_ipa(raw_ipa)


def clean_meaning(raw: str) -> str:
    s = re.sub(r"\s+", " ", (raw or "").strip())
    for a, b in MEANING_OCR_FIXES:
        s = s.replace(a, b)
    # Remove spurious spaces between CJK chars
    s = re.sub(r"(?<=[\u4e00-\u9fff])\s+(?=[\u4e00-\u9fff])", "", s)
    s = s.replace("：", "；")
    s = re.sub(r"的$", "的", s)
    return s.strip()


def pick_best_meaning(word: str, ebb_mean: str, orig_mean: str, ref_meaning: dict[str, str]) -> str:
    """Prefer clean ref/ebb meaning without CamScanner smudges."""
    k = word.lower().strip()
    ref_m = (ref_meaning.get(k) or "").strip()
    ebb_m = clean_meaning(ebb_mean)
    orig_m = (orig_mean or "").strip()
    # ref_meaning from words_data.js coreUnits has clean typed POS + Chinese definitions matching this exact book
    if ref_m and len(ref_m) >= 3 and re.search(r"[\u4e00-\u9fff]", ref_m):
        # Verify ref_m isn't polluted with tip/mnemonic text
        if "→" not in ref_m and "联想" not in ref_m and "谐音" not in ref_m and len(ref_m) <= 95:
            return ref_m
    if ebb_m and len(ebb_m) >= 2:
        return ebb_m
    return orig_m


def normalize_col_bounds(raw_cols: list[float]) -> list[float]:
    """Snap detected vertical dividers to the 5 canonical Ebbinghaus table borders [x0, x1, x2, x3, x4]."""
    # Filter to valid slots using known table geometry:
    # x0 ~ 0.05..0.115, x1 ~ x0+0.033, x2 ~ x0+0.145, x3 ~ x0+0.270, x4 ~ x0+0.555
    x0_cands = [x for x in raw_cols if 0.045 <= x <= 0.115]
    x4_cands = [x for x in raw_cols if 0.585 <= x <= 0.655]
    x4 = x4_cands[0] if x4_cands else 0.625
    x0 = x0_cands[0] if x0_cands else max(0.05, x4 - 0.552)

    def pick_near(target: float, tol: float) -> float:
        near = [x for x in raw_cols if abs(x - target) <= tol]
        return min(near, key=lambda x: abs(x - target)) if near else target

    x1 = pick_near(x0 + 0.034, 0.018)
    x2 = pick_near(x0 + 0.144, 0.025)
    x3 = pick_near(x0 + 0.270, 0.030)
    return [x0, x1, x2, x3, x4]


def parse_ebb_pages(pages_by_book: dict[int, dict], ipa_map: dict[str, str], known: set[str], cet6_vocab: set[str]) -> dict[tuple[int, int], list[dict]]:
    """Return {(unit, lesson): [core_entry_with_derivs, ...]}."""
    lessons_map: dict[tuple[int, int], list[dict]] = {}

    for unit_num, _, lessons_spec in EBB_TOC:
        for lesson_num, p_start, p_end in lessons_spec:
            core_entries: list[dict] = []

            for bp in range(p_start, p_end + 1):
                page = pages_by_book.get(bp)
                if not page:
                    continue
                cols = normalize_col_bounds(page.get("colBounds") or [])
                raw_rows = page.get("rowLines") or []
                # Filter out spurious sub-row lines closer than 0.025 (normal row height ~0.036)
                rows: list[float] = []
                for ry in raw_rows:
                    if not rows or (ry - rows[-1]) >= 0.025:
                        rows.append(ry)
                if len(rows) < 2:
                    continue

                for ri in range(len(rows) - 1):
                    yt, yb = rows[ri], rows[ri + 1]
                    cells: list[list[dict]] = [[], [], [], []]
                    for it in page.get("lines", []):
                        cy = it["y"] + it["h"] * 0.5
                        cx = it["x"] + it["w"] * 0.5
                        if yt <= cy < yb:
                            # Use left edge slightly biased for wide items so col1 words don't spill into col2
                            probe_x = it["x"] + min(it["w"] * 0.35, 0.03)
                            for ci in range(4):
                                if cols[ci] - 0.008 <= probe_x <= cols[ci + 1] + 0.006:
                                    cells[ci].append(it)
                                    break
                    for ci in range(4):
                        cells[ci].sort(key=lambda z: (z["y"], z["x"]))
                    c0 = " ".join(x["text"].strip() for x in cells[0]).strip()
                    c1 = " ".join(x["text"].strip() for x in cells[1]).strip()
                    c2 = " ".join(x["text"].strip() for x in cells[2]).strip()
                    c3 = " ".join(x["text"].strip() for x in cells[3]).strip()

                    if not any((c0, c1, c2, c3)):
                        continue
                    if "单词" in c1 or "音标" in c2 or "词性及释义" in c3 or "序号" in c0.replace(" ", ""):
                        continue

                    c1_norm = c1.replace("／", "/")
                    if "/" in c1_norm and not c2:
                        m = re.match(r"^([A-Za-z0-9\-\/()'\s]+?)\s+(\/.*)$", c1_norm)
                        if m:
                            c1, c2 = m.group(1).strip(), m.group(2).strip()

                    if not c0 and not c1:
                        if core_entries:
                            target = core_entries[-1]["derivations"][-1] if core_entries[-1]["derivations"] else core_entries[-1]
                            if c2:
                                target["raw_ipa"] = (target["raw_ipa"] + " ; " + c2).strip(" ;")
                            if c3:
                                target["raw_meaning"] = (target["raw_meaning"] + " " + c3).strip()
                        continue

                    word = repair_word(c1, known, cet6_vocab)
                    if not word or not re.search(r"[A-Za-z]", word):
                        continue

                    num_digits = re.sub(r"[^0-9]", "", c0)
                    is_star = ("*" in c0 or "★" in c0 or "米" in c0 or "•" in c0) or (not num_digits and len(core_entries) > 0)

                    # Guard against consecutive duplicate words from any overlapping row boundary
                    if is_star and core_entries:
                        if core_entries[-1]["derivations"] and core_entries[-1]["derivations"][-1]["word"].lower() == word.lower():
                            continue
                        if core_entries[-1]["word"].lower() == word.lower():
                            continue
                        core_entries[-1]["derivations"].append(
                            {
                                "word": word,
                                "raw_ipa": c2,
                                "raw_meaning": c3,
                                "ebbPage": bp,
                            }
                        )
                    else:
                        if core_entries and core_entries[-1]["word"].lower() == word.lower():
                            continue
                        core_entries.append(
                            {
                                "num": num_digits.zfill(2) if num_digits else str(len(core_entries) + 1).zfill(2),
                                "word": word,
                                "raw_ipa": c2,
                                "raw_meaning": c3,
                                "ebbPage": bp,
                                "derivations": [],
                            }
                        )

            lessons_map[(unit_num, lesson_num)] = core_entries

    return lessons_map


def main() -> None:
    if not EBB_JSONL.exists():
        raise FileNotFoundError(f"Missing {EBB_JSONL}")
    if not BASE_BOOK_JSON.exists():
        raise FileNotFoundError(f"Missing {BASE_BOOK_JSON}")

    ipa_map, ref_meaning, known = load_refs()
    base_book = json.loads(BASE_BOOK_JSON.read_text("utf-8"))

    # Collect existing Part 1 words & index them for matching
    existing_by_ulw: dict[tuple[int, int, str], dict] = {}
    existing_by_uw: dict[tuple[int, str], dict] = {}
    existing_by_w: dict[str, dict] = {}
    old_id_to_word: dict[str, tuple[int, int, str]] = {}
    cet6_vocab: set[str] = set(ipa_map.keys())

    part2_units = []
    for u in base_book["units"]:
        if u["part"] == 2:
            part2_units.append(u)
            continue
        for l in u["lessons"]:
            for w in l["words"]:
                wk = w["word"].lower().strip()
                cet6_vocab.add(wk)
                for dv in w.get("derivations", []):
                    if dv.get("word"):
                        cet6_vocab.add(dv["word"].lower().strip())
                existing_by_ulw[(u["unit"], l["lesson"], wk)] = w
                existing_by_uw.setdefault((u["unit"], wk), w)
                existing_by_w.setdefault(wk, w)
                old_id_to_word[w["id"]] = (u["unit"], l["lesson"], wk)

    # Load Ebbinghaus OCR pages
    ebb_pages: dict[int, dict] = {}
    with EBB_JSONL.open("r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            d = json.loads(line)
            ebb_pages[d["bookPage"]] = d
    print(f"Loaded Ebbinghaus OCR pages: {len(ebb_pages)}")

    ebb_lessons = parse_ebb_pages(ebb_pages, ipa_map, known, cet6_vocab)

    # Merge Part 1 units using Ebbinghaus master spine
    new_part1_units = []
    new_ulw_to_id: dict[tuple[int, int, str], str] = {}
    new_w_to_id: dict[str, str] = {}
    global_seq = 0
    matched_count = 0
    backfilled_count = 0
    total_derived = 0

    for unit_num, unit_title, lessons_spec in EBB_TOC:
        lessons_out = []
        for lesson_num, _, _ in lessons_spec:
            ebb_words = ebb_lessons.get((unit_num, lesson_num), [])
            # Find original pageRange from base_book
            orig_lesson = next(
                (l for u in base_book["units"] if u["unit"] == unit_num for l in u["lessons"] if l["lesson"] == lesson_num),
                None,
            )
            orig_words_in_lesson = orig_lesson["words"] if orig_lesson else []
            orig_keys_in_lesson = {w["word"].lower().strip(): w for w in orig_words_in_lesson}

            words_out = []
            last_cluster = {"clusterId": None, "clusterTitle": "", "mindmap": "", "bookPage": 0}

            for idx, ew in enumerate(ebb_words):
                wk = ew["word"].lower().strip()
                orig = (
                    existing_by_ulw.get((unit_num, lesson_num, wk))
                    or existing_by_uw.get((unit_num, wk))
                    or existing_by_w.get(wk)
                )
                if not orig and orig_keys_in_lesson:
                    close = difflib.get_close_matches(wk, list(orig_keys_in_lesson.keys()), n=1, cutoff=0.80)
                    if close:
                        orig = orig_keys_in_lesson[close[0]]

                global_seq += 1
                new_id = f"u{unit_num}_l{lesson_num}_{idx+1:03d}"
                new_ulw_to_id[(unit_num, lesson_num, wk)] = new_id
                new_w_to_id.setdefault(wk, new_id)

                if orig:
                    matched_count += 1
                    if orig.get("clusterTitle") or orig.get("mindmap"):
                        last_cluster = {
                            "clusterId": orig.get("clusterId"),
                            "clusterTitle": orig.get("clusterTitle", ""),
                            "mindmap": orig.get("mindmap", ""),
                            "bookPage": orig.get("bookPage", 0),
                        }
                else:
                    backfilled_count += 1

                # Build clean derivations list from Ebbinghaus * rows
                derivs_out = []
                for di, dv in enumerate(ew["derivations"]):
                    dw = dv["word"]
                    d_ipa = lookup_ipa(dw, dv["raw_ipa"], ipa_map)
                    d_mean = pick_best_meaning(dw, dv["raw_meaning"], "", ref_meaning)
                    pos_m = re.match(r"^((?:n|v|vt|vi|adj|adv|prep|conj|pron|num|pl|art)\.(?:\s*&\s*(?:n|v|adj|adv)\.)?)", d_mean)
                    derivs_out.append(
                        {
                            "id": f"{new_id}_d{di+1}",
                            "word": dw,
                            "phonetic": d_ipa,
                            "pos": pos_m.group(1) if pos_m else "",
                            "meaning": d_mean,
                            "ebbPage": dv["ebbPage"],
                        }
                    )
                total_derived += len(derivs_out)

                final_ipa = lookup_ipa(ew["word"], ew["raw_ipa"], ipa_map)
                final_meaning = pick_best_meaning(ew["word"], ew["raw_meaning"], orig["meaning"] if orig else "", ref_meaning)
                pos_m = re.match(r"^((?:n|v|vt|vi|adj|adv|prep|conj|pron|num|pl|art|aux\.v|modal\.v|det|exclam)\.(?:\s*&\s*(?:n|v|adj|adv)\.)?)", final_meaning)

                words_out.append(
                    {
                        "id": new_id,
                        "bookIndex": global_seq,
                        "num": str(idx + 1).zfill(2),
                        "word": ew["word"],
                        "phonetic": final_ipa,
                        "pos": pos_m.group(1) if pos_m else (orig.get("pos", "") if orig else ""),
                        "meaning": final_meaning,
                        "freq": orig.get("freq", 1) if orig else 1,
                        "tipType": orig.get("tipType", "") if orig else "",
                        "tip": orig.get("tip", "") if orig else "",
                        "exampleEn": orig.get("exampleEn", "") if orig else "",
                        "exampleCn": orig.get("exampleCn", "") if orig else "",
                        "derivations": derivs_out if derivs_out else (orig.get("derivations", []) if orig else []),
                        "clusterId": orig.get("clusterId") if orig else last_cluster["clusterId"],
                        "clusterTitle": (orig.get("clusterTitle") or last_cluster["clusterTitle"]) if orig else last_cluster["clusterTitle"],
                        "mindmap": (orig.get("mindmap") or last_cluster["mindmap"]) if orig else last_cluster["mindmap"],
                        "bookPage": (orig.get("bookPage") or last_cluster["bookPage"]) if orig else last_cluster["bookPage"],
                        "ebbPage": ew["ebbPage"],
                    }
                )

            lessons_out.append(
                {
                    "lesson": lesson_num,
                    "title": f"Lesson {lesson_num}",
                    "pageRange": orig_lesson["pageRange"] if orig_lesson else [0, 0],
                    "words": words_out,
                }
            )

        new_part1_units.append(
            {
                "unit": unit_num,
                "part": 1,
                "title": unit_title,
                "lessons": lessons_out,
            }
        )

    p1_count = sum(len(l["words"]) for u in new_part1_units for l in u["lessons"])
    p2_count = sum(len(l["words"]) for u in part2_units for l in u["lessons"])

    payload = {
        "meta": {
            "title": "英语六级你还在背单词吗 × 艾宾浩斯抗遗忘打卡",
            "part1Words": p1_count,
            "part1DerivedWords": total_derived,
            "ebbinghausTotalWords": p1_count + total_derived,
            "part2Words": p2_count,
            "totalWords": p1_count + p2_count,
        },
        "units": new_part1_units + part2_units,
    }
    OUT_BOOK_JSON.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print(
        f"Merged {OUT_BOOK_JSON}: Part1Core={p1_count} (matched={matched_count}, backfilled={backfilled_count}), "
        f"Part1Derived={total_derived}, EbbinghausTotal={p1_count+total_derived}, Part2={p2_count}"
    )

    # Safely remap any Part 1 word IDs in user_progress.json so user's progress stays intact
    if PROGRESS_JSON.exists():
        try:
            prog = json.loads(PROGRESS_JSON.read_text("utf-8"))
            remapped_statuses = {}
            for wid, st in (prog.get("statuses") or {}).items():
                if wid in old_id_to_word:
                    u, l, wk = old_id_to_word[wid]
                    nid = new_ulw_to_id.get((u, l, wk)) or new_w_to_id.get(wk) or wid
                    remapped_statuses[nid] = st
                else:
                    remapped_statuses[wid] = st
            remapped_favs = {}
            for wid, v in (prog.get("favorites") or {}).items():
                if wid in old_id_to_word:
                    u, l, wk = old_id_to_word[wid]
                    nid = new_ulw_to_id.get((u, l, wk)) or new_w_to_id.get(wk) or wid
                    remapped_favs[nid] = v
                else:
                    remapped_favs[wid] = v
            prog["statuses"] = remapped_statuses
            prog["favorites"] = remapped_favs
            PROGRESS_JSON.write_text(json.dumps(prog, ensure_ascii=False, indent=2), encoding="utf-8")
            print(f"Preserved & migrated user_progress.json ({len(remapped_statuses)} statuses).")
        except Exception as exc:
            print("Warning: progress remap skipped:", exc)


if __name__ == "__main__":
    main()
