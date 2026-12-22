"""三種排程模式並排比較：24 小時時鐘圖、行程清單、統計指標。"""
import hashlib
import html
import importlib
import json
import math
from datetime import datetime, timedelta

import pandas as pd
import streamlit as st

from engine import MODES, solve
import r_charts

# 更新檔案後強制讀取新版，避免沿用記憶體裡的舊程式
importlib.reload(r_charts)

COLORS = {"工作": "#957352", "學習": "#647A92", "生活": "#BCCBD1",
          "健康": "#C3CDB6", "家務": "#D8CBBB", "休閒": "#A8767E",
          "興趣": "#627F6F", "交通": "#DDBFBA"}


def hhmm(slot, is_end=False):
    s = slot % 96
    if s == 0 and slot > 0 and is_end:
        return "24:00"
    return f"{s // 4:02d}:{s % 4 * 15:02d}"


def entropy(rows):
    """時間分配多樣性：正規化 Shannon entropy（0 到 1）。"""
    total = {}
    for r in rows:
        total[r["category"]] = total.get(r["category"], 0) + r["end"] - r["start"]
    if len(total) < 2:
        return 0.0
    n = sum(total.values())
    return -sum(v / n * math.log(v / n) for v in total.values()) / math.log(len(total))


def stats(result, tasks):
    diag = result["diagnostics"]
    done = [t for t in diag["task_details"] if t["selected"]]
    weight = sum(t["priority"] for t in tasks) or 1
    error = diag["ratio_error_percentage_points"]
    return {
        "完成率": 100 * len(done) / max(1, len(tasks)),
        "優先度加權完成率": 100 * sum(t["priority"] for t in done) / weight,
        "比例貼近度": 0 if error is None else max(0, 100 - error),
        "分配多樣性": 100 * entropy(result["rows"]),
        "連續不分段": 100 * len(done) / max(1, diag["total_segments"]),
    }


def timetable(rows, fixed):
    # solve() 回傳的 rows 已包含固定行程與交通時間，不需再加 fixed
    return sorted(rows, key=lambda r: r["start"])


def rows_html(rows):
    """精簡版行程清單：色塊、時間、名稱。"""
    lines = "".join(
        "<div style='display:flex; gap:8px; line-height:1.5; padding:3px 0;'>"
        f"<span style='color:{COLORS.get(r['category'], '#A8A5A0')}'>■</span>"
        "<span style='white-space:nowrap; font-variant-numeric:tabular-nums;'>"
        f"{hhmm(r['start'])}–{hhmm(r['end'], True)}</span>"
        f"<span>{html.escape(str(r['name']))}</span></div>"
        for r in rows)
    return f"<div style='font-size:0.9rem; margin-bottom:12px;'>{lines}</div>"


@st.cache_data(show_spinner="R 繪圖中...", max_entries=50)
def r_images(data):
    return r_charts.draw_mode_charts(data)


def chart_data(ok, tasks, fixed, day):
    """整理成 R 需要的長格式資料。"""
    clock, table = [], []
    for mode, result in ok.items():
        for r in timetable(result["rows"], fixed):
            start = max(r["start"], day * 96)
            end = min(r["end"], (day + 1) * 96)
            if end > start:
                clock.append({"mode": mode, "category": r["category"],
                              "start": (start - day * 96) / 4,
                              "end": (end - day * 96) / 4})
        for metric, value in stats(result, tasks).items():
            table.append({"mode": mode, "metric": metric, "value": value})
    return {"modes": list(MODES), "clock": clock, "stats": table}


