"""分類流向圖：把分類使用情況交給 R 繪製。"""
import base64
import json
import os
import re
import subprocess
import tempfile
from pathlib import Path

import streamlit as st

R_SCRIPT = Path(__file__).parent / "category_flow.R"
TYPES = ("固定行程", "彈性任務", "生活活動")


def enlarge(svg, width=1600):
    """把 SVG 的原始尺寸放大（向量圖不會糊），確保能填滿版面。"""
    def resize(m):
        w, h = float(m.group(1)), float(m.group(2))
        return f'width="{width}" height="{round(width * h / w)}"'.encode()
    return re.sub(rb'width="([\d.]+)(?:pt)?" height="([\d.]+)(?:pt)?"',
                  resize, svg, count=1)


@st.cache_data(show_spinner="繪圖中...", max_entries=20)
def draw_flow(flows):
    with tempfile.TemporaryDirectory() as tmp:
        data_path = os.path.join(tmp, "data.json")
        with open(data_path, "w", encoding="utf-8") as f:
            json.dump(flows, f, ensure_ascii=False)
        proc = subprocess.run(
            ["Rscript", str(R_SCRIPT), data_path, tmp],
            capture_output=True, text=True, timeout=120, check=False,
            env={**os.environ, "LC_ALL": "C.UTF-8", "LANG": "C.UTF-8"})
        if proc.returncode != 0:
            raise RuntimeError(proc.stderr[-1500:] or "R 執行失敗")
        return enlarge((Path(tmp) / "flow.svg").read_bytes())


def summary(flows):
    """一句話說明目前最多的分類。"""
    totals = {}
    for f in flows:
        totals[f["category"]] = totals.get(f["category"], 0) + f["n"]
    total = sum(totals.values())
    top = max(totals, key=totals.get)
    main = max((f for f in flows if f["category"] == top), key=lambda f: f["n"])
    return (f"目前共 **{total} 個項目**，以**{top}**最多"
            f"（{totals[top]} 項，{totals[top] / total:.0%}），"
            f"其中 {main['n']} 項是{main['type']}。")


def render(rows):
    """rows：原本分類表格的資料。"""
    flows = [{"type": t, "category": r["分類名稱"], "n": r[t]}
             for r in rows for t in TYPES if r[t] > 0]
    if not flows:
        st.info("目前沒有任何行程或任務可以繪圖。")
        return
    st.markdown(summary(flows))
    try:
        data = base64.b64encode(draw_flow(flows)).decode("ascii")
        # 直接嵌入 SVG，避免 st.image 縮圖造成模糊
        st.markdown(
            f"<img src='data:image/svg+xml;base64,{data}' "
            "style='width:100%; height:auto; object-fit:contain; border-radius:12px;' alt='分類項目數量長條圖'>",
            unsafe_allow_html=True)
    except Exception as e:
        st.error(f"繪圖失敗：{e}")
        return
    st.caption("長條越長代表項目越多，括號內是項目類型。數字是項目數量，不是時數。")
    empty = [r["分類名稱"] for r in rows if not any(r[t] for t in TYPES)]
    if empty:
        st.caption(f"目前沒有項目的分類：{'、'.join(empty)}")
