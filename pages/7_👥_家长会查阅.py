# -*- coding: utf-8 -*-
"""家长会成绩查阅：按班级或姓名看周练、月考、期中和每周默写。"""

import math

import altair as alt
import pandas as pd
import streamlit as st

from english_toolkit.parent_meeting import (
    DICTS,
    EXAMS,
    MID_FULL,
    MID_NAME,
    MO2_GROUPS,
    SEC_FULL,
    SEC_NAME,
    SKILL_EXAMS,
    fmt,
    fmt_mean,
    load_scores,
    scores_path,
    correlation_brief,
    dict_rate,
    parent_brief,
    pct,
    rank_move,
    skill_report,
    student_key,
)

st.set_page_config(page_title="家长会查阅", page_icon="👥", layout="wide")

STUDENT_COLOR = "#2f9e44"
CLASS_COLOR = "#3b82f6"
GRADE_COLOR = "#868e96"
DICT_NOTE = (
    "纵轴是得分率（%）。0907、0921、1008、1108、1115、1129 满分 100，"
    "0914、0928、1019、1026、1122 满分 120。"
    "没登上的人不进当次年级名次。"
)
EXAM_NOTE = (
    "纵轴是得分率（%）。0907、0921、1019、1116 周练和 1201 月考满分 150，"
    "1008 月考和期中满分 110。"
)


def line_block(state_key, categories, series, caption):
    names = [item["name"] for item in series]
    picked = st.pills(
        "点一下就藏起这条线",
        names,
        selection_mode="multi",
        default=names,
        key=state_key,
    )
    visible = [item for item in series if item["name"] in (picked or [])]
    if not visible:
        st.caption("线都藏起来了，再点一次名字就打开。")
        return
    lows = [value for item in visible for value in item["data"] if value is not None]
    if not lows:
        st.caption("没有分，线画不出来。")
        return
    floor = min(lows)
    ymin = max(0, math.floor(floor / 10) * 10 - 10)
    rows = []
    for item in visible:
        for category, value in zip(categories, item["data"]):
            rows.append({"场次": category, "谁": item["name"], "得分率": value})
    frame = pd.DataFrame(rows)
    color_scale = alt.Scale(
        domain=names,
        range=[item["color"] for item in series],
    )
    base = alt.Chart(frame).encode(
        x=alt.X("场次:N", sort=categories, title=None, axis=alt.Axis(labelAngle=0)),
        y=alt.Y("得分率:Q", title=None, scale=alt.Scale(domain=[ymin, 100])),
        color=alt.Color("谁:N", scale=color_scale, legend=None),
        tooltip=["谁", "场次", alt.Tooltip("得分率:Q", format=".1f")],
    )
    chart = base.mark_line(point=True, strokeWidth=2.5)
    if len(visible) == 1:
        labels = base.mark_text(dy=-12, fontSize=13).encode(
            text=alt.Text("得分率:Q", format=".1f"),
        )
        chart = chart + labels
    chart = chart.properties(height=320).configure_view(strokeWidth=0)
    st.altair_chart(chart, width="stretch")
    st.caption(caption)


