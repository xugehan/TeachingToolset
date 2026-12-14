# -*- coding: utf-8 -*-
"""家长会成绩查阅：周练、月考、期中和每周默写。"""

from __future__ import annotations

import json
from pathlib import Path
from zoneinfo import ZoneInfo

TZ = ZoneInfo("Asia/Shanghai")

EXAMS = [
    {"id": "w1", "label": "0907 周练", "full": 150},
    {"id": "w4", "label": "0921 周练", "full": 150},
    {"id": "mo", "label": "1008 月考", "full": 110},
    {"id": "w8", "label": "1019 周练", "full": 150},
    {"id": "mid", "label": "期中", "full": 110},
    {"id": "w12", "label": "1116 周练", "full": 150},
    {"id": "mo2", "label": "1201 月考", "full": 150},
]
DICTS = [
    {"id": "d0907", "label": "0907", "full": 100, "line": None},
    {"id": "d0914", "label": "0914", "full": 120, "line": 70},
    {"id": "d0921", "label": "0921", "full": 100, "line": 60},
    {"id": "d0928", "label": "0928", "full": 120, "line": 80},
    {"id": "d1008", "label": "1008", "full": 100, "line": 60},
    {"id": "d1019", "label": "1019", "full": 120, "line": 80},
    {"id": "d1026", "label": "1026", "full": 120, "line": 80},
    {"id": "d1108", "label": "1108", "full": 100, "line": 60},
    {"id": "d1115", "label": "1115", "full": 100, "line": 60},
    {"id": "d1122", "label": "1122", "full": 120, "line": 80},
    {"id": "d1129", "label": "1129", "full": 100, "line": 60},
]
GROUPS = [
    ("听力", [0, 1], 15),
    ("选词", [2], 5),
    ("完形", [3], 15),
    ("阅读", [4, 5, 6], 24),
    ("B卷", [7, 8], 20),
    ("语法填空", [9], 5),
    ("翻译", [10, 11, 12], 8),
    ("作文", [13], 18),
]
SEC_NAME = [
    "听短", "听长", "选词", "完形", "阅读A", "阅读B", "六选四",
    "B卷单选", "B卷篇章", "语法填空", "翻译1", "翻译2", "翻译3", "作文",
]
SEC_FULL = [5, 10, 5, 15, 8, 8, 8, 10, 10, 5, 2, 3, 3, 18]
# 期中卷：客观 64 + 主观 46。选词是 31–40，语篇语法是 21–30，句子语法是 68–77。
MID_NAME = [
    "听短", "听长", "选词", "完形", "阅读A", "阅读B", "六选四",
    "语篇语法", "句子语法", "翻译1", "翻译2", "翻译3", "翻译4", "作文",
]
MID_FULL = [5, 10, 10, 15, 8, 8, 8, 10, 5, 3, 3, 3, 4, 18]
MID_GROUPS = [
    ("听力", [0, 1], 15),
    ("选词", [2], 10),
    ("完形", [3], 15),
    ("阅读", [4, 5, 6], 24),
    ("语篇语法", [7], 10),
    ("句子语法", [8], 5),
    ("翻译", [9, 10, 11, 12], 13),
    ("作文", [13], 18),
]
# 跨考试能对齐的大题。阅读只含篇章，六选四单独看。
# 1008 的 B 卷（单选 + 篇章，20 分）后来几份卷子没有同名大题，不放进这条比较。
SKILLS = [
    {"id": "listen", "label": "听力"},
    {"id": "vocab", "label": "词汇"},
    {"id": "cloze", "label": "完形"},
    {"id": "read", "label": "阅读"},
    {"id": "gap", "label": "六选四"},
    {"id": "grammar", "label": "语法"},
    {"id": "trans", "label": "翻译"},
    {"id": "write", "label": "作文"},
]
SKILL_EXAMS = [
    {"id": "mo", "label": "1008 月考"},
    {"id": "mid", "label": "期中"},
    {"id": "w12", "label": "1116 周练"},
    {"id": "mo2", "label": "1201 月考"},
]
# 每个大题在该次 section 数组里的下标，以及满分。
SKILL_PARTS = {
    "mo": [
        ([0, 1], 15),
        ([2], 5),
        ([3], 15),
        ([4, 5], 16),
        ([6], 8),
        ([9], 5),
        ([10, 11, 12], 8),
        ([13], 18),
    ],
    "mid": [
        ([0, 1], 15),
        ([2], 10),
        ([3], 15),
        ([4, 5], 16),
        ([6], 8),
        ([7, 8], 15),
        ([9, 10, 11, 12], 13),
        ([13], 18),
    ],
    "w12": [
        ([0, 1], 25),
        ([3, 4], 30),
        ([5], 15),
        ([6, 7], 18),
        ([8], 8),
        ([2], 10),
        ([9, 10, 11, 12], 19),
        ([13], 25),
    ],
    "mo2": [
        ([0, 1], 25),
        ([3, 4], 20),
        ([5], 15),
        ([6, 7, 8], 22),
        ([9], 8),
        ([2], 10),
        ([11, 12, 13, 14], 15),
        ([15], 25),
    ],
}
W12_FULL = [10, 15, 10, 15, 15, 15, 8, 10, 8, 4, 4, 5, 6, 25]
MO2_ITEM_FULL = [10, 15, 10, 10, 10, 15, 8, 6, 8, 8, 10, 3, 3, 4, 5, 25]
MO2_GROUPS = [
    ("听力", [0, 1], 25),
    ("语法", [2], 10),
    ("词汇", [3, 4], 20),
    ("完形", [5], 15),
    ("阅读", [6, 7, 8], 22),
    ("六选四", [9], 8),
    ("概要", [10], 10),
    ("翻译", [11, 12, 13, 14], 15),
    ("作文", [15], 25),
]


