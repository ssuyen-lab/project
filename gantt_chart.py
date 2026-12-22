"""結果頁的行事曆圖：資料交給 gantt.R（ggplot2）繪製。"""
import base64
import json
import os
import subprocess
import tempfile
from pathlib import Path

import streamlit as st

R_SCRIPT = Path(__file__).parent / "gantt.R"


@st.cache_data(show_spinner="R 繪圖中...", max_entries=50)
def draw(rows):
    with tempfile.TemporaryDirectory() as tmp:
        data_path = os.path.join(tmp, "data.json")
        with open(data_path, "w", encoding="utf-8") as f:
            json.dump(rows, f, ensure_ascii=False)
        proc = subprocess.run(
            ["Rscript", str(R_SCRIPT), data_path, tmp],
            capture_output=True, text=True, timeout=120,
            env={**os.environ, "LC_ALL": "C.UTF-8", "LANG": "C.UTF-8"})
        if proc.returncode != 0:
            raise RuntimeError(proc.stderr[-1500:] or "R 執行失敗")
        return Path(tmp, "gantt.png").read_bytes()


def show(view_df):
    try:
        image = draw(view_df.to_dict("records"))
    except Exception as e:
        st.error(f"R 繪圖失敗：{e}")
        return
    # 直接嵌入原始 PNG，避免圖片被縮小或重新壓縮而變模糊
    max_width = "100%" if view_df["日期"].nunique() > 1 else "700px"
    encoded = base64.b64encode(image).decode()
    st.markdown(
        f'<img src="data:image/png;base64,{encoded}" alt="行事曆" '
        f'style="width:100%;max-width:{max_width}">',
        unsafe_allow_html=True)
    st.download_button("下載行事曆圖片", image, "FlexiPlan_schedule.png",
                       "image/png", key="gantt_png")
