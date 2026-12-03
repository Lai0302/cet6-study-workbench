#!/usr/bin/env python3
"""
Build public/exams_data.json indexing all 8 CET-6 exam & mock volumes:
  - 1 Self-Assessment Paper (2023.12 Set 1)
  - 12 Recent Real Exam Papers (2025.12, 2025.06, 2024.12, 2024.06 — 3 sets each)
  - 3 Full Mock Prediction Papers
  - 8 Sprint Real Exam Papers (2023.12–2022.06)
  - 60 Special Writing & Translation Prediction Topics (30 Writing + 30 Translation)
All answer keys verified from OCR + visual inspection of official 答案速查 pages.
"""
import json
import os
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
EXAM_DIR = Path(os.environ.get("CET6_EXAM_DIR") or (BASE / "exams_pdf"))
OUT = BASE / "public" / "exams_data.json"


def expand_key(groups: dict[int, str]) -> dict[str, str]:
    ans: dict[str, str] = {}
    for start_q, letters in groups.items():
        clean = letters.strip().upper()
        assert len(clean) == 5, f"Expected 5 letters at Q{start_q}, got {clean!r}"
        for i, ch in enumerate(clean):
            assert "A" <= ch <= "Z", f"Invalid letter {ch!r}"
            ans[str(start_q + i)] = ch
    return ans