def show_correlation(bundle, student=None):
    brief = correlation_brief(bundle, student)
    st.markdown("**默写和月考**")
    st.markdown(brief["headline"])
    if brief["personal"]:
        st.markdown(brief["personal"])
    left, right = st.columns(2)
    with left:
        frame = pd.DataFrame({
            "默写": [item["dict"] for item in brief["pairs"]],
            "月考": [item["mo"] for item in brief["pairs"]],
            "谁": [f"{item['cls']}班 {item['name']}" for item in brief["pairs"]],
        })
        xs = frame["默写"].tolist()
        ys = frame["月考"].tolist()
        mean_x = sum(xs) / len(xs)
        mean_y = sum(ys) / len(ys)
        slope = sum((x - mean_x) * (y - mean_y) for x, y in zip(xs, ys)) / sum((x - mean_x) ** 2 for x in xs)
        intercept = mean_y - slope * mean_x
        x0, x1 = min(xs), max(xs)
        line = pd.DataFrame({"默写": [x0, x1], "月考": [intercept + slope * x0, intercept + slope * x1]})
        base = alt.Chart(frame).mark_circle(size=36, opacity=0.35, color="#adb5bd").encode(
            x=alt.X("默写:Q", title="默写得分率 %", scale=alt.Scale(domain=[0, 100])),
            y=alt.Y("月考:Q", title="月考分数", scale=alt.Scale(domain=[20, 110])),
            tooltip=["谁", alt.Tooltip("默写:Q", format=".1f"), alt.Tooltip("月考:Q", format=".1f")],
        )
        trend = alt.Chart(line).mark_line(color="#e8590c", strokeWidth=2.5).encode(x="默写:Q", y="月考:Q")
        layers = base + trend
        if student is not None and student.get("mo") is not None:
            rate = dict_rate(student)
            if rate is not None:
                dot = pd.DataFrame({"默写": [rate], "月考": [student["mo"]], "谁": [student["name"]]})
                mark = alt.Chart(dot).mark_circle(size=120, color=STUDENT_COLOR).encode(
                    x="默写:Q", y="月考:Q", tooltip=["谁", alt.Tooltip("默写:Q", format=".1f"), alt.Tooltip("月考:Q", format=".1f")],
                )
                layers = layers + mark
        st.altair_chart(layers.properties(height=300).configure_view(strokeWidth=0), width="stretch")
        st.caption("每个点是一个学生。横轴是历次默写的平均得分率，纵轴是 1008 月考原始分。橙线是整体趋势。")
    with right:
        st.dataframe(
            pd.DataFrame([
                {"默写得分率": row["label"], "人数": row["n"], "月考均分": fmt(row["mo_mean"])}
                for row in brief["bands"]
            ]),
            hide_index=True,
            width="stretch",
        )
        st.caption("同一档里月考仍有高有低。默写高的人，月考整体更高。")


def exam_series(student, bundle):
    own = []
    for exam in EXAMS:
        score = student[exam["id"]]
        own.append(None if score is None else pct(score, exam["full"]))
    klass = bundle["classes"][str(student["cls"])]
    return [
        {"name": student["name"], "data": own, "color": STUDENT_COLOR},
        {"name": f"{student['cls']}班均分", "data": klass["exam_pct"], "color": CLASS_COLOR},
        {"name": "年级均分", "data": bundle["grade"]["exam_pct"], "color": GRADE_COLOR},
    ]


def dict_series(student, bundle):
    own = []
    for index, meta in enumerate(DICTS):
        score = student["dict"][index]
        own.append(None if score is None else pct(score, meta["full"]))
    klass = bundle["classes"][str(student["cls"])]
    return [
        {"name": student["name"], "data": own, "color": STUDENT_COLOR},
        {"name": f"{student['cls']}班均分", "data": klass["dict_pct"], "color": CLASS_COLOR},
        {"name": "年级均分", "data": bundle["grade"]["dict_pct"], "color": GRADE_COLOR},
    ]


def exam_at(exam_id):
    return next(index for index, exam in enumerate(EXAMS) if exam["id"] == exam_id)


SCORE_FIELDS = {
    "w1": ("w1", "w1rank", "w1cr"),
    "w4": ("w4", "w4rank", "w4cr"),
    "mo": ("mo", "morank", "mocr"),
    "w8": ("w8", "w8rank", "w8cr"),
    "mid": ("mid", "midrank", "midcr"),
    "w12": ("w12", "w12rank", "w12cr"),
    "mo2": ("mo2", "mo2rank", "mo2cr"),
}


def rank_block(student):
    keys = [SCORE_FIELDS[exam["id"]][1] for exam in EXAMS]
    categories = [exam["label"] for exam in EXAMS]
    rows = []
    ranks = []
    for label, key in zip(categories, keys):
        rank = student.get(key)
        rows.append({"考试": label, "年级名次": rank})
        if rank is not None:
            ranks.append(rank)
    if len(ranks) < 2:
        st.caption("有年级名次的考试不足两次，折线画不出来。")
        return
    ceiling = max(ranks)
    ymax = ceiling + max(8, math.ceil(ceiling * 0.12))
    frame = pd.DataFrame(rows)
    labeled = frame.dropna(subset=["年级名次"])
    base = alt.Chart(frame).encode(
        x=alt.X("考试:N", sort=categories, title=None, axis=alt.Axis(labelAngle=0)),
        y=alt.Y(
            "年级名次:Q",
            title="年级名次",
            scale=alt.Scale(domain=[1, ymax], reverse=True),
        ),
        tooltip=["考试", alt.Tooltip("年级名次:Q", format=".0f")],
    )
    line = base.mark_line(point=True, strokeWidth=2.5, color=STUDENT_COLOR)
    texts = alt.Chart(labeled).mark_text(dy=16, fontSize=13, color=STUDENT_COLOR).encode(
        x=alt.X("考试:N", sort=categories),
        y=alt.Y("年级名次:Q", scale=alt.Scale(domain=[1, ymax], reverse=True)),
        text=alt.Text("年级名次:Q", format=".0f"),
    )
    chart = (line + texts).properties(height=300, width="container").configure_view(strokeWidth=0)
    st.altair_chart(chart, width="stretch")
    note = "纵轴是年级名次，1 在最上面。线往上是名次变好。"
    moved = rank_move(student)
    if moved is not None:
        note += moved["text"] + "。"
    st.caption(note)