def scores_path() -> Path:
    return Path(__file__).resolve().parents[2] / "data" / "parent_meeting" / "scores.json"


def load_scores() -> dict:
    with scores_path().open(encoding="utf-8") as handle:
        return json.load(handle)


def fmt_mean(n: float | None) -> str:
    if n is None:
        return "—"
    return f"{float(n):.2f}"


def fmt(n: float | None) -> str:
    if n is None:
        return "—"
    rounded = round(float(n), 1)
    if abs(rounded - round(rounded)) < 1e-6:
        return str(int(round(rounded)))
    return f"{rounded:.1f}"


def pct(score: float, full: float) -> float:
    return round(score / full * 1000) / 10


def student_key(student: dict) -> str:
    return f"{student['cls']}-{student['name']}"


def skill_scores(sec: list[float] | None, exam_id: str) -> list[float] | None:
    if not sec:
        return None
    parts = SKILL_PARTS[exam_id]
    if len(parts) != len(SKILLS):
        raise ValueError(exam_id)
    scores = []
    for idxs, _full in parts:
        scores.append(round(sum(sec[i] for i in idxs), 2))
    return scores


def rank_move(student: dict) -> dict | None:
    if student.get("midrank") is None or student.get("mo2rank") is None:
        return None
    delta = student["midrank"] - student["mo2rank"]
    if delta > 0:
        move = f"前进 {delta} 名"
    elif delta < 0:
        move = f"后退 {-delta} 名"
    else:
        move = "名次没变"
    text = f"期中年级第 {student['midrank']}，1201 月考年级第 {student['mo2rank']}，{move}"
    return {
        "mid": student["midrank"],
        "mo2": student["mo2rank"],
        "delta": delta,
        "text": text,
    }


def _versus_class(delta: float) -> str:
    if delta <= -0.5:
        return f"比班均分低 {fmt(abs(delta))} 个百分点"
    if delta >= 0.5:
        return f"比班均分高 {fmt(delta)} 个百分点"
    return "和班均分差不多"