def build_exams_data() -> dict:
    volumes = {
        "2025_12": {"title": "2025年12月六级真题详解（共3套）", "file": "2025年12月六级三套真题带答案解析.pdf", "pages": 80},
        "2025_06": {"title": "2025年6月六级真题详解（共3套）", "file": "2025年6月六级三套真题带答案解析.pdf", "pages": 80},
        "2024_12": {"title": "2024年12月六级真题详解（共3套）", "file": "2024年12月六级三套真题带答案解析.pdf", "pages": 80},
        "2024_06": {"title": "2024年6月六级真题详解（共3套）", "file": "2024年6月六级三套真题带答案解析.pdf", "pages": 80},
        "self_eval": {"title": "自我测评卷（2023年12月第1套）", "file": "就这样过英语六级 自我评测卷.pdf", "pages": 36},
        "mock_vol": {"title": "模拟预测卷（共3套详尽解析）", "file": "就这样过英语六级 模拟预测卷.pdf", "pages": 97},
        "sprint_vol": {"title": "刷题冲刺卷（2023.12–2022.06 共8套）", "file": "就这样过英语六级 刷题冲刺卷.pdf", "pages": 80},
        "special_pred": {"title": "专项预测（30篇易考范文 + 30篇翻译预测）", "file": "就这样过英语六级 专项预测.pdf", "pages": 34},
    }

    papers = [
        # ---- 2025.12 (3 sets) ----
        {
            "id": "2025_12_s1",
            "category": "recent",
            "vol": "2025_12",
            "badge": "最新真题 · 2025.12",
            "title": "2025年12月 六级真题（第1套）",
            "writingTopic": "为中国梦奋斗与青年实现自我价值",
            "transTopic": "尊老传统美德与长者食堂",
            "qStart": 3, "qEnd": 10, "aStart": 25, "aEnd": 45,
            "sections": {"writing": 3, "listening": 3, "reading": 5, "translation": 10, "key": 25},
            "hasListening": True,
            "longReadingMaxLetter": "P",
            "linkedListenDrill": "ls_2025_12_conv1",
            "answers": expand_key({
                1: "ADCAB", 6: "BDCDA", 11: "CABBD", 16: "BADCB", 21: "DCACD",
                26: "HJGCE", 31: "FDKLA", 36: "CHDLA", 41: "FMJOG", 46: "DADBB", 51: "CACDB",
            }),
        },
        {
            "id": "2025_12_s2",
            "category": "recent",
            "vol": "2025_12",
            "badge": "最新真题 · 2025.12",
            "title": "2025年12月 六级真题（第2套）",
            "writingTopic": "教师对学生学业与个人发展的深远影响",
            "transTopic": "传统与现代生活",
            "qStart": 11, "qEnd": 18, "aStart": 46, "aEnd": 67,
            "sections": {"writing": 11, "listening": 11, "reading": 13, "translation": 18, "key": 46},
            "hasListening": True,
            "longReadingMaxLetter": "P",
            "answers": expand_key({
                1: "BACDA", 6: "BDCBC", 11: "ACABD", 16: "CBDDA", 21: "CCADB",
                26: "IBMCK", 31: "ADFJO", 36: "FKJEM", 41: "IOCNH", 46: "ABCBC", 51: "DBDAC",
            }),
        },
        {
            "id": "2025_12_s3",
            "category": "recent",
            "vol": "2025_12",
            "badge": "最新真题 · 2025.12",
            "title": "2025年12月 六级真题（第3套·写译+阅读）",
            "writingTopic": "竞争日益激烈的世界，大学生如何做好准备",
            "transTopic": "精神追求与物质财富",
            "qStart": 19, "qEnd": 24, "aStart": 68, "aEnd": 80,
            "sections": {"writing": 19, "reading": 19, "translation": 24, "key": 68},
            "hasListening": False,
            "longReadingMaxLetter": "R",
            "answers": expand_key({
                26: "NGFJH", 31: "MECDB", 36: "QIAJR", 41: "LFKBN", 46: "BBACC", 51: "DCBAD",
            }),
        },
        # ---- 2025.06 (3 sets) ----
        {
            "id": "2025_06_s1",
            "category": "recent",
            "vol": "2025_06",
            "badge": "真题 · 2025.06",
            "title": "2025年6月 六级真题（第1套）",
            "writingTopic": "合理且负责任地使用社交媒体",
            "transTopic": "中国空间站科学研究与应用项目",
            "qStart": 3, "qEnd": 10, "aStart": 25, "aEnd": 46,
            "sections": {"writing": 3, "listening": 3, "reading": 5, "translation": 10, "key": 25},
            "hasListening": True,
            "longReadingMaxLetter": "P",
            "answers": expand_key({
                1: "CBDAA", 6: "DCDCB", 11: "ACCBB", 16: "DABAD", 21: "CDADB",
                26: "JBLFA", 31: "DCEGO", 36: "GCIDA", 41: "LFHBK", 46: "CABBC", 51: "DADCB",
            }),
        },
        {
            "id": "2025_06_s2",
            "category": "recent",
            "vol": "2025_06",
            "badge": "真题 · 2025.06",
            "title": "2025年6月 六级真题（第2套）",
            "writingTopic": "求职要求提高，大学生为职业生涯做准备",
            "transTopic": "南水北调工程",
            "qStart": 11, "qEnd": 18, "aStart": 47, "aEnd": 68,
            "sections": {"writing": 11, "listening": 11, "reading": 13, "translation": 18, "key": 47},
            "hasListening": True,
            "longReadingMaxLetter": "P",
            "answers": expand_key({
                1: "DBADB", 6: "CABDC", 11: "BACAD", 16: "CADAD", 21: "BCDBC",
                26: "BEFAI", 31: "DCGLN", 36: "CHBMM", 41: "EOLGN", 46: "CAADB", 51: "ACBDB",
            }),
        },
        {
            "id": "2025_06_s3",
            "category": "recent",
            "vol": "2025_06",
            "badge": "真题 · 2025.06",
            "title": "2025年6月 六级真题（第3套·写译+阅读）",
            "writingTopic": "人工智能技术应用与人类创造力",
            "transTopic": "中国科技创新与生态发展",
            "qStart": 19, "qEnd": 24, "aStart": 69, "aEnd": 80,
            "sections": {"writing": 19, "reading": 19, "translation": 24, "key": 69},
            "hasListening": False,
            "longReadingMaxLetter": "P",
            "answers": expand_key({
                26: "KBIAJ", 31: "CDFOE", 36: "EKHAI", 41: "MDLCJ", 46: "ACDAB", 51: "BBCDB",
            }),
        },
        # ---- 2024.12 (3 sets) ----
        {
            "id": "2024_12_s1",
            "category": "recent",
            "vol": "2024_12",
            "badge": "真题 · 2024.12",
            "title": "2024年12月 六级真题（第1套）",
            "writingTopic": "设定切实可行目标并坚持不懈努力",
            "transTopic": "中国航天与科技创新",
            "qStart": 3, "qEnd": 10, "aStart": 25, "aEnd": 45,
            "sections": {"writing": 3, "listening": 3, "reading": 5, "translation": 10, "key": 25},
            "hasListening": True,
            "longReadingMaxLetter": "P",
            "answers": expand_key({
                1: "DDBCA", 6: "ABCDB", 11: "DCBAA", 16: "CBDAD", 21: "BCCDA",
                26: "OBAJL", 31: "DEKNM", 36: "FCGJH", 41: "ODIEK", 46: "BBACD", 51: "DCACB",
            }),
        },
        {
            "id": "2024_12_s2",
            "category": "recent",
            "vol": "2024_12",
            "badge": "真题 · 2024.12",
            "title": "2024年12月 六级真题（第2套）",
            "writingTopic": "自律在个人成长中的重要性",
            "transTopic": "传统文化与现代传承",
            "qStart": 11, "qEnd": 18, "aStart": 46, "aEnd": 67,
            "sections": {"writing": 11, "listening": 11, "reading": 13, "translation": 18, "key": 46},
            "hasListening": True,
            "longReadingMaxLetter": "P",
            "answers": expand_key({
                1: "ACABD", 6: "CDBAB", 11: "BDCCA", 16: "DCBAC", 21: "BADDA",
                26: "LAFGN", 31: "HDOMI", 36: "EKGBH", 41: "MFNDI", 46: "ABDAD", 51: "ACDBC",
            }),
        },
        {
            "id": "2024_12_s3",
            "category": "recent",
            "vol": "2024_12",
            "badge": "真题 · 2024.12",
            "title": "2024年12月 六级真题（第3套·写译+阅读）",
            "writingTopic": "大学为学生提供探索可能性的绝佳机会",
            "transTopic": "中国社会发展新风貌",
            "qStart": 19, "qEnd": 24, "aStart": 68, "aEnd": 80,
            "sections": {"writing": 19, "reading": 19, "translation": 24, "key": 68},
            "hasListening": False,
            "longReadingMaxLetter": "P",
            "answers": expand_key({
                26: "JHOAI", 31: "LGCED", 36: "GCIDM", 41: "JEHAL", 46: "BCAAD", 51: "DBCCD",
            }),
        },
        # ---- 2024.06 (3 sets) ----
        {
            "id": "2024_06_s1",
            "category": "recent",
            "vol": "2024_06",
            "badge": "真题 · 2024.06",
            "title": "2024年6月 六级真题（第1套）",
            "writingTopic": "社会实践与学术学习同等重要",
            "transTopic": "中国传统婚礼习俗",
            "qStart": 3, "qEnd": 10, "aStart": 25, "aEnd": 46,
            "sections": {"writing": 3, "listening": 3, "reading": 5, "translation": 10, "key": 25},
            "hasListening": True,
            "longReadingMaxLetter": "P",
            "linkedListenDrill": "ls_2024_06_conv1",
            "answers": expand_key({
                1: "ABDAD", 6: "CDAAD", 11: "BBCDC", 16: "DACCB", 21: "CBBAD",
                26: "CHMFN", 31: "OEAGB", 36: "DHNFB", 41: "KEICL", 46: "ABBCD", 51: "ADBDC",
            }),
        },
        {
            "id": "2024_06_s2",
            "category": "recent",
            "vol": "2024_06",
            "badge": "真题 · 2024.06",
            "title": "2024年6月 六级真题（第2套）",
            "writingTopic": "数字素养与数字技能的重要性",
            "transTopic": "中国传统建筑与园林",
            "qStart": 11, "qEnd": 18, "aStart": 47, "aEnd": 67,
            "sections": {"writing": 11, "listening": 11, "reading": 13, "translation": 18, "key": 47},
            "hasListening": True,
            "longReadingMaxLetter": "P",
            "answers": expand_key({
                1: "BACCA", 6: "BADAB", 11: "BDCCD", 16: "ACBAB", 21: "DDADC",
                26: "AIBDC", 31: "OMLEN", 36: "CHBKI", 41: "DNJEO", 46: "BDADC", 51: "DCABA",
            }),
        },
        {
            "id": "2024_06_s3",
            "category": "recent",
            "vol": "2024_06",
            "badge": "真题 · 2024.06",
            "title": "2024年6月 六级真题（第3套·写译+阅读）",
            "writingTopic": "培养自主学习能力对个人发展越来越重要",
            "transTopic": "竹子与中华民族品格",
            "qStart": 19, "qEnd": 24, "aStart": 68, "aEnd": 80,
            "sections": {"writing": 19, "reading": 19, "translation": 24, "key": 68},
            "hasListening": False,
            "longReadingMaxLetter": "P",
            "answers": expand_key({
                26: "IOHBG", 31: "NAFJD", 36: "DIAKH", 41: "FJLGK", 46: "BCAAD", 51: "CDBDA",
            }),
        },
        # ---- Self Evaluation (1 set) ----
        {
            "id": "self_eval_1",
            "category": "self_eval",
            "vol": "self_eval",
            "badge": "🩺 考前摸底诊断卷",
            "title": "自我测评卷（2023年12月 第1套）",
            "writingTopic": "扎实的基础知识对掌握学科至关重要",
            "transTopic": "中国人口老龄化与社会保障",
            "qStart": 7, "qEnd": 16, "aStart": 17, "aEnd": 36,
            "sections": {"writing": 7, "listening": 7, "reading": 10, "translation": 16, "key": 17},
            "hasListening": True,
            "longReadingMaxLetter": "P",
            "answers": expand_key({
                1: "BCADA", 6: "CDBDA", 11: "CBADC", 16: "ADCAD", 21: "BBACB",
                26: "EDBMG", 31: "OCLAF", 36: "EHBGC", 41: "FIADJ", 46: "BCABA", 51: "DCBAD",
            }),
        },
        # ---- Mock Prediction (3 sets) ----
        {
            "id": "mock_1",
            "category": "mock",
            "vol": "mock_vol",
            "badge": "🎯 模拟预测卷 · 一",
            "title": "晓艳六级 模拟预测试题（一）",
            "writingTopic": "传统文化在现代面临的挑战与身份认同",
            "transTopic": "中国文化传承与创新",
            "qStart": 3, "qEnd": 11, "aStart": 29, "aEnd": 52,
            "sections": {"writing": 3, "listening": 3, "reading": 6, "translation": 11, "key": 29},
            "hasListening": True,
            "longReadingMaxLetter": "P",
            "answers": expand_key({
                1: "BCDCB", 6: "ADCAC", 11: "BDACB", 16: "CABDC", 21: "BACBD",
                26: "ALOJI", 31: "CBDKN", 36: "LCFDN", 41: "HKAOB", 46: "BCACB", 51: "CADBD",
            }),
        },
        {
            "id": "mock_2",
            "category": "mock",
            "vol": "mock_vol",
            "badge": "🎯 模拟预测卷 · 二",
            "title": "晓艳六级 模拟预测试题（二）",
            "writingTopic": "志愿服务成为社会生活愈发重要的一部分",
            "transTopic": "社区共建与时代风尚",
            "qStart": 12, "qEnd": 20, "aStart": 53, "aEnd": 75,
            "sections": {"writing": 12, "listening": 12, "reading": 15, "translation": 20, "key": 53},
            "hasListening": True,
            "longReadingMaxLetter": "P",
            "answers": expand_key({
                1: "ABACD", 6: "CBBDC", 11: "CBDAB", 16: "DBCCD", 21: "BBACD",
                26: "CEDLA", 31: "GINBJ", 36: "MAKFH", 41: "GENCL", 46: "CBACB", 51: "CDABB",
            }),
        },
        {
            "id": "mock_3",
            "category": "mock",
            "vol": "mock_vol",
            "badge": "🎯 模拟预测卷 · 三",
            "title": "晓艳六级 模拟预测试题（三）",
            "writingTopic": "人工智能广泛应用是对社会公平的考验",
            "transTopic": "北京历史文脉与中华文明",
            "qStart": 21, "qEnd": 28, "aStart": 76, "aEnd": 96,
            "sections": {"writing": 21, "listening": 21, "reading": 24, "translation": 28, "key": 76},
            "hasListening": True,
            "longReadingMaxLetter": "P",
            "answers": expand_key({
                1: "BABDA", 6: "BCCAB", 11: "DACAB", 16: "CBBDC", 21: "ABCBC",
                26: "FCGJL", 31: "BAHMI", 36: "EDAGL", 41: "INHMJ", 46: "CBBCA", 51: "AABCB",
            }),
        },
        # ---- Sprint Volume (8 sets: 2023.12 - 2022.06) ----
        {
            "id": "sprint_1",
            "category": "sprint",
            "vol": "sprint_vol",
            "badge": "⚡ 刷题冲刺卷（一）",
            "title": "2023年12月 第2套真题（冲刺卷一）",
            "writingTopic": "给予孩子更多自由探索培养独立与自信",
            "transTopic": "中国老龄化与多元养老模式",
            "qStart": 3, "qEnd": 11, "aStart": 12, "aEnd": 12,
            "sections": {"writing": 3, "listening": 3, "reading": 6, "translation": 11, "key": 12},
            "hasListening": True,
            "longReadingMaxLetter": "P",
            "answers": expand_key({
                1: "ADACC", 6: "BBCDB", 11: "ACDAB", 16: "BDACD", 21: "ADCBA",
                26: "DAFCB", 31: "NLHMO", 36: "FBIDG", 41: "LCJEK", 46: "CCABA", 51: "DDCBD",
            }),
        },
        {
            "id": "sprint_2",
            "category": "sprint",
            "vol": "sprint_vol",
            "badge": "⚡ 刷题冲刺卷（二）",
            "title": "2023年6月 第1套真题（冲刺卷二）",
            "writingTopic": "心理健康需要像身体健康一样受重视",
            "transTopic": "中国文化产品走向全球市场",
            "qStart": 13, "qEnd": 21, "aStart": 22, "aEnd": 22,
            "sections": {"writing": 13, "listening": 13, "reading": 16, "translation": 21, "key": 22},
            "hasListening": True,
            "longReadingMaxLetter": "P",
            "answers": expand_key({
                1: "BBCAD", 6: "CADAB", 11: "DCDBC", 16: "ACBDC", 21: "BDADA",
                26: "NKOMA", 31: "GDECI", 36: "CGAIF", 41: "KDMBH", 46: "DAACB", 51: "ABBCD",
            }),
        },
        {
            "id": "sprint_3",
            "category": "sprint",
            "vol": "sprint_vol",
            "badge": "⚡ 刷题冲刺卷（三）",
            "title": "2023年6月 第2套真题（冲刺卷三）",
            "writingTopic": "面对分歧应通过友好讨论与理性辩论达成共识",
            "transTopic": "中国现代制造业与创新发展",
            "qStart": 23, "qEnd": 31, "aStart": 32, "aEnd": 32,
            "sections": {"writing": 23, "listening": 23, "reading": 26, "translation": 31, "key": 32},
            "hasListening": True,
            "longReadingMaxLetter": "P",
            "answers": expand_key({
                1: "DABCC", 6: "ADBDC", 11: "BCBAA", 16: "DBACD", 21: "BDAAC",
                26: "HIJAK", 31: "MGNEB", 36: "EAFCH", 41: "BIEKG", 46: "ABAAD", 51: "ADBDC",
            }),
        },
        {
            "id": "sprint_4",
            "category": "sprint",
            "vol": "sprint_vol",
            "badge": "⚡ 刷题冲刺卷（四）",
            "title": "2023年3月 第1套真题（冲刺卷四）",
            "writingTopic": "告别容貌焦虑，欣赏内在之美",
            "transTopic": "明代地理学家徐霞客",
            "qStart": 33, "qEnd": 40, "aStart": 41, "aEnd": 41,
            "sections": {"writing": 33, "listening": 33, "reading": 36, "translation": 40, "key": 41},
            "hasListening": True,
            "longReadingMaxLetter": "P",
            "answers": expand_key({
                1: "ADBAD", 6: "DDCCA", 11: "DDACB", 16: "CBDCA", 21: "BADAB",
                26: "KGLHB", 31: "JAIND", 36: "EJBGD", 41: "MHCKF", 46: "ADBCD", 51: "ACABC",
            }),
        },
        {
            "id": "sprint_5",
            "category": "sprint",
            "vol": "sprint_vol",
            "badge": "⚡ 刷题冲刺卷（五）",
            "title": "2022年12月 第1套真题（冲刺卷五）",
            "writingTopic": "信息技术赋能大学生多元化高效学习",
            "transTopic": "青藏铁路与生态保护",
            "qStart": 42, "qEnd": 50, "aStart": 51, "aEnd": 51,
            "sections": {"writing": 42, "listening": 42, "reading": 45, "translation": 50, "key": 51},
            "hasListening": True,
            "longReadingMaxLetter": "P",
            "answers": expand_key({
                1: "ABADC", 6: "CDBBA", 11: "CDDBA", 16: "DABCA", 21: "BBCCD",
                26: "FAEKG", 31: "NBCIO", 36: "EIDAF", 41: "KHICG", 46: "ABBAD", 51: "BCACD",
            }),
        },
        {
            "id": "sprint_6",
            "category": "sprint",
            "vol": "sprint_vol",
            "badge": "⚡ 刷题冲刺卷（六）",
            "title": "2022年12月 第2套真题（冲刺卷六）",
            "writingTopic": "信息爆炸时代培养批判性思维与理性选择",
            "transTopic": "黄土高原地理与文明",
            "qStart": 52, "qEnd": 60, "aStart": 61, "aEnd": 61,
            "sections": {"writing": 52, "listening": 52, "reading": 55, "translation": 60, "key": 61},
            "hasListening": True,
            "longReadingMaxLetter": "P",
            "answers": expand_key({
                1: "AADCC", 6: "DBBAB", 11: "CACDB", 16: "CABBD", 21: "ADDAC",
                26: "BDALI", 31: "JOGME", 36: "FAICG", 41: "PEMDN", 46: "BBACC", 51: "DAACD",
            }),
        },
        {
            "id": "sprint_7",
            "category": "sprint",
            "vol": "sprint_vol",
            "badge": "⚡ 刷题冲刺卷（七）",
            "title": "2022年9月 真题（冲刺卷七）",
            "writingTopic": "数字时代大学生培养数字技能的重要性",
            "transTopic": "中国春节贴春联习俗",
            "qStart": 62, "qEnd": 70, "aStart": 71, "aEnd": 71,
            "sections": {"writing": 62, "listening": 62, "reading": 65, "translation": 70, "key": 71},
            "hasListening": True,
            "longReadingMaxLetter": "P",
            "answers": expand_key({
                1: "CDABC", 6: "BBDDC", 11: "ADCBA", 16: "DAABC", 21: "DBCAB",
                26: "LAIMO", 31: "BCHND", 36: "LEKGD", 41: "HBJCN", 46: "DCABC", 51: "DBDAC",
            }),
        },
        {
            "id": "sprint_8",
            "category": "sprint",
            "vol": "sprint_vol",
            "badge": "⚡ 刷题冲刺卷（八）",
            "title": "2022年6月 真题（冲刺卷八）",
            "writingTopic": "越来越多的人选择环保生活方式",
            "transTopic": "北京卢沟桥的历史与建筑",
            "qStart": 72, "qEnd": 79, "aStart": 80, "aEnd": 80,
            "sections": {"writing": 72, "listening": 72, "reading": 75, "translation": 79, "key": 80},
            "hasListening": True,
            "longReadingMaxLetter": "P",
            "answers": expand_key({
                1: "ABCAD", 6: "DCDAB", 11: "BCDAB", 16: "ADCCB", 21: "AADCB",
                26: "ABKHJ", 31: "GLIEF", 36: "EBJDK", 41: "FCGAH", 46: "BACDB", 51: "ADACD",
            }),
        },
    ]

    # Offset in 专项预测.pdf: book page 1 = PDF page 4 (offset = +3)
    special_predictions = {
        "vol": "special_pred",
        "totalPages": 34,
        "writing": [
            {"id": "spw_01", "num": 1, "cat": "校园生活", "title": "大学生创业", "page": 4},
            {"id": "spw_02", "num": 2, "cat": "校园生活", "title": "提笔忘字", "page": 4},
            {"id": "spw_03", "num": 3, "cat": "校园生活", "title": "法律知识的重要性", "page": 5},
            {"id": "spw_04", "num": 4, "cat": "校园生活", "title": "学校金融素养教育", "page": 5},
            {"id": "spw_05", "num": 5, "cat": "校园生活", "title": "大学生的身体素质", "page": 6},
            {"id": "spw_06", "num": 6, "cat": "校园生活", "title": "如何提高演讲技能", "page": 7},
            {"id": "spw_07", "num": 7, "cat": "社会生活", "title": "极简主义 (Minimalism)", "page": 7},
            {"id": "spw_08", "num": 8, "cat": "社会生活", "title": "如何应对内卷 (Involution)", "page": 8},
            {"id": "spw_09", "num": 9, "cat": "社会生活", "title": "工作压力对个人的影响", "page": 8},
            {"id": "spw_10", "num": 10, "cat": "社会生活", "title": "从“汉服热”看青年文化归属感", "page": 9},
            {"id": "spw_11", "num": 11, "cat": "社会生活", "title": "网红城市的利弊", "page": 9},
            {"id": "spw_12", "num": 12, "cat": "社会生活", "title": "数字时代的隐私及保护", "page": 10},
            {"id": "spw_13", "num": 13, "cat": "社会生活", "title": "博物馆免费开放的好处", "page": 10},
            {"id": "spw_14", "num": 14, "cat": "社会生活", "title": "无偿献血", "page": 11},
            {"id": "spw_15", "num": 15, "cat": "环境健康", "title": "践行低碳生活", "page": 12},
            {"id": "spw_16", "num": 16, "cat": "环境健康", "title": "外卖服务", "page": 12},
            {"id": "spw_17", "num": 17, "cat": "环境健康", "title": "废物回收再利用", "page": 13},
            {"id": "spw_18", "num": 18, "cat": "环境健康", "title": "均衡饮食", "page": 14},
            {"id": "spw_19", "num": 19, "cat": "科技网络", "title": "太空探索的意义", "page": 14},
            {"id": "spw_20", "num": 20, "cat": "科技网络", "title": "智能手机 App 泛滥的影响", "page": 15},
            {"id": "spw_21", "num": 21, "cat": "科技网络", "title": "科技是否会破坏文化多样性", "page": 15},
            {"id": "spw_22", "num": 22, "cat": "科技网络", "title": "虚拟现实技术的应用", "page": 16},
            {"id": "spw_23", "num": 23, "cat": "科技网络", "title": "互联网和数字技术对现代生活的影响", "page": 16},
            {"id": "spw_24", "num": 24, "cat": "引言谚语", "title": "只要有耐心，总有成功机会", "page": 17},
            {"id": "spw_25", "num": 25, "cat": "引言谚语", "title": "细节决定成败", "page": 18},
            {"id": "spw_26", "num": 26, "cat": "引言谚语", "title": "求知之道，在于发问", "page": 18},
            {"id": "spw_27", "num": 27, "cat": "引言谚语", "title": "天才不过是勤奋加努力", "page": 19},
            {"id": "spw_28", "num": 28, "cat": "图画图表", "title": "互联网对学习的利与弊", "page": 19},
            {"id": "spw_29", "num": 29, "cat": "图画图表", "title": "快餐的便利性与潜在问题", "page": 20},
            {"id": "spw_30", "num": 30, "cat": "图画图表", "title": "中国人口出生率下降及其原因（图表）", "page": 21},
        ],
        "translation": [
            {"id": "spt_01", "num": 1, "title": "一小时生活圈", "page": 22},
            {"id": "spt_02", "num": 2, "title": "数字丝路", "page": 22},
            {"id": "spt_03", "num": 3, "title": "海南自由贸易港（高水平开放）", "page": 22},
            {"id": "spt_04", "num": 4, "title": "中医针灸", "page": 23},
            {"id": "spt_05", "num": 5, "title": "人形机器人马拉松", "page": 23},
            {"id": "spt_06", "num": 6, "title": "低空经济", "page": 24},
            {"id": "spt_07", "num": 7, "title": "文创热（国博凤冠冰箱贴）", "page": 24},
            {"id": "spt_08", "num": 8, "title": "直播带货，助力乡村振兴", "page": 24},
            {"id": "spt_09", "num": 9, "title": "中国铁路网络", "page": 25},
            {"id": "spt_10", "num": 10, "title": "马拉松与全民健身", "page": 25},
            {"id": "spt_11", "num": 11, "title": "打铁花（非遗）", "page": 26},
            {"id": "spt_12", "num": 12, "title": "壁画（墙壁上的图书馆）", "page": 26},
            {"id": "spt_13", "num": 13, "title": "簪花（非遗民俗）", "page": 26},
            {"id": "spt_14", "num": 14, "title": "中国瓷器", "page": 27},
            {"id": "spt_15", "num": 15, "title": "《黑神话：悟空》", "page": 27},
            {"id": "spt_16", "num": 16, "title": "故宫博物院", "page": 28},
            {"id": "spt_17", "num": 17, "title": "职业目标", "page": 28},
            {"id": "spt_18", "num": 18, "title": "数字消费", "page": 28},
            {"id": "spt_19", "num": 19, "title": "筷子文化", "page": 29},
            {"id": "spt_20", "num": 20, "title": "中国传统乐器", "page": 29},
            {"id": "spt_21", "num": 21, "title": "天坛", "page": 29},
            {"id": "spt_22", "num": 22, "title": "圆明园", "page": 30},
            {"id": "spt_23", "num": 23, "title": "粤剧", "page": 30},
            {"id": "spt_24", "num": 24, "title": "自动驾驶", "page": 31},
            {"id": "spt_25", "num": 25, "title": "银发旅游", "page": 31},
            {"id": "spt_26", "num": 26, "title": "非遗经济", "page": 31},
            {"id": "spt_27", "num": 27, "title": "中国古诗词", "page": 32},
            {"id": "spt_28", "num": 28, "title": "塔克拉玛干沙漠治理", "page": 32},
            {"id": "spt_29", "num": 29, "title": "人脸识别技术", "page": 33},
            {"id": "spt_30", "num": 30, "title": "数字化农业", "page": 33},
        ],
    }

    return {"volumes": volumes, "papers": papers, "specialPredictions": special_predictions}


def main():
    data = build_exams_data()
    for vid, v in data["volumes"].items():
        pdf = EXAM_DIR / v["file"]
        assert pdf.is_file(), f"Missing PDF for {vid}: {pdf}"
    for p in data["papers"]:
        v = data["volumes"][p["vol"]]
        assert 1 <= p["qStart"] <= p["qEnd"] <= v["pages"], f"Bad q range for {p['id']}"
        assert 1 <= p["aStart"] <= p["aEnd"] <= v["pages"], f"Bad a range for {p['id']}"
        expected_n = 55 if p["hasListening"] else 30
        assert len(p["answers"]) == expected_n, f"{p['id']}: expected {expected_n} answers, got {len(p['answers'])}"

    OUT.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Wrote {OUT} ({OUT.stat().st_size:,} bytes): {len(data['volumes'])} volumes, {len(data['papers'])} full papers, 60 special predictions")


if __name__ == "__main__":
    main()
