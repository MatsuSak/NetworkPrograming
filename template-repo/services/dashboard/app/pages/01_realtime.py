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

st.info("このページは未実装です。上のヒントを参考に実装してください。（実装の際，この行は削除してください）")