def exam_table(student, bundle):
    grade_n = bundle["grade"]["exam_n"]
    rows = []
    fields = [SCORE_FIELDS[exam["id"]] for exam in EXAMS]
    for exam, (score_key, rank_key, class_key), n in zip(EXAMS, fields, grade_n):
        score = student[score_key]
        rows.append({
            "考试": exam["label"],
            "分数": "缺考" if score is None else f"{fmt(score)}/{exam['full']}",
            "得分率": "—" if score is None else f"{fmt(pct(score, exam['full']))}%",
            "年级名次": "—" if student[rank_key] is None else f"{student[rank_key]}/{n}",
            "班名次": "—" if student[class_key] is None else str(student[class_key]),
        })
    st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch")


def dict_table(student, bundle):
    rows = []
    for index, meta in enumerate(DICTS):
        score = student["dict"][index]
        line = meta["line"]
        if score is None:
            mark = "没有分"
        elif line is not None and score < line:
            mark = f"低于 {line}，要重默"
        elif line is None:
            mark = ""
        else:
            mark = "过线"
        rank = student["drank"][index]
        n = bundle["grade"]["dict_n"][index]
        rows.append({
            "日期": meta["label"],
            "分数": "—" if score is None else f"{fmt(score)}/{meta['full']}",
            "得分率": "—" if score is None else f"{fmt(pct(score, meta['full']))}%",
            "年级名次": "—" if rank is None else f"{rank}/{n}",
            "重默": mark,
        })
    st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch")


def section_table(title, names, fulls, scores, means):
    rows = []
    below = []
    for index, name in enumerate(names):
        score = scores[index]
        mean = means[index] if index < len(means) else None
        rows.append({"题": name, "得分": score, "满分": fulls[index], "班均分": mean})
        below.append(mean is not None and score < mean)
    frame = pd.DataFrame(rows)

    def paint(row):
        if below[row.name]:
            return ["background-color: #ffd6d6"] * len(row)
        return [""] * len(row)

    styled = frame.style.apply(paint, axis=1).format({
        "得分": fmt,
        "班均分": lambda value: "—" if value is None else fmt(value),
    })
    st.markdown(f"**{title}**")
    st.caption("粉色是低于班均分的题。")
    st.dataframe(styled, hide_index=True, width=420, height=560)


def _gap_text(delta):
    if delta <= -0.5:
        return f"低 {fmt(abs(delta))}"
    if delta >= 0.5:
        return f"高 {fmt(delta)}"
    return "持平"


