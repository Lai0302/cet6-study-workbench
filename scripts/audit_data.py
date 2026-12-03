#!/usr/bin/env python3
"""Audit data/book_data.json against the book's official TOC and sample pages."""
import json
from pathlib import Path

BOOK_JSON = Path(__file__).resolve().parent.parent / "data" / "book_data.json"

TOC_EXPECTED = {
    1: 169,
    2: 194,
    3: 177,
    4: 240,
    5: 221,
    6: 222,
    7: 224,
    8: 228,
    9: 224,
    10: 282,
}

SPOT_WORDS = [
    "ambition",
    "aggressive",
    "congress",
    "parliament",
    "ambassador",
    "conquer",
    "barrier",
    "timber",
    "embarrass",
    "emancipate",
    "affection",
    "infect",
    "defect",
    "effect",
    "void",
    "dynamic",
    "energy",
    "animate",
    "activate",
    "battery",
    "abandon",
    "zoom",
]


def main() -> None:
    data = json.loads(BOOK_JSON.read_text("utf-8"))
    units = data["units"]

    print("=== UNIT WORD COUNTS ===")
    p1_total = 0
    p1_ex_en = 0
    p1_ex_cn = 0
    p1_ipa = 0
    p1_meaning = 0
    p2_total = 0
    p2_ipa = 0
    p2_meaning = 0
    word_index = {}

    for u in units:
        u_count = sum(len(l["words"]) for l in u["lessons"])
        l_summary = ", ".join(f"L{l['lesson']}:{len(l['words'])}" for l in u["lessons"])
        exp = TOC_EXPECTED.get(u["unit"])
        exp_str = f" (TOC={exp}, diff={u_count - exp:+d})" if exp else ""
        print(f"Unit {u['unit']:2d} (Part {u['part']}): {u_count:4d}{exp_str} | {l_summary}")

        for l in u["lessons"]:
            for w in l["words"]:
                word_index.setdefault(w["word"].lower(), []).append(w)
                if u["part"] == 1:
                    p1_total += 1
                    if w["exampleEn"]:
                        p1_ex_en += 1
                    if w["exampleCn"]:
                        p1_ex_cn += 1
                    if w["phonetic"]:
                        p1_ipa += 1
                    if w["meaning"]:
                        p1_meaning += 1
                else:
                    p2_total += 1
                    if w["phonetic"]:
                        p2_ipa += 1
                    if w["meaning"]:
                        p2_meaning += 1

    print("\n=== QUALITY RATES ===")
    if p1_total:
        print(
            f"Part 1 ({p1_total}): meaning={p1_meaning/p1_total:.1%}, ipa={p1_ipa/p1_total:.1%}, "
            f"exEn={p1_ex_en/p1_total:.1%}, exCn={p1_ex_cn/p1_total:.1%}"
        )
    if p2_total:
        print(f"Part 2 ({p2_total}): meaning={p2_meaning/p2_total:.1%}, ipa={p2_ipa/p2_total:.1%}")

    print("\n=== SPOT CHECKS ===")
    for sw in SPOT_WORDS:
        hits = word_index.get(sw, [])
        if not hits:
            print(f"MISSING: {sw}")
        else:
            w = hits[0]
            print(
                f"OK {w['id']} | {w['word']} {w['phonetic']} freq={w['freq']} | "
                f"meaning={w['meaning'][:28]} | ex={w['exampleEn'][:45]}"
            )


if __name__ == "__main__":
    main()