def skill_report(student: dict, bundle: dict) -> dict | None:
    raw = student.get("sk")
    if not raw:
        return None
    klass = bundle["classes"].get(str(student["cls"])) or {}
    means = klass.get("sk_mean")
    if not means:
        return None
    rows = []
    for index, skill in enumerate(SKILLS):
        rates = []
        class_rates = []
        present = []
        for exam in SKILL_EXAMS:
            own = raw.get(exam["id"])
            class_scores = means.get(exam["id"])
            full = SKILL_PARTS[exam["id"]][index][1]
            if not own or not class_scores or own[index] is None or class_scores[index] is None:
                rates.append(None)
                class_rates.append(None)
                continue
            rate = pct(own[index], full)
            class_rate = pct(class_scores[index], full)
            delta = round(rate - class_rate, 1)
            rates.append(rate)
            class_rates.append(class_rate)
            present.append({"rate": rate, "cls": class_rate, "delta": delta})
        if not present:
            continue
        mean_rate = sum(item["rate"] for item in present) / len(present)
        mean_cls = sum(item["cls"] for item in present) / len(present)
        rows.append({
            "label": skill["label"],
            "n": len(present),
            "mean": mean_rate,
            "class_mean": mean_cls,
            "delta": mean_rate - mean_cls,
            "low_abs": sum(1 for item in present if item["rate"] < 60),
            "low_vs": sum(1 for item in present if item["delta"] <= -8),
            "rates": rates,
            "class_rates": class_rates,
        })
    comparable = [row for row in rows if row["n"] >= 2]
    if not comparable:
        return {"rows": rows, "headline": None, "extra": None, "focus": None, "serious": False}
    serious_rows = [row for row in comparable if _skill_is_weak(row)]
    if serious_rows:
        ranked = sorted(serious_rows, key=lambda row: (row["mean"], row["delta"]))
        serious = True
    else:
        ranked = sorted(comparable, key=lambda row: (row["mean"], row["delta"]))
        serious = False
    top = ranked[0]
    second = ranked[1] if serious and len(ranked) > 1 else None
    return {
        "rows": rows,
        "headline": _skill_headline(top, serious),
        "extra": None if second is None else _skill_headline(second, True, also=True),
        "focus": top["label"],
        "serious": serious,
        "focus_rates": top["rates"],
        "focus_class": top["class_rates"],
    }


def _skill_is_weak(row: dict) -> bool:
    if row["n"] < 2:
        return False
    if row["mean"] < 60:
        return True
    if row["low_abs"] >= 3:
        return True
    return row["delta"] <= -10 and row["low_vs"] >= 2


def _skill_headline(row: dict, serious: bool, also: bool = False) -> str:
    versus = _versus_class(row["delta"])
    bits = [f"{row['n']} 次平均 {fmt(row['mean'])}%，{versus}"]
    if row["low_abs"] >= 2:
        bits.append(f"{row['low_abs']} 次不到 60%")
    elif serious and row["low_vs"] >= 2:
        bits.append(f"{row['low_vs']} 次明显低于班均分")
    if serious and also:
        head = f"{row['label']}也需要补"
    elif serious:
        head = f"{row['label']}是最需要补的大题"
    else:
        head = f"相对最需要再抬的是{row['label']}"
    return f"{head}。{'，'.join(bits)}。"


BANDS = (
    (0, 50, "不到 50%"),
    (50, 60, "50%–60%"),
    (60, 70, "60%–70%"),
    (70, 80, "70%–80%"),
    (80, 101, "80% 以上"),
)


def dict_rate(student: dict) -> float | None:
    rates = []
    for score, meta in zip(student["dict"], DICTS):
        if score is not None:
            rates.append(score / meta["full"] * 100)
    if not rates:
        return None
    return sum(rates) / len(rates)


def paired_scores(students: list[dict]) -> list[dict]:
    rows = []
    for student in students:
        rate = dict_rate(student)
        if rate is None or student.get("mo") is None:
            continue
        rows.append({
            "name": student["name"],
            "cls": student["cls"],
            "key": student_key(student),
            "dict": rate,
            "mo": student["mo"],
        })
    return rows


def pearson(xs: list[float], ys: list[float]) -> float | None:
    count = len(xs)
    if count < 3 or count != len(ys):
        return None
    mean_x = sum(xs) / count
    mean_y = sum(ys) / count
    cov = sum((x - mean_x) * (y - mean_y) for x, y in zip(xs, ys))
    spread_x = sum((x - mean_x) ** 2 for x in xs) ** 0.5
    spread_y = sum((y - mean_y) ** 2 for y in ys) ** 0.5
    if spread_x == 0 or spread_y == 0:
        return None
    return cov / (spread_x * spread_y)


def band_rows(pairs: list[dict]) -> list[dict]:
    rows = []
    for low, high, label in BANDS:
        group = [item for item in pairs if low <= item["dict"] < high]
        rows.append({
            "label": label,
            "n": len(group),
            "mo_mean": None if not group else sum(item["mo"] for item in group) / len(group),
        })
    return rows