def show_skills(student, bundle):
    report = skill_report(student, bundle)
    if not report or not report["rows"]:
        return
    st.markdown("**哪块要补**")
    if report["headline"]:
        st.markdown(report["headline"])
    if report["extra"]:
        st.markdown(report["extra"])
    if report.get("focus"):
        line_block(
            f"skill-focus-{student_key(student)}",
            [exam["label"] for exam in SKILL_EXAMS],
            [
                {"name": student["name"], "data": report["focus_rates"], "color": STUDENT_COLOR},
                {"name": f"{student['cls']}班均分", "data": report["focus_class"], "color": CLASS_COLOR},
            ],
            f"上面这条是{report['focus']}。四次是 1008 月考、期中、1116 周练、1201 月考。",
        )
    rows = []
    order = [row["label"] for row in report["rows"]]
    class_name = f"{student['cls']}班均分"
    for row in report["rows"]:
        rows.append({"大题": row["label"], "谁": student["name"], "得分率": row["mean"]})
        rows.append({"大题": row["label"], "谁": class_name, "得分率": row["class_mean"]})
    frame = pd.DataFrame(rows)
    chart = alt.Chart(frame).mark_bar().encode(
        x=alt.X("大题:N", sort=order, title=None, axis=alt.Axis(labelAngle=0)),
        xOffset="谁:N",
        y=alt.Y("得分率:Q", title=None, scale=alt.Scale(domain=[0, 100])),
        color=alt.Color(
            "谁:N",
            scale=alt.Scale(domain=[student["name"], class_name], range=[STUDENT_COLOR, CLASS_COLOR]),
            legend=alt.Legend(title=None),
        ),
        tooltip=["谁", "大题", alt.Tooltip("得分率:Q", format=".1f")],
    ).properties(height=280).configure_view(strokeWidth=0)
    st.altair_chart(chart, width="stretch")
    st.caption("每根柱子是该生和班均分在这几次考试里的平均得分率。阅读不含六选四。")
    table = []
    for row in report["rows"]:
        item = {
            "大题": row["label"],
            "平均": f"{fmt(row['mean'])}%",
            "班均分": f"{fmt(row['class_mean'])}%",
            "比班均分": _gap_text(row["delta"]),
        }
        for exam, rate in zip(SKILL_EXAMS, row["rates"]):
            item[exam["label"]] = "—" if rate is None else f"{fmt(rate)}%"
        table.append(item)
    shown = pd.DataFrame(table)

    def paint(row):
        if report["serious"] and row["大题"] == report["focus"]:
            return ["background-color: #ffd6d6"] * len(row)
        return [""] * len(row)

    st.dataframe(shown.style.apply(paint, axis=1), hide_index=True, width="stretch")
    st.caption(
        "比班均分是平均得分率之差。粉色是最需要补的大题："
        "平均不到 60%，或四次里有三次不到 60%，或两次都比班均分低 10 个百分点以上。"
    )


def show_latest_sections(student, bundle):
    klass = bundle["classes"][str(student["cls"])]
    if student.get("mo2_sec"):
        names = [name for name, _idxs, _full in MO2_GROUPS]
        fulls = [full for _name, _idxs, full in MO2_GROUPS]
        scores = [sum(student["mo2_sec"][i] for i in idxs) for _name, idxs, _full in MO2_GROUPS]
        means = klass.get("mo2_sec_mean") or []
        grouped = [
            None if not means else round(sum(means[i] for i in idxs), 2)
            for _name, idxs, _full in MO2_GROUPS
        ]
        section_table("1201 月考各大题", names, fulls, scores, grouped)
    elif student.get("mid_sec"):
        section_table(
            "期中各题",
            MID_NAME,
            MID_FULL,
            student["mid_sec"],
            klass.get("mid_sec_mean") or [],
        )
    elif student.get("sec"):
        section_table("月考各题", SEC_NAME, SEC_FULL, student["sec"], klass.get("sec_mean") or [])


def show_student(student, bundle):
    brief = parent_brief(student, bundle)
    klass = bundle["classes"][str(student["cls"])]
    st.button("回到班级", on_click=lambda: st.session_state.update(pin=None, pm_q=""))
    st.subheader(f"{student['cls']}班 {student['name']}")
    cols = st.columns(4)
    if student.get("mo2") is not None:
        diff = student["mo2"] - klass["mo2_mean"]
        cols[0].metric("1201 月考", f"{fmt(student['mo2'])}/150")
        cols[1].metric("年级名次", f"{student['mo2rank']}/{bundle['grade']['exam_n'][exam_at('mo2')]}")
        cols[2].metric("班名次", f"{student['mo2cr']}/{klass['mo2_n']}")
        cols[3].metric("比班均分", f"{fmt(diff)} 分", delta_color="off")
    elif student.get("mid") is None:
        cols[0].metric("期中", "缺考")
        cols[1].metric("年级名次", "—")
        cols[2].metric("班名次", "—")
        cols[3].metric("班均分", fmt_mean(klass.get("mid_mean")))
    else:
        diff = student["mid"] - klass["mid_mean"]
        cols[0].metric("期中", f"{fmt(student['mid'])}/110")
        cols[1].metric("年级名次", f"{student['midrank']}/{bundle['grade']['exam_n'][exam_at('mid')]}")
        cols[2].metric("班名次", f"{student['midcr']}/{klass['mid_n']}")
        cols[3].metric("比班均分", f"{fmt(diff)} 分", delta_color="off")
    st.markdown(f"**{brief['summary']}**")
    for fact in brief["facts"]:
        st.markdown(f"- {fact}")
    if brief["improve"]:
        st.markdown("**可以提升**")
        for item in brief["improve"]:
            st.markdown(f"- {item}")

    st.markdown("**历次考试年级排名**")
    rank_block(student)

    left, right = st.columns(2)
    with left:
        st.markdown("**历次考试得分率**")
        line_block(
            f"exam-{student_key(student)}",
            [exam["label"] for exam in EXAMS],
            exam_series(student, bundle),
            EXAM_NOTE + "只留一条线时才标数字。",
        )
        exam_table(student, bundle)
    with right:
        st.markdown("**历次默写得分率**")
        line_block(
            f"dict-{student_key(student)}",
            [meta["label"] for meta in DICTS],
            dict_series(student, bundle),
            DICT_NOTE,
        )
        dict_table(student, bundle)

    show_skills(student, bundle)
    show_latest_sections(student, bundle)
    show_correlation(bundle, student)


