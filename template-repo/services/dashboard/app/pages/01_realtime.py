"""リアルタイムCO2グラフページ.

TODO: 以下を実装してください。
  1. APIから最新のCO2データを取得
  2. Plotlyでリアルタイムグラフを描画
  3. st.metric で現在値・統計値を表示
  4. 自動更新 (st.rerun + time.sleep)
"""

import streamlit as st

st.header("リアルタイム CO2 モニター")

# TODO: ここを実装してください
# ヒント:
#   import httpx, pandas, plotly.express
#   import os
#   API_BASE_URL = os.getenv("API_BASE_URL", "http://api:8000")
#
#   1. httpx.get(f"{API_BASE_URL}/co2/?limit=100") でデータ取得
#   2. pandas.DataFrame に変換
#   3. plotly.express.line() でグラフ作成
#   4. st.plotly_chart() で表示
#   5. st.metric() で最新CO2値を表示
#   6. 自動更新:
#      refresh = st.number_input("更新間隔(秒)", value=30, min_value=5)
#      time.sleep(refresh)
#      st.rerun()

"""リアルタイムCO2グラフページ."""

import time

import httpx
import pandas as pd
import plotly.express as px
import streamlit as st

import os

API_BASE_URL = os.getenv("API_BASE_URL", "http://api:8000")


# ── 設定 ──────────────────────────────────────────────────
refresh = st.sidebar.number_input("更新間隔 (秒)", value=30, min_value=5, max_value=120)
limit = st.sidebar.number_input("表示件数", value=100, min_value=10, max_value=500)

# ── データ取得 ────────────────────────────────────────────
try:
    resp = httpx.get(f"{API_BASE_URL}/co2/", params={"limit": limit}, timeout=10)
    resp.raise_for_status()
    data = resp.json()
except Exception as e:
    st.error(f"API接続エラー: {e}")
    st.stop()

if not data:
    st.warning("データがありません。センサからのデータを待っています...")
    time.sleep(refresh)
    st.rerun()

# ── DataFrame 変換 ────────────────────────────────────────
df = pd.DataFrame(data)
df["timestamp"] = pd.to_datetime(df["timestamp"], format="ISO8601")
df = df.sort_values("timestamp")

# ── メトリクス表示 ────────────────────────────────────────
latest = df.iloc[-1]
previous = df.iloc[-2] if len(df) > 1 else None
col1, col2, col3 = st.columns(3)
co2_delta = f"{latest['co2'] - previous['co2']:.0f} ppm" if previous is not None else None
col1.metric("CO2", f"{latest['co2']:.0f} ppm", delta=co2_delta)
temp_delta = None
if previous is not None and pd.notna(latest.get("temperature")) and pd.notna(previous.get("temperature")):
    temp_delta = f"{latest['temperature'] - previous['temperature']:.1f} ℃"

col2.metric(
    "温度", 
    f"{latest['temperature']:.1f} ℃" if pd.notna(latest.get("temperature")) else "N/A", 
    delta=temp_delta
)

# 3. 湿度（delta追加）
hum_delta = None
if previous is not None and pd.notna(latest.get("humidity")) and pd.notna(previous.get("humidity")):
    hum_delta = f"{latest['humidity'] - previous['humidity']:.1f} %"

col3.metric(
    "湿度", 
    f"{latest['humidity']:.1f} %" if pd.notna(latest.get("humidity")) else "N/A", 
    delta=hum_delta
)

# ── グラフ描画 ────────────────────────────────────────────
fig = px.line(df, x="timestamp", y="co2", title="CO2 濃度の推移",
              labels={"timestamp": "時刻", "co2": "CO2 (ppm)"})
fig.add_hline(y=1000, line_dash="dash", line_color="red",
              annotation_text="換気推奨 (1000ppm)")
st.plotly_chart(fig, width="stretch")

# ── 温度・湿度グラフ (サブ) ───────────────────────────────
with st.expander("温度・湿度グラフ"):
    fig2 = px.line(df, x="timestamp", y=["temperature", "humidity"],
                   title="温度と湿度",
                   labels={"timestamp": "時刻", "value": "値"})
    st.plotly_chart(fig2, width="stretch")

# ── 自動更新 ──────────────────────────────────────────────
time.sleep(refresh)
st.rerun()