def correlation_brief(bundle: dict, student: dict | None = None) -> dict:
    pairs = paired_scores(bundle["students"])
    bands = band_rows(pairs)
    low = bands[0]["mo_mean"]
    high = bands[-1]["mo_mean"]
    headline = (
        f"全年级 {len(pairs)} 人里，默写平均不到 50% 的，月考均分 {fmt(low)}；"
        f"80% 以上的，月考均分 {fmt(high)}，高出 {fmt(high - low)} 分。"
    )
    personal = None
    if student is not None:
        rate = dict_rate(student)
        if rate is None or student.get("mo") is None:
            personal = "他的默写和月考对不齐，下面仍是全年级的情况。"
        else:
            band = bands[-1]
            for (low_edge, high_edge, _label), row in zip(BANDS, bands):
                if low_edge <= rate < high_edge:
                    band = row
                    break
            diff = student["mo"] - band["mo_mean"]
            if abs(diff) < 0.5:
                versus = "和这一档均分差不多"
            elif diff > 0:
                versus = f"比这一档高 {fmt(diff)} 分"
            else:
                versus = f"比这一档低 {fmt(abs(diff))} 分"
            personal = (
                f"{student['name']}默写平均 {fmt(rate)}%，月考 {fmt(student['mo'])}/110，"
                f"落在 {band['label']}。这一档月考均分 {fmt(band['mo_mean'])}，{versus}。"
            )
    return {"headline": headline, "personal": personal, "bands": bands, "pairs": pairs}