def class_table(bundle):
    rows = []
    for cls in range(1, 13):
        info = bundle["classes"][str(cls)]
        rows.append({
            "班级": f"{cls}班",
            "1201 月考均分": fmt_mean(info["mo2_mean"]),
            "得分率": "—" if info["exam_pct"][exam_at("mo2")] is None else f"{fmt(info['exam_pct'][exam_at('mo2')])}%",
            "年级名次": info.get("mo2_place") or "—",
            "有分人数": info["mo2_n"],
            "低于60%": info["mo2_low"],
            "年级前100": info["mo2_top100"],
            "_place": info.get("mo2_place") or 99,
        })
    frame = pd.DataFrame(rows).sort_values("_place").drop(columns="_place")
    st.dataframe(frame, hide_index=True, width="stretch")
    st.caption(
        f"1201 月考满分 150，年级均分 {fmt_mean(bundle['grade']['exam_mean'][exam_at('mo2')])}，"
        f"有分 {bundle['grade']['exam_n'][exam_at('mo2')]} 人。低于 60% 是不到 90 分。"
    )


def show_moves(bundle, cls):
    rows = []
    for student in bundle["students"]:
        if student["cls"] != cls:
            continue
        moved = rank_move(student)
        if moved is None or moved["delta"] == 0:
            continue
        rows.append((student, moved))
    up = sorted((item for item in rows if item[1]["delta"] > 0), key=lambda item: -item[1]["delta"])[:5]
    down = sorted((item for item in rows if item[1]["delta"] < 0), key=lambda item: item[1]["delta"])[:5]
    st.markdown("**期中到 1201 月考，年级名次变化最大的**")
    left, right = st.columns(2)

    def buttons(host, group, empty):
        if not group:
            host.caption(empty)
            return
        for student, moved in group:
            change = abs(moved["delta"])
            word = "前进" if moved["delta"] > 0 else "后退"
            if host.button(
                f"{student['name']}  第 {moved['mid']} → 第 {moved['mo2']}，{word} {change}",
                key=f"move-{student_key(student)}",
                width="stretch",
            ):
                st.session_state.pin = student_key(student)
                st.rerun()

    with left:
        st.markdown("上升")
        buttons(left, up, "没有人前进。")
    with right:
        st.markdown("下降")
        buttons(right, down, "没有人后退。")


