import json
import os
import subprocess
import tempfile
from pathlib import Path

R_SCRIPT = Path(__file__).parent / "mode_chart.R"



def draw_mode_charts(rows):
    """把三種模式的結果交給 R 畫圖，回傳兩張 PNG 圖片的內容。"""

    if not R_SCRIPT.is_file():
        raise FileNotFoundError(
            f"找不到 R 繪圖程式：{R_SCRIPT}"
        )

    with tempfile.TemporaryDirectory() as tmp:

        data_path = os.path.join(tmp, "data.json")

        with open(data_path, "w", encoding="utf-8") as f:
            json.dump(
                rows,
                f,
                ensure_ascii=False
            )

        env = {
            **os.environ,
            "LC_ALL": "C.UTF-8",
            "LANG": "C.UTF-8"
        }

        try:
            proc = subprocess.run(
                ["Rscript", str(R_SCRIPT), data_path, tmp],
                capture_output=True,
                text=True,
                timeout=120,
                env=env,
                check=False
            )

        except FileNotFoundError:
            raise RuntimeError(
                "找不到 Rscript，請確認已安裝 R 並設定環境變數。"
            )

        except subprocess.TimeoutExpired:
            raise RuntimeError(
                "R 繪圖超過 120 秒，請檢查繪圖程式。"
            )

        if proc.returncode != 0:
            raise RuntimeError(
                proc.stderr[-1500:] or "R 執行失敗"
            )

        images = []

        for name in ("minutes.png", "ratio.png"):

            image_path = os.path.join(tmp, name)

            if not os.path.isfile(image_path):
                raise RuntimeError(
                    f"R 繪圖完成，但沒有產生 {name}"
                )

            with open(image_path, "rb") as f:
                images.append(f.read())

        return images