def parent_brief(student: dict, bundle: dict) -> dict:
    facts: list[str] = []
    improve: list[str] = []
    rank_bits = []
    if student.get("w1rank") is not None:
        rank_bits.append(f"0907 周练第 {student['w1rank']}")
    if student.get("w4rank") is not None:
        rank_bits.append(f"0921 周练第 {student['w4rank']}")
    if student.get("morank") is not None:
        rank_bits.append(f"月考第 {student['morank']}")
    if student.get("w8rank") is not None:
        rank_bits.append(f"1019 周练第 {student['w8rank']}")
    if student.get("midrank") is not None:
        rank_bits.append(f"期中第 {student['midrank']}")
    if student.get("w12rank") is not None:
        rank_bits.append(f"1116 周练第 {student['w12rank']}")
    if student.get("mo2rank") is not None:
        rank_bits.append(f"1201 月考第 {student['mo2rank']}")
    if len(rank_bits) >= 2:
        facts.append(" → ".join(rank_bits))

    dict_pcts = []
    lows = []
    for score, meta in zip(student["dict"], DICTS):
        if score is None:
            continue
        dict_pcts.append(score / meta["full"] * 100)
        line = meta["line"]
        if line is not None and score < line:
            lows.append(meta["label"])
    if not dict_pcts:
        facts.append("这几次默写都没有分")
        improve.append("默写一次都没登上，单词要单独补")
    else:
        avg = round(sum(dict_pcts) / len(dict_pcts))
        if len(student["dict"]) >= len(DICTS):
            last = student["dict"][-1]
            meta = DICTS[-1]
            if last is None:
                facts.append(f"默写得分率平均 {avg}%，{meta['label']} 没有分")
            else:
                facts.append(
                    f"默写得分率平均 {avg}%，{meta['label']} 是 {fmt(last)}/{meta['full']}"
                )
        else:
            facts.append(f"默写得分率平均 {avg}%")
        if lows:
            improve.append(f"默写 {('、'.join(lows))} 在重默线以下")

    if student.get("mo2") is not None:
        return _attach_weak(student, bundle, _mo2_brief(student, bundle, facts, improve))

    if student.get("mid") is not None and student.get("mid_sec") is not None:
        return _attach_weak(student, bundle, _mid_brief(student, bundle, facts, improve))

    if student.get("mo") is None or student.get("sec") is None:
        held = []
        if student.get("w1") is not None:
            held.append(f"0907 周练 {fmt(student['w1'])}/150，年级第 {student['w1rank']}")
        if student.get("w4") is not None:
            held.append(f"0921 周练 {fmt(student['w4'])}/150，年级第 {student['w4rank']}")
        summary = f"1008 月考没有成绩。{held[0]}。" if held else "1008 月考没有成绩。"
        extra = [held[1]] if len(held) > 1 else []
        return _attach_weak(student, bundle, {
            "summary": summary,
            "facts": extra + facts,
            "improve": (improve or ["先把缺的月考和默写补上"])[:3],
        })

    klass = bundle["classes"][str(student["cls"])]
    diff = student["mo"] - klass["mo_mean"]
    if abs(diff) < 0.3:
        vs = "和班均分持平"
    elif diff > 0:
        vs = f"比班均分高 {fmt(diff)} 分"
    else:
        vs = f"比班均分低 {fmt(abs(diff))} 分"
    summary = (
        f"月考 {fmt(student['mo'])}/110，年级第 {student['morank']}，"
        f"{student['cls']}班第 {student['mocr']}，{vs}。"
    )

    class_gp = klass["gp"]
    passage_class = klass["passage"]
    gaps = []
    sec = student["sec"]
    for index, (name, idxs, full) in enumerate(GROUPS):
        score = sum(sec[i] for i in idxs)
        class_rate = class_gp[index]
        if name == "B卷":
            choice = sec[7]
            passage = sec[8]
            if passage / 10 < choice / 10 - 0.2:
                name = "B 卷篇章"
                score = passage
                full = 10
                class_rate = passage_class
        rate = pct(score, full)
        gaps.append({
            "name": name,
            "score": score,
            "full": full,
            "rate": rate,
            "delta": round(rate - class_rate),
        })

    best = max(gaps, key=lambda item: item["delta"])
    if best["delta"] >= 10:
        facts.insert(
            0,
            f"{best['name']} {fmt(best['score'])}/{best['full']}，比班均分高 {best['delta']} 个百分点",
        )

    weak = sorted(gaps, key=lambda item: (item["rate"], item["delta"]))
    picked = [item for item in weak if item["rate"] < 75 and (item["delta"] <= -8 or item["rate"] < 55)][:2]
    skill_lines = []
    for item in picked:
        vs_class = f"，比班均分低 {abs(item['delta'])} 个百分点" if item["delta"] <= -8 else ""
        skill_lines.append(f"{item['name']} {fmt(item['score'])}/{item['full']}{vs_class}")
    if not skill_lines:
        nxt = next((item for item in weak if item["rate"] < 95), None)
        if nxt and nxt["rate"] < 85:
            skill_lines.append(f"{nxt['name']} {fmt(nxt['score'])}/{nxt['full']}，是还能再加分的一块")
    improve = skill_lines + improve

    earlier = [student[key] for key in ("w1rank", "w4rank") if student.get(key) is not None]
    if earlier and student["morank"] - min(earlier) >= 30:
        improve.append(f"名次从周练第 {min(earlier)} 落到月考第 {student['morank']}")

    return _attach_weak(student, bundle, {"summary": summary, "facts": facts, "improve": improve[:3]})


def _attach_weak(student: dict, bundle: dict, brief: dict) -> dict:
    report = skill_report(student, bundle)
    if report and report.get("serious") and report.get("headline"):
        improve = [report["headline"]] + [
            item for item in brief["improve"] if report["focus"] not in item
        ]
        brief = {**brief, "improve": improve[:3]}
    return brief


def _group_gaps(sec: list[float], groups: list[tuple], class_rates: list[float]) -> list[dict]:
    gaps = []
    for index, (name, idxs, full) in enumerate(groups):
        score = sum(sec[i] for i in idxs)
        rate = pct(score, full)
        class_rate = class_rates[index]
        gaps.append({
            "name": name,
            "score": score,
            "full": full,
            "rate": rate,
            "delta": round(rate - class_rate),
        })
    return gaps


