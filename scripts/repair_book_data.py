#!/usr/bin/env python3
"""
Repair OCR errors in data/book_data.json (both Part 1 and Part 2) and merge
authored scene-based Part 1 example sentences without changing any word IDs.

Reads cleanly from work/book_data_backup_before_ocr_ex_fix.json so re-runs are
100% idempotent.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BACKUP_BOOK = ROOT / "work" / "book_data_backup_before_ocr_ex_fix.json"
OUT_BOOK = ROOT / "data" / "book_data.json"
PATCH_DIR = ROOT / "work" / "repair_batches"

PART1_CORE_FIXES = {
    "u1_l1_012": {"word": "commentator", "phonetic": "/ˈkɑːmənteɪtər/"},
    "u1_l1_014": {
        "word": "fabulous",
        "phonetic": "/ˈfæbjələs/",
        "tip": "单词发音类似“发布乐死”→那个歌手发布了反响“极好的”专辑，他极为高兴。",
    },
    "u1_l3_014": {
        "word": "arouse",
        "phonetic": "/əˈraʊz/",
        "meaning": "v.唤醒，引起，激起",
    },
    "u1_l3_027": {
        "word": "applaud",
        "phonetic": "/əˈplɔːd/",
        "meaning": "v.称赞，鼓掌，拍手喝彩",
    },
    "u1_l3_041": {
        "word": "log",
        "phonetic": "/lɒɡ/",
        "meaning": "n.原木，航海日志，日记 v.记录；航行；伐木",
    },
    "u1_l4_041": {
        "word": "foresight",
        "phonetic": "/ˈfɔːsaɪt/",
        "meaning": "n.深谋远虑，先见之明",
    },
    "u1_l4_042": {"word": "sightseeing", "phonetic": "/ˈsaɪtsiːɪŋ/"},
    "u1_l4_043": {
        "word": "oversight",
        "phonetic": "/ˈəʊvəsaɪt/",
        "meaning": "n.监管；疏忽，失察",
    },
    "u1_l4_044": {
        "word": "insight",
        "phonetic": "/ˈɪnsaɪt/",
        "meaning": "n.洞察力；领悟，了解",
    },
    "u1_l4_047": {
        "word": "scene",
        "phonetic": "/siːn/",
        "meaning": "n.风景，景色；舞台布景；情景；现场",
    },
    "u2_l1_001": {
        "word": "ecology",
        "phonetic": "/ɪˈkɒlədʒi/",
        "meaning": "n.生态，生态学",
    },
    "u2_l1_008": {"word": "breast", "phonetic": "/brest/"},
    "u2_l2_005": {"word": "carbohydrate", "phonetic": "/ˌkɑːrbəʊˈhaɪdreɪt/"},
    "u2_l2_019": {"word": "occur", "phonetic": "/əˈkɜːr/"},
    "u2_l4_040": {
        "word": "loyal",
        "phonetic": "/ˈlɔɪəl/",
        "meaning": "adj.忠诚的，忠实的",
    },
    "u3_l2_016": {
        "word": "regardless",
        "phonetic": "/rɪˈɡɑːrdləs/",
        "meaning": "adv.不顾；不管怎样",
    },
    "u3_l3_054": {"word": "lure", "phonetic": "/lʊr/"},
    "u3_l4_009": {"word": "stuff", "phonetic": "/stʌf/"},
    "u3_l4_010": {
        "word": "staff",
        "phonetic": "/stɑːf/",
        "meaning": "n.全体职员；拐杖",
    },
    "u4_l4_017": {"word": "appal(l)"},
    "u4_l4_063": {"word": "judge", "phonetic": "/dʒʌdʒ/"},
    "u5_l3_048": {
        "word": "distil(l)",
        "tip": "di（音似“弟”）+ stil(l)（仍然）→弟弟仍然在努力地“提炼”有价值的观点。",
    },
    "u5_l4_016": {
        "word": "affirm",
        "phonetic": "/əˈfɜːrm/",
        "meaning": "v.肯定属实，申明，断言",
    },
    "u6_l1_050": {"word": "loan", "phonetic": "/ləʊn/", "meaning": "n.贷款"},
    "u6_l3_051": {
        "word": "overnight",
        "meaning": "adv.在夜间；一夜之间，突然 adj.突然的，一夜之间的",
    },
    "u6_l3_053": {"word": "turnover", "phonetic": "/ˈtɜːrnəʊvər/"},
    "u6_l3_056": {"word": "lump", "phonetic": "/lʌmp/"},
    "u7_l1_031": {"word": "slum", "phonetic": "/slʌm/"},
    "u7_l1_060": {"word": "methodology", "phonetic": "/ˌmeθəˈdɑːlədʒi/"},
    "u7_l3_040": {"word": "fulfil(l)", "phonetic": "/fʊlˈfɪl/"},
    "u8_l3_030": {
        "word": "dreadful",
        "phonetic": "/ˈdredfəl/",
        "meaning": "adj.可怕的，令人畏惧的",
    },
    "u8_l3_052": {"word": "sceptical / skeptical"},
    "u8_l4_029": {
        "word": "raw",
        "phonetic": "/rɔː/",
        "meaning": "adj.生的，未烹制的；原始的，不熟练的",
    },
    "u8_l4_045": {
        "word": "liberate",
        "phonetic": "/ˈlɪbəreɪt/",
        "meaning": "v.解放，使自由，使摆脱约束（或限制）",
    },
    "u9_l3_051": {"word": "tragedy", "phonetic": "/ˈtrædʒədi/"},
    "u10_l1_038": {"word": "handy", "phonetic": "/ˈhændi/"},
    "u10_l2_056": {
        "word": "military",
        "phonetic": "/ˈmɪlɪtəri/",
        "meaning": "n.军人；军队，军方 adj.军事的；武装的",
    },
    "u10_l3_054": {"word": "instal(l)", "phonetic": "/ɪnˈstɔːl/"},
    "u10_l4_008": {"word": "centralise / -ize", "phonetic": "/ˈsentrəlaɪz/"},
    "u10_l4_055": {"word": "biography", "phonetic": "/baɪˈɑːɡrəfi/"},
}

PART1_DERIV_FIXES = {
    ("u1_l3_027", "日pplause"): {"word": "applause", "meaning": "n.掌声；喝彩"},
    ("u2_l1_001", "e0o)ogical"): {"word": "ecological", "meaning": "adj.生态的，生态学的"},
    ("u2_l1_027", "adj"): None,  # bogus OCR fragment
    ("u4_l2_015", "mooay"): {"word": "moody"},
    ("u4_l4_049", "valliaity"): {"word": "validity"},
    ("u5_l4_039", "oollaboration"): {"word": "collaboration"},
    ("u7_l1_065", "cordinlity"): {"word": "cordiality"},
    ("u7_l3_035", "petitioncr"): {"word": "petitioner"},
    ("u7_l3_040", "fulfil(i) ment"): {"word": "fulfil(l)ment"},
    ("u7_l3_049", "｜technician"): {"word": "technician"},
    ("u8_l3_051", "creaibilty"): {"word": "credibility", "meaning": "n.可信，可靠性"},
    ("u9_l1_005", "hono(u) rable"): {"word": "hono(u)rable"},
    ("u9_l1_044", "Tabrication"): {"word": "fabrication"},
    ("u10_l3_017", "tinkage"): {"word": "linkage"},
    ("u10_l3_064", "uttractive"): {"word": "attractive", "meaning": "adj.有吸引力的"},
}


def clean_meaning_pos(raw: str) -> str:
    if not raw:
        return raw
    s = raw.strip()
    s = re.sub(r"^(?:N|n|1)\.", "n.", s)
    s = re.sub(r"^(?:D|0|U|V)\.", "v.", s)
    s = re.sub(r"\bado\.", "adv.", s)
    s = re.sub(r"\badi\.", "adj.", s)
    s = re.sub(r"\bad\)\.", "adj.", s)
    s = re.sub(r"\bad[f|]\.", "adj.", s)
    return s


def rescue_leaked_tip(old_ex: str) -> str:
    """Extract only a genuine Chinese mnemonic prefix if one leaked into exampleEn."""
    if not old_ex or not re.search(r"[\u4e00-\u9fff]", old_ex):
        return ""
    # Strip trailing leaked English sentence markers like 'G ', '@ ', '例 ', 'S '
    part = re.split(r"(?:\s[GSBWC@例•]\s|\s[A-Z][a-z]+\s+[a-z]+\s+[a-z]+)", old_ex, maxsplit=1)[0]
    part = part.strip(" ：:；;，,（(）)-—→")
    if len(part) >= 4 and re.search(r"[\u4e00-\u9fff]", part):
        return part
    return ""


def main() -> None:
    if not BACKUP_BOOK.exists():
        raise FileNotFoundError(f"Missing baseline backup: {BACKUP_BOOK}")

    with BACKUP_BOOK.open("r", encoding="utf-8") as f:
        book = json.load(f)

    # Load all 3 Part 1 scene-example patches
    ex_patches: dict[str, dict] = {}
    for i in (1, 2, 3):
        p = PATCH_DIR / f"part1_examples_patch_{i}.json"
        with p.open("r", encoding="utf-8") as f:
            for item in json.load(f):
                ex_patches[item["id"]] = item

    # Load all 3 Part 2 OCR patches
    p2_patches: dict[str, dict] = {}
    for i in (1, 2, 3):
        p = PATCH_DIR / f"part2_ocr_patch_{i}.json"
        if not p.exists():
            raise FileNotFoundError(f"Missing Part 2 OCR patch: {p}")
        with p.open("r", encoding="utf-8") as f:
            for item in json.load(f):
                p2_patches[item["id"]] = item

    baseline_p1_ids: list[str] = []
    p1_ocr_count = 0
    p1_deriv_count = 0
    p1_ex_count = 0
    p1_tip_rescued = 0
    p2_ocr_count = 0
    meaning_cleaned = 0

    for u in book.get("units", []):
        part = u.get("part")
        for l in u.get("lessons", []):
            for w in l.get("words", []):
                wid = w["id"]
                if part == 1:
                    baseline_p1_ids.append(wid)
                    if wid in PART1_CORE_FIXES:
                        for k, v in PART1_CORE_FIXES[wid].items():
                            w[k] = v
                        p1_ocr_count += 1

                    # Fix derivations
                    new_derivs = []
                    for dv in w.get("derivations") or []:
                        key = (wid, dv.get("word", ""))
                        if key in PART1_DERIV_FIXES:
                            p1_deriv_count += 1
                            repl = PART1_DERIV_FIXES[key]
                            if repl is None:
                                continue
                            dv = {**dv, **repl}
                        new_derivs.append(dv)
                    w["derivations"] = new_derivs

                    # Merge authored scene example (rescuing leaked Chinese tip if useful)
                    if wid in ex_patches:
                        if not w.get("tip"):
                            rescued = rescue_leaked_tip(w.get("exampleEn", ""))
                            if rescued:
                                w["tip"] = rescued
                                p1_tip_rescued += 1
                        patch = ex_patches[wid]
                        w["exampleEn"] = patch["exampleEn"].strip()
                        w["exampleCn"] = patch["exampleCn"].strip()
                        p1_ex_count += 1
                else:
                    if wid in p2_patches:
                        patch = p2_patches[wid]
                        if patch.get("word"):
                            w["word"] = str(patch["word"]).strip()
                        if patch.get("phonetic"):
                            w["phonetic"] = str(patch["phonetic"]).strip()
                        if patch.get("meaning"):
                            w["meaning"] = str(patch["meaning"]).strip()
                        p2_ocr_count += 1

                # Clean obvious POS OCR typos in meaning
                old_m = w.get("meaning", "")
                new_m = clean_meaning_pos(old_m)
                if new_m != old_m:
                    w["meaning"] = new_m
                    meaning_cleaned += 1

    # Validation assertions
    assert len(baseline_p1_ids) == 2158, f"Expected 2158 Part 1 words, got {len(baseline_p1_ids)}"
    by_id = {
        w["id"]: w
        for u in book["units"]
        for l in u["lessons"]
        for w in l["words"]
    }
    assert by_id["u2_l1_001"]["word"] == "ecology"
    assert by_id["u6_l3_056"]["word"] == "lump"
    assert by_id["u7_l1_031"]["word"] == "slum"
    assert by_id["u8_l4_029"]["word"] == "raw"
    assert by_id["u1_l4_041"]["word"] == "foresight"
    assert by_id["u1_l1_012"]["word"] == "commentator"

    bad_p1 = []
    for wid in baseline_p1_ids:
        w = by_id[wid]
        ex_en = (w.get("exampleEn") or "").strip()
        ex_cn = (w.get("exampleCn") or "").strip()
        if not ex_en or not ex_cn or re.search(r"[\u4e00-\u9fff]", ex_en) or len(ex_en.split()) < 4:
            bad_p1.append((wid, w["word"], ex_en, ex_cn))
    assert not bad_p1, f"Part 1 example validation failed for {len(bad_p1)} items: {bad_p1[:5]}"

    with OUT_BOOK.open("w", encoding="utf-8") as f:
        json.dump(book, f, ensure_ascii=False, indent=2)

    print(
        f"REPAIR_OK | p1_words={len(baseline_p1_ids)} | p1_ocr={p1_ocr_count} | "
        f"p1_deriv={p1_deriv_count} | p1_ex={p1_ex_count} | p1_tips_rescued={p1_tip_rescued} | "
        f"p2_ocr={p2_ocr_count} | meaning_pos_cleaned={meaning_cleaned} | bad_p1=0"
    )


if __name__ == "__main__":
    main()