def signature(data):
    text = json.dumps(data, ensure_ascii=False, sort_keys=True, default=str)
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def render(d, tasks, fixed, days, startdate, max_time, sig_data, persist):
    st.subheader("三種模式行程比較")
    st.caption("一次產生三種版本，比較後按圖下方的圓點選擇。")

    # 不含模式的指紋：資料有改就要重新產生，只換模式則不用
    base = signature({k: v for k, v in sig_data.items() if k != "mode"})

    if st.button("產生三種行程版本", type="primary", key="compare_run"):
        with st.spinner("正在求解三種模式..."):
            try:
                results = {m: solve(tasks=tasks, fixed=fixed, prefs=d,
                                    days=days, mode=m,
                                    max_time=min(max_time, 10))
                           for m in MODES}
                st.session_state.compare = {"base": base, "results": results}
            except Exception as e:
                st.error(f"產生失敗：{e}")

    saved = st.session_state.get("compare")
    if not saved:
        return
    if saved["base"] != base:
        st.warning("任務或設定已修改，請重新按「產生三種行程版本」。")
        return

    kinds = {t["category"] for t in tasks}
    if not (kinds & {"工作", "學習"}) or not (kinds & {"休閒", "興趣"}):
        st.warning("要看出模式差異，請同時加入「工作／學習」和"
                   "「休閒／興趣」兩類任務。")

    results = saved["results"]
    ok = {m: r for m, r in results.items()
          if r["status"] in ("OPTIMAL", "FEASIBLE")}

    plans = {m: sorted((x["name"], x["start"], x["end"]) for x in r["rows"])
             for m, r in ok.items()}
    if len(plans) == 3 and len({str(p) for p in plans.values()}) == 1:
        st.info("三種模式排出相同行程，通常是時間足夠、所有任務都排得下。"
                "任務總時間超過可用時間時，差異才會明顯。")

    day = 0
    if days > 1:
        day = st.selectbox(
            "查看哪一天", range(days), key="compare_day",
            format_func=lambda i: str(startdate + timedelta(days=i)))

    def choose(mode):
        new_sig = dict(sig_data, mode=mode)
        d["mode"] = mode
        d["result"] = dict(
            ok[mode], date=str(startdate), days=days,
            input_signature=signature(new_sig), max_time=max_time,
            generated_at=datetime.now().isoformat())
        persist()

    images = {}
    if ok:
        try:
            images = r_images(chart_data(ok, tasks, fixed, day))
        except Exception as e:
            st.error(f"R 繪圖失敗：{e}")

    for n, (col, mode) in enumerate(zip(st.columns(3), MODES), 1):
        with col, st.container(border=True):
            st.markdown(f"#### {mode}模式")
            if mode not in ok:
                st.warning(f"沒有可行排程（{results[mode]['status']}）")
                continue
            result = ok[mode]
            items = timetable(result["rows"], fixed)
            if f"clock_{n}.png" in images:
                st.image(images[f"clock_{n}.png"], width="stretch")
            picked = d["mode"] == mode and bool(d.get("result"))
            st.button("● 已選擇" if picked else "○ 選這個",
                      key=f"pick_{mode}", on_click=choose, args=(mode,),
                      width="stretch",
                      type="primary" if picked else "secondary")
            diag = result["diagnostics"]
            st.caption(f"工作學習 {diag['work_minutes']} 分｜"
                       f"休閒興趣 {diag['leisure_minutes']} 分｜"
                       f"未排入 {len(result['missing'])} 項")
            st.markdown("**當日行程**")
            today = [r for r in items
                     if day * 96 <= r["start"] < (day + 1) * 96]
            if today:
                st.markdown(rows_html(today), unsafe_allow_html=True)
            else:
                st.caption("這一天沒有行程")

            if days > 1:
                with st.expander("查看整週重點行程"):
                    by_day = {}
                    for r in items:
                        if r["category"] in ("工作", "學習", "休閒", "興趣"):
                            by_day.setdefault(r["start"] // 96, []).append(r)
                    for i, rows in by_day.items():
                        when = startdate + timedelta(days=i)
                        st.markdown(f"**{when:%m/%d}**")
                        st.markdown(rows_html(rows), unsafe_allow_html=True)
                    if not by_day:
                        st.caption("沒有排入工作、學習、休閒或興趣")

    st.markdown("　".join(
        f"<span style='color:{COLORS[c]}'>■</span> {c}" for c in COLORS),
        unsafe_allow_html=True)

    if images:
        st.markdown("#### 統計指標比較（R / ggplot2）")
        st.image(images["stats.png"], width="stretch")
        st.caption(
            "比例貼近度＝100－與目標比例的差距；"
            "分配多樣性＝各類別時間的正規化 Shannon entropy。")