def _gap_lines(gaps: list[dict]) -> tuple[list[str], list[str]]:
    facts = []
    best = max(gaps, key=lambda item: item["delta"])
    if best["delta"] >= 10:
        facts.append(
            f"{best['name']} {fmt(best['score'])}/{best['full']}，比班均分高 {best['delta']} 个百分点"
        )
    weak = sorted(gaps, key=lambda item: (item["rate"], item["delta"]))
    picked = [item for item in weak if item["rate"] < 75 and (item["delta"] <= -8 or item["rate"] < 55)][:2]
    lines = []
    for item in picked:
        vs_class = f"，比班均分低 {abs(item['delta'])} 个百分点" if item["delta"] <= -8 else ""
        lines.append(f"{item['name']} {fmt(item['score'])}/{item['full']}{vs_class}")
    if not lines:
        nxt = next((item for item in weak if item["rate"] < 95), None)
        if nxt and nxt["rate"] < 85:
            lines.append(f"{nxt['name']} {fmt(nxt['score'])}/{nxt['full']}，是还能再加分的一块")
    return facts, lines


def _mo2_brief(student: dict, bundle: dict, facts: list[str], improve: list[str]) -> dict:
    klass = bundle["classes"][str(student["cls"])]
    diff = student["mo2"] - klass["mo2_mean"]
    if abs(diff) < 0.3:
        vs = "和班均分持平"
    elif diff > 0:
        vs = f"比班均分高 {fmt(diff)} 分"
    else:
        vs = f"比班均分低 {fmt(abs(diff))} 分"
    summary = (
        f"1201 月考 {fmt(student['mo2'])}/150，年级第 {student['mo2rank']}，"
        f"{student['cls']}班第 {student['mo2cr']}，{vs}。"
    )
    moved = rank_move(student)
    if moved is not None:
        facts.insert(0, moved["text"])
    if student.get("mo2_sec") and klass.get("mo2_gp"):
        gaps = _group_gaps(student["mo2_sec"], MO2_GROUPS, klass["mo2_gp"])
        extra_facts, lines = _gap_lines(gaps)
        if extra_facts:
            facts = extra_facts + facts
        improve = lines + improve
    return {"summary": summary, "facts": facts, "improve": improve[:3]}


def _mid_brief(student: dict, bundle: dict, facts: list[str], improve: list[str]) -> dict:
    klass = bundle["classes"][str(student["cls"])]
    diff = student["mid"] - klass["mid_mean"]
    if abs(diff) < 0.3:
        vs = "和班均分持平"
    elif diff > 0:
        vs = f"比班均分高 {fmt(diff)} 分"
    else:
        vs = f"比班均分低 {fmt(abs(diff))} 分"
    summary = (
        f"期中 {fmt(student['mid'])}/110，年级第 {student['midrank']}，"
        f"{student['cls']}班第 {student['midcr']}，{vs}。"
    )

    gaps = []
    sec = student["mid_sec"]
    for index, (name, idxs, full) in enumerate(MID_GROUPS):
        score = sum(sec[i] for i in idxs)
        rate = pct(score, full)
        class_rate = klass["mid_gp"][index]
        gaps.append({
            "name": name,
            "score": score,
            "full": full,
            "rate": rate,
            "delta": round(rate - class_rate),
        })

    best = max(gaps, key=lambda item: item["delta"])
    if best["delta"] >= 10:
        facts.insert(
            0,
            f"{best['name']} {fmt(best['score'])}/{best['full']}，比班均分高 {best['delta']} 个百分点",
        )

    weak = sorted(gaps, key=lambda item: (item["rate"], item["delta"]))
    picked = [item for item in weak if item["rate"] < 75 and (item["delta"] <= -8 or item["rate"] < 55)][:2]
    skill_lines = []
    for item in picked:
        vs_class = f"，比班均分低 {abs(item['delta'])} 个百分点" if item["delta"] <= -8 else ""
        skill_lines.append(f"{item['name']} {fmt(item['score'])}/{item['full']}{vs_class}")
    if not skill_lines:
        nxt = next((item for item in weak if item["rate"] < 95), None)
        if nxt and nxt["rate"] < 85:
            skill_lines.append(f"{nxt['name']} {fmt(nxt['score'])}/{nxt['full']}，是还能再加分的一块")
    improve = skill_lines + improve

    earlier = [student[key] for key in ("w1rank", "w4rank", "morank", "w8rank") if student.get(key) is not None]
    if earlier and student["midrank"] - min(earlier) >= 30:
        improve.append(f"名次从第 {min(earlier)} 落到期中第 {student['midrank']}")

    return {"summary": summary, "facts": facts, "improve": improve[:3]}