def show_class(bundle, cls):
    info = bundle["classes"][str(cls)]
    cols = st.columns(4)
    cols[0].metric("1201 月考均分", f"{fmt_mean(info['mo2_mean'])}/150")
    cols[1].metric("年级名次", f"{info.get('mo2_place')}/12")
    cols[2].metric("低于 60%", info["mo2_low"])
    cols[3].metric("年级前 100", info["mo2_top100"])
    show_moves(bundle, cls)
    left, right = st.columns(2)
    with left:
        st.markdown("**历次考试得分率**")
        line_block(
            f"class-exam-{cls}",
            [exam["label"] for exam in EXAMS],
            [
                {"name": f"{cls}班", "data": info["exam_pct"], "color": CLASS_COLOR},
                {"name": "年级均分", "data": bundle["grade"]["exam_pct"], "color": GRADE_COLOR},
            ],
            EXAM_NOTE,
        )
    with right:
        st.markdown("**历次默写得分率**")
        line_block(
            f"class-dict-{cls}",
            [meta["label"] for meta in DICTS],
            [
                {"name": f"{cls}班", "data": info["dict_pct"], "color": CLASS_COLOR},
                {"name": "年级均分", "data": bundle["grade"]["dict_pct"], "color": GRADE_COLOR},
            ],
            DICT_NOTE,
        )
    show_correlation(bundle)
    st.markdown("**班里的学生**")
    st.caption("名字旁边是 1201 月考分数。")
    roster = [item for item in bundle["students"] if item["cls"] == cls]
    roster.sort(key=lambda item: (item.get("mo2cr") is None, item.get("mo2cr") or 999, item["name"]))
    columns = st.columns(3)
    for index, student in enumerate(roster):
        score = "缺考" if student.get("mo2") is None else fmt(student["mo2"])
        if columns[index % 3].button(
            f"{student['name']}  {score}",
            key=f"pick-{student_key(student)}",
            width="stretch",
        ):
            st.session_state.pin = student_key(student)
            st.rerun()


def matches_for(bundle, query, klass):
    text = query.strip()
    found = []
    for student in bundle["students"]:
        if klass != "全部" and student["cls"] != int(klass):
            continue
        if text and text not in student["name"]:
            continue
        if text or klass != "全部":
            found.append(student)
    return found


def main():
    if not scores_path().exists():
        st.title("家长会查阅")
        st.info(
            "这台电脑上还没有成绩册，这个页面先用不上。\n\n"
            "默写纸、成绩小分条、试卷生成器和英文报阅读都不受影响，从左边点进去就能用。"
        )
        return
    try:
        bundle = load_scores()
    except Exception:
        st.title("家长会查阅")
        st.error("成绩册放在这台电脑上，但读不出来。其他功能不受影响，可以从左边继续用。")
        return
    if "pin" not in st.session_state:
        st.session_state.pin = None

    st.title("家长会查阅")
    st.caption(
        "选一个班看全班，或直接搜姓名。成绩含 0907、0921、1019、1116 四次周练，"
        "1008 月考、期中、1201 月考，以及 0907 到 1129 的十一次默写。"
    )

    options = ["全部"] + [str(cls) for cls in range(1, 13)]
    klass = st.pills(
        "班级",
        options,
        default="全部",
        format_func=lambda value: "全部" if value == "全部" else f"{value}班",
        key="pm_class",
    ) or "全部"
    st.text_input("搜姓名", key="pm_q", placeholder="输入姓名中的一个字")
    query = st.session_state.get("pm_q", "")

    found = matches_for(bundle, query, klass) if query.strip() else []
    if query.strip() and len(found) == 1:
        st.session_state.pin = student_key(found[0])
    elif query.strip() and st.session_state.pin not in {student_key(item) for item in found}:
        st.session_state.pin = None

    pinned = None
    if st.session_state.pin:
        pinned = next(
            (item for item in bundle["students"] if student_key(item) == st.session_state.pin),
            None,
        )
        if pinned and klass != "全部" and str(pinned["cls"]) != klass:
            pinned = None
            st.session_state.pin = None

    if query.strip() and not found:
        st.warning("没有找到这个姓名。班级选「全部」可以跨班搜。")
        return

    if query.strip() and len(found) > 1 and pinned is None:
        st.caption(f"找到 {len(found)} 人，点姓名打开。")
        columns = st.columns(3)
        for index, student in enumerate(found):
            score = "缺考" if student.get("mo2") is None else f"1201 月考 {fmt(student['mo2'])}"
            if columns[index % 3].button(
                f"{student['cls']}班 {student['name']}  {score}",
                key=f"hit-{student_key(student)}",
                width="stretch",
            ):
                st.session_state.pin = student_key(student)
                st.rerun()
        return

    if pinned:
        show_student(pinned, bundle)
        return

    if klass == "全部":
        st.markdown("**各班 1201 月考**")
        class_table(bundle)
        st.caption("先选一个班，或直接搜姓名。点图表上的名字可以藏起那条线。")
        show_correlation(bundle)
        return

    show_class(bundle, int(klass))


main()
