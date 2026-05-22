import streamlit as st

st.set_page_config(page_title="CO2 Dashboard", page_icon="🌿", layout="wide")

st.title("CO2 環境測定ダッシュボード")
st.markdown("""
このダッシュボードでは、SCD41センサから取得したCO2データを可視化・分析できます。

**ページ一覧:**
- **Realtime** — リアルタイムCO2グラフ
- **Chat** — LLMチャットによるデータ分析
""")
