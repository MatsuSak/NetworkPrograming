# Week 3: Dashboard + MCP + LLM

**環境測定実験 (2026)**

---

## 本日の概要

今日はフロントエンド（Streamlit ダッシュボード）と AI（LLM チャット）を実装し、**ユーザが CO2 データを可視化・対話的に分析できる**ようにします。
まず MCP Server にデータ取得ツールを実装し、次に Streamlit でリアルタイムグラフを表示します。最後に Ollama（LLM）を使ったチャット機能を実装し、自然言語で CO2 データについて質問できるシステムを完成させます。

### 本日の目標

| # | 目標 | 確認方法 |
|---|------|----------|
| 1 | MCP Server の 4 つのツールを実装する | ビルドが通る（機能確認は実験3、依存APIは実験4） |
| 2 | Streamlit でリアルタイム CO2 グラフを表示する | ダッシュボードにグラフが描画される |
| 3 | LLM チャットで CO2 データについて質問できる | チャットページで応答が返る |
| 4 | MCP 経由で LLM がデータを参照できる | チャットで「最新のCO2は?」に正確に回答 |

### グループ実験の流れ

1. **実験 1** --- MCP Server に `get_latest_co2` / `get_co2_stats` / `check_co2_level` / `get_co2_trend` の 4 ツールを実装する
2. **実験 2** --- Streamlit で Plotly リアルタイムグラフと自動更新を実装する
3. **実験 3** --- Ollama API を呼び出す LLM チャット画面を実装し、MCP ツールでデータを参照できるようにする
4. **実験 4** --- 統合テストで全体が動作することを確認する

---

## 本日のアーキテクチャ

今日実装する部分を太字で示します。

![Week 3 アーキテクチャ](../fig/architecture-week3.drawio.svg)

---

## 基礎知識: MCP (Model Context Protocol)

MCP は LLM がツール (関数) を呼び出すための標準プロトコルです。

![MCP プロトコルフロー](../fig/architecture-mcp.drawio.svg)

本プロジェクトでは `FastMCP` を使って MCP Server を構築します。
各ツールは `@mcp.tool()` デコレータで登録し、内部で FastAPI を呼び出してデータを取得します。

---

## 実験 1: MCP Server ツールの実装 

**対象ファイル**: `services/mcp-server/app/tools.py`

### 設定の確認

`services/mcp-server/app/config.py`:

```python
API_BASE_URL = os.getenv("API_BASE_URL", "http://api:8000")
```

MCP Server は Docker ネットワーク内で `http://api:8000` を通じて FastAPI にアクセスします。

### TODO 1-1: `get_latest_co2`

```python
@mcp.tool()
async def get_latest_co2(limit: int = 10) -> str:
```

**やるべきこと**:

1. `httpx.AsyncClient` で API にリクエスト
2. 結果を人間が読みやすい文字列にフォーマット

```python
async with httpx.AsyncClient() as client:
    resp = await client.get(f"{API_BASE_URL}/co2/", params={"limit": limit})
    resp.raise_for_status()
    readings = resp.json()

if not readings:
    return "データがありません。"

lines = []
for r in readings:
    lines.append(f"  {r['timestamp']}: CO2={r['co2']}ppm, "
                 f"温度={r.get('temperature', 'N/A')}, "
                 f"湿度={r.get('humidity', 'N/A')}")
return f"最新{len(readings)}件のCO2測定値:\n" + "\n".join(lines)
```

### TODO 1-2: `get_co2_stats`

```python
@mcp.tool()
async def get_co2_stats(since: str | None = None, until: str | None = None) -> str:
```

**やるべきこと**:

1. クエリパラメータを構築 (`since`, `until` が `None` でない場合のみ含める)
2. `GET /co2/stats` を呼び出す
3. 統計値をフォーマットして返す

```python
params = {}
if since:
    params["since"] = since
if until:
    params["until"] = until

async with httpx.AsyncClient() as client:
    resp = await client.get(f"{API_BASE_URL}/co2/stats", params=params)
    resp.raise_for_status()
    stats = resp.json()

return (
    f"CO2統計情報:\n"
    f"  件数: {stats['count']}\n"
    f"  平均: {stats['mean']}ppm\n"
    f"  標準偏差: {stats['stddev']}ppm\n"
    f"  最小: {stats['min']}ppm\n"
    f"  最大: {stats['max']}ppm\n"
    f"  期間: {stats['start']} ~ {stats['end']}"
)
```

### TODO 1-3: `check_co2_level`

```python
@mcp.tool()
async def check_co2_level(threshold: float = 1000.0) -> str:
```

**やるべきこと**:

1. `GET /co2/?limit=1` で最新値を取得
2. CO2 値が `threshold` を超えているか判定
3. 結果メッセージを返す

```python
async with httpx.AsyncClient() as client:
    resp = await client.get(f"{API_BASE_URL}/co2/", params={"limit": 1})
    resp.raise_for_status()
    readings = resp.json()

if not readings:
    return "データがありません。"

latest = readings[0]
co2 = latest["co2"]

if co2 > threshold:
    return f"[警告] CO2={co2}ppm が閾値 {threshold}ppm を超えています! 換気を推奨します。"
else:
    return f"[正常] CO2={co2}ppm (閾値: {threshold}ppm)"
```

### TODO 1-4: `get_co2_trend`

```python
@mcp.tool()
async def get_co2_trend(minutes: int = 60) -> str:
```

**やるべきこと**:

1. `since` パラメータを計算 (現在時刻 - N 分)
2. `GET /co2/` で期間内のデータを取得
3. 前半と後半の平均を比較してトレンドを判定

```python
from datetime import datetime, timedelta, timezone

since = (datetime.now(timezone.utc) - timedelta(minutes=minutes)).isoformat()

async with httpx.AsyncClient() as client:
    resp = await client.get(
        f"{API_BASE_URL}/co2/", params={"since": since, "limit": 1000}
    )
    resp.raise_for_status()
    readings = resp.json()

if len(readings) < 2:
    return f"直近{minutes}分のデータが不足しています ({len(readings)}件)。"

# 時系列順に並べ替え (API は新しい順)
readings.reverse()
mid = len(readings) // 2
first_half_avg = sum(r["co2"] for r in readings[:mid]) / mid
second_half_avg = sum(r["co2"] for r in readings[mid:]) / (len(readings) - mid)
diff = second_half_avg - first_half_avg

if diff > 20:
    trend = "上昇傾向"
elif diff < -20:
    trend = "下降傾向"
else:
    trend = "安定"

return (
    f"直近{minutes}分のCO2トレンド: {trend}\n"
    f"  前半平均: {first_half_avg:.1f}ppm\n"
    f"  後半平均: {second_half_avg:.1f}ppm\n"
    f"  変化量: {diff:+.1f}ppm\n"
    f"  データ数: {len(readings)}件"
)
```

### 動作確認

まずビルドと起動が通ることを確認します。

```bash
docker compose up -d --build mcp-server
docker compose logs -f mcp-server
```

- ログに `SyntaxError` / `ImportError` やスタックトレースが出ず、MCP Server が起動すれば OK です。
- `@mcp.tool()` はインポート時にツールを登録するだけで、未実装の `raise NotImplementedError(...)` は**ツールが実際に呼ばれたときに初めて発生**します。そのため起動時点ではツール未実装でもログにエラーは出ません（起動成功＝構文・import が正しいことの確認まで）。
- 各ツールの実際の動作確認は **実験3（チャットでツールが呼ばれ、正しい回答が返るか）** で行います。`test_mcp.py`（実験4）は MCP ツールが依存する API エンドポイントの確認であり、`tools.py` 自体を直接テストするものではありません。

---

## 実験 2: リアルタイムダッシュボードの実装 

**対象ファイル**: `services/dashboard/app/pages/01_realtime.py`

### 概要

この実験では、CO2 データを**リアルタイムに可視化する Streamlit ページ**（`01_realtime.py`）を実装します。FastAPI の `GET /co2/` を **httpx で直接呼び出し**、取得データを pandas DataFrame に変換して、Plotly の折れ線グラフ・現在値メトリクス（`st.metric`）で表示し、一定間隔でページを再実行して自動更新します。

> 実験3 のチャットページ（`02_chat.py`）が LLM・MCP を介してデータにアクセスするのに対し、このページは **API を直接呼び出す**シンプルな構成です（LLM は使いません）。この役割の違いは実験3 でも再度説明します。

### 設定の確認

`services/dashboard/app/config.py`:

```python
API_BASE_URL = os.getenv("API_BASE_URL", "http://api:8000")
```

### 実装内容

以下の機能を実装してください。

1. API からデータ取得
2. Plotly で折れ線グラフを描画
3. `st.metric` で現在値を表示
4. 自動更新

### 実装例

```python
"""リアルタイムCO2グラフページ."""

import time

import httpx
import pandas as pd
import plotly.express as px
import streamlit as st

import os

API_BASE_URL = os.getenv("API_BASE_URL", "http://api:8000")

st.header("リアルタイム CO2 モニター")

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
col1, col2, col3 = st.columns(3)
col1.metric("CO2", f"{latest['co2']:.0f} ppm")
col2.metric("温度", f"{latest['temperature']:.1f} ℃" if latest["temperature"] else "N/A")
col3.metric("湿度", f"{latest['humidity']:.1f} %" if latest["humidity"] else "N/A")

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
```

### Streamlit の主要コンポーネント

| コンポーネント | 用途 |
|---------------|------|
| `st.metric()` | 数値指標の表示 (値と変化量) |
| `st.plotly_chart()` | Plotly グラフの描画 |
| `st.columns()` | 横並びレイアウト |
| `st.sidebar` | サイドバーにウィジェット配置 |
| `st.rerun()` | ページ再実行 (自動更新に使用) |
| `st.expander()` | 折りたたみセクション |

### 動作確認

```bash
docker compose up -d --build dashboard
```

`http://localhost:8501` を開き、「Realtime」ページでグラフが表示されることを確認してください。

> データ点が少なくても問題ありません。**スタックを起動した直後はデータが 30 秒ごとに 1 点ずつしか増えない**ため、グラフが疎（点が少ない・線が短い）でも、グラフとメトリクスが描画されていれば本実験としては OK です。完全に空（「データがありません。センサからのデータを待っています...」表示）の場合のみ、起動したまま 1〜2 分ほど待ち、最初の点が届くことを確認してください。

### チェックポイント

- [ ] CO2 の折れ線グラフが表示される（データ点が少なくても可）
- [ ] 最新値がメトリクスとして表示される
- [ ] 設定した間隔で自動更新される
- [ ] 1000ppm の基準線が表示される

---

## 実験 3: LLM チャットの実装 

**対象ファイル**: `services/dashboard/app/pages/02_chat.py`

### アーキテクチャ: Tool Calling ループ

実験 1 で実装した MCP Server のツールを、**LLM (Ollama) が自分の判断で呼び出せる**ようにします。
チャットページは Ollama と MCP Server の間を仲介する **オーケストレーター** の役割を果たします。

```
ユーザー「今の CO2 は?」
    │
    ▼

02_chat.py (オーケストレーター)                   
                                               
1. ユーザーの質問 + ツール定義を Ollama に送信     
                   ↓                           
2. Ollama が tool_calls を返す                   
   (例: get_latest_co2(limit=1))                
                   ↓                           
3. MCP Server のツールを実行                     
   MCP Client → MCP Server → FastAPI → D       
                   ↓                           
4. ツール結果を Ollama に返送                    
                   ↓                           
5. Ollama がデータに基づいて最終回答を生成         

    │
    ▼
ユーザーに回答を表示
```

> **ポイント**: LLM がどのツールを呼ぶかを自分で判断します。
> 「今の CO2 は?」→ `get_latest_co2` を呼ぶ、
> 「換気は必要?」→ `check_co2_level` を呼ぶ、という具合です。
> リアルタイムダッシュボード (01_realtime.py) は API を直接呼び出しますが、
> チャットページでは **LLM がツールを介して** データにアクセスします。

### Ollama Tool Calling API

Ollama は `tools` パラメータで関数定義を渡すと、LLM が必要に応じてツール呼び出しを返します。

**ステップ 1**: ツール定義付きでリクエスト

```python
resp = httpx.post(f"{OLLAMA_BASE_URL}/api/chat", json={
    "model": OLLAMA_MODEL,
    "messages": [
        {"role": "system", "content": "あなたはCO2データ分析アシスタントです。"},
        {"role": "user", "content": "今のCO2濃度は?"},
    ],
    "tools": [
        {
            "type": "function",
            "function": {
                "name": "get_latest_co2",
                "description": "最新のCO2測定値を取得する",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "limit": {"type": "integer", "description": "取得件数"}
                    },
                },
            },
        },
        # ... 他のツール定義
    ],
    "stream": False,
}, timeout=120)
```

**ステップ 2**: レスポンスを確認

LLM がツールを使いたい場合、`tool_calls` が返ります。

```python
msg = resp.json()["message"]

if msg.get("tool_calls"):
    # LLM がツール呼び出しを要求した
    for tc in msg["tool_calls"]:
        name = tc["function"]["name"]       # 例: "get_latest_co2"
        args = tc["function"]["arguments"]  # 例: {"limit": 1}
        # → MCP Server でツールを実行し、結果を取得
```

**ステップ 3**: ツール結果を返して最終回答を取得

```python
messages.append(msg)  # assistant の tool_calls メッセージ
messages.append({"role": "tool", "content": tool_result})  # ツール実行結果

# 再度 Ollama に送信 → 最終的な自然言語の回答が返る
resp = httpx.post(f"{OLLAMA_BASE_URL}/api/chat", json={
    "model": OLLAMA_MODEL,
    "messages": messages,
    "stream": False,
}, timeout=120)
answer = resp.json()["message"]["content"]
```

### MCP クライアントによるツール呼び出し

MCP Server のツールを呼び出すには、`mcp` ライブラリのクライアントを使います。

```python
import asyncio

from mcp import ClientSession
from mcp.client.streamable_http import streamablehttp_client


MCP_URL = f"{MCP_BASE_URL}/mcp/"


async def _call_mcp_tool(name: str, arguments: dict) -> str:
    """MCP Server に接続してツールを呼び出す。"""
    async with streamablehttp_client(MCP_URL) as (read, write, _):
        async with ClientSession(read, write) as session:
            await session.initialize()
            result = await session.call_tool(name, arguments)
            return result.content[0].text


def call_mcp_tool(name: str, arguments: dict) -> str:
    """同期ラッパー (Streamlit から呼び出す用)。"""
    loop = asyncio.new_event_loop()
    try:
        return loop.run_until_complete(_call_mcp_tool(name, arguments))
    finally:
        loop.close()
```

`MCP_URL` はモジュールレベルの変数として定義し、`MCP_BASE_URL`（`config.py` から取得）に MCP のパス `/mcp/` を付加しています。

> **なぜ `asyncio.new_event_loop()`?**
> MCP クライアントは非同期 (async) ですが、Streamlit のページスクリプトは同期的に実行されます。
> 新しいイベントループを作成して非同期処理を実行し、結果を同期的に返します。

### 設定の確認

```python
# services/dashboard/app/config.py
OLLAMA_BASE_URL = os.getenv(
    "OLLAMA_BASE_URL",
    f"http://{os.getenv('OLLAMA_HOST', 'ollama')}:{os.getenv('OLLAMA_PORT', '11434')}",
)
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "llama3.2:3b")
MCP_BASE_URL = os.getenv("MCP_BASE_URL", "http://mcp-server:8001")
```

### 実装例

```python
"""LLMチャットページ."""

import asyncio

import httpx
import streamlit as st
from mcp import ClientSession
from mcp.client.streamable_http import streamablehttp_client

import os

OLLAMA_BASE_URL = os.getenv(
    "OLLAMA_BASE_URL",
    f"http://{os.getenv('OLLAMA_HOST', 'ollama')}:{os.getenv('OLLAMA_PORT', '11434')}",
)
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "llama3.2:3b")
MCP_BASE_URL = os.getenv("MCP_BASE_URL", "http://mcp-server:8001")

st.header("CO2 データ分析チャット")

# ── セッション初期化 ──────────────────────────────────────
if "messages" not in st.session_state:
    st.session_state.messages = []

SYSTEM_PROMPT = (
    "あなたは環境測定の専門家AIアシスタントです。"
    "CO2データに基づいて、室内環境の分析や換気の提案を行ってください。"
    "利用可能なツールを積極的に使い、正確なデータに基づいて回答してください。"
    "回答は日本語で、簡潔にお願いします。"
)

# ── ツール定義 (MCP Server のツールに対応) ────────────────
TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "get_latest_co2",
            "description": "最新のCO2測定値を取得する",
            "parameters": {
                "type": "object",
                "properties": {
                    "limit": {"type": "integer", "description": "取得件数 (デフォルト: 10)"}
                },
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_co2_stats",
            "description": "CO2測定値の統計情報（平均・標準偏差・最小・最大）を取得する",
            "parameters": {
                "type": "object",
                "properties": {
                    "since": {"type": "string", "description": "開始日時 (ISO 8601)"},
                    "until": {"type": "string", "description": "終了日時 (ISO 8601)"},
                },
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "check_co2_level",
            "description": "現在のCO2レベルが閾値を超えているか判定する",
            "parameters": {
                "type": "object",
                "properties": {
                    "threshold": {"type": "number", "description": "CO2閾値 (ppm, デフォルト: 1000)"}
                },
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_co2_trend",
            "description": "直近N分間のCO2トレンド（上昇・下降・安定）を分析する",
            "parameters": {
                "type": "object",
                "properties": {
                    "minutes": {"type": "integer", "description": "分析する期間 (分, デフォルト: 60)"}
                },
            },
        },
    },
]

# ── MCP ツール呼び出しヘルパー ────────────────────────────
MCP_URL = f"{MCP_BASE_URL}/mcp/"


async def _call_mcp_tool(name: str, arguments: dict) -> str:
    """MCP Server に接続してツールを呼び出す。"""
    async with streamablehttp_client(MCP_URL) as (read, write, _):
        async with ClientSession(read, write) as session:
            await session.initialize()
            result = await session.call_tool(name, arguments)
            return result.content[0].text


def call_mcp_tool(name: str, arguments: dict) -> str:
    """MCP ツールを同期的に呼び出す。"""
    loop = asyncio.new_event_loop()
    try:
        return loop.run_until_complete(_call_mcp_tool(name, arguments))
    finally:
        loop.close()


# ── チャット履歴の表示 ────────────────────────────────────
for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

# ── ユーザー入力の処理 ────────────────────────────────────
if prompt := st.chat_input("CO2データについて質問してください"):
    # ユーザーメッセージを追加・表示
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    with st.chat_message("assistant"):
        with st.spinner("考え中..."):
            try:
                # Ollama に送信するメッセージを構築
                api_messages = [{"role": "system", "content": SYSTEM_PROMPT}]
                api_messages.extend(st.session_state.messages)

                # ── ステップ 1: ツール定義付きで Ollama に送信 ──
                resp = httpx.post(
                    f"{OLLAMA_BASE_URL}/api/chat",
                    json={
                        "model": OLLAMA_MODEL,
                        "messages": api_messages,
                        "tools": TOOLS,
                        "stream": False,
                    },
                    timeout=120,
                )
                resp.raise_for_status()
                msg = resp.json()["message"]

                # ── ステップ 2: tool_calls があれば MCP で実行 ──
                if msg.get("tool_calls"):
                    api_messages.append(msg)
                    for tc in msg["tool_calls"]:
                        tool_name = tc["function"]["name"]
                        tool_args = tc["function"]["arguments"]
                        st.caption(f"MCP tool: {tool_name}({tool_args})")
                        tool_result = call_mcp_tool(tool_name, tool_args)
                        api_messages.append({
                            "role": "tool",
                            "content": tool_result,
                        })

                    # ── ステップ 3: ツール結果を含めて再度送信 ──
                    resp = httpx.post(
                        f"{OLLAMA_BASE_URL}/api/chat",
                        json={
                            "model": OLLAMA_MODEL,
                            "messages": api_messages,
                            "stream": False,
                        },
                        timeout=120,
                    )
                    resp.raise_for_status()
                    answer = resp.json()["message"]["content"]
                else:
                    answer = msg["content"]

            except Exception as e:
                answer = f"エラーが発生しました: {e}"

        st.markdown(answer)

    # アシスタントの応答を履歴に追加
    st.session_state.messages.append({"role": "assistant", "content": answer})

# ── サイドバー ────────────────────────────────────────────
with st.sidebar:
    st.subheader("設定")
    if st.button("チャット履歴をクリア"):
        st.session_state.messages = []
        st.rerun()

    st.divider()
    st.caption(f"モデル: {OLLAMA_MODEL}")
    st.caption(f"MCP: {MCP_BASE_URL}")
```

### Tool Calling ループの流れ

| ステップ | 処理 | 実行場所 |
|---------|------|---------|
| 1 | ユーザーの質問 + ツール定義を送信 | → Ollama |
| 2 | LLM がツール呼び出しを決定 | Ollama 内部 |
| 3 | `tool_calls` を受け取り、MCP ツールを実行 | 02_chat.py → MCP Server |
| 4 | MCP ツールが API 経由でデータ取得 | MCP Server → FastAPI → DB |
| 5 | ツール結果を Ollama に返送 | 02_chat.py → Ollama |
| 6 | LLM がデータに基づいて回答を生成 | Ollama 内部 |

### Streamlit チャット関連のコンポーネント

| コンポーネント | 用途 |
|---------------|------|
| `st.chat_input()` | チャット入力欄 |
| `st.chat_message("user")` | ユーザーの吹き出し |
| `st.chat_message("assistant")` | アシスタントの吹き出し |
| `st.session_state` | ページ再読み込み間でデータを保持 |
| `st.spinner()` | 処理中表示 |
| `st.caption()` | ツール呼び出し状況の表示 |

### 動作確認

```bash
docker compose up -d --build dashboard
```

`http://localhost:8501` の「Chat」ページで以下を試してください。

- 「今のCO2濃度は?」 → `get_latest_co2` が呼ばれる
- 「換気が必要?」 → `check_co2_level` が呼ばれる
- 「直近1時間のトレンドは?」 → `get_co2_trend` が呼ばれる

ツールが呼ばれると、チャット内に `MCP tool: get_latest_co2(...)` のようなキャプションが表示されます。

> **注意**: Ollama は初回起動時にモデルのダウンロードが必要です。
> `docker compose logs -f ollama` でダウンロード状況を確認してください。
> モデルサイズ (llama3.2:3b) は約 2GB です。

### チェックポイント

- [ ] チャット入力にテキストを入力できる
- [ ] LLM からの応答が表示される
- [ ] データに関する質問で MCP ツールが呼び出される (キャプション表示)
- [ ] ツール結果に基づいた正確な回答が返る
- [ ] チャット履歴が保持される

---

## 実験 4: 統合テスト 

### MCP テストの実装

**対象ファイル**: `tests/test_mcp.py`

MCP ツールは内部的に FastAPI の `/co2/` エンドポイントを呼び出すため、API が正しく動作していればツールも動作します。ここでは MCP ツールが依存する API エンドポイントを直接テストし、間接的に確認します。

```python
class TestMCPDependencies:
    def test_get_co2_endpoint(self, client):
        """get_latest_co2 / get_co2_trend が依存する GET /co2/ の確認"""
        resp = client.get("/co2/", params={"limit": 5})
        assert resp.status_code == 200
        assert isinstance(resp.json(), list)

    def test_get_co2_stats_endpoint(self, client):
        """get_co2_stats が依存する GET /co2/stats の確認"""
        resp = client.get("/co2/stats")
        assert resp.status_code == 200
        data = resp.json()
        assert "count" in data
        assert "mean" in data

    def test_get_co2_with_limit(self, client):
        """check_co2_level が依存する GET /co2/?limit=1 の確認"""
        client.post("/co2/", json={"co2": 500.0})
        resp = client.get("/co2/", params={"limit": 1})
        assert resp.status_code == 200
        data = resp.json()
        assert isinstance(data, list)
        assert len(data) == 1
```

### テスト実行

テストは **`template-repo/` 直下**で実行します。先に `docker compose up -d` でスタックを起動し、API が立ち上がるまで少し待ってから実行してください。Windows の場合は **PowerShell**（Windows Terminal）、macOS / Linux の場合はターミナルを使ってください。

```bash
# Windows (PowerShell)
docker run --rm --network container:api -v "${PWD}/tests:/app/tests" -w /app python:3.12-slim sh -c "pip install -q pytest httpx && pytest -v tests/"

# macOS / Linux
docker run --rm --network container:api -v "$(pwd)/tests:/app/tests" -w /app python:3.12-slim sh -c "pip install -q pytest httpx && pytest -v tests/"
```

> `make` が使える環境（macOS / Linux / WSL）では `make test` でも同じテストを実行できます。

---

## 成果物（最終レポートに記載）

以下の実験結果は最終レポートの **第 5 章 5-3（実験結果）** に、**考察（必須）** は **第 6 章 6-3** に記載してください。
レポートの提出要項・締切は [README.md の「実験レポート」](../../README.md#実験レポート) を参照してください。

> **重要**: 実験中にスクリーンショットやコマンド出力をこまめに保存しておくこと。

| # | 内容 | 記載方法 |
|---|------|---------|
| 1 | リアルタイムダッシュボードにグラフが表示されている画面 | スクリーンショットを貼付 |
| 2 | LLM チャットで CO2 データについて質問し、回答が返っている画面 | スクリーンショットを貼付 |
| 3 | 実装したコード: `tools.py`, `01_realtime.py`, `02_chat.py` の変更箇所 | 等幅フォントでコードを掲載 |

**考察（必須）**:

1. MCP (Model Context Protocol) を使って LLM にツールを提供する仕組みを、ツール呼び出しの流れに沿って説明せよ
2. LLM が回答生成時に MCP ツールで取得した実データを参照できることの利点と限界（ハルシネーション等）について考察せよ

---

## 発展課題 (時間に余裕がある場合)

以下は必須ではありませんが、挑戦してみてください。

### 発展 A: メトリクスに変化量を表示

`st.metric` の `delta` パラメータを使って、前回値からの変化を表示する。

```python
st.metric("CO2", f"{current:.0f} ppm", delta=f"{current - previous:.0f}")
```

### 発展 B: 複数ツール呼び出しへの対応

LLM が 1 回のレスポンスで複数のツールを呼び出すケース（例: 「最新値と統計を教えて」）に対応する。
`tool_calls` を順番に処理し、すべての結果を `messages` に追加してから Ollama に返す。

### 発展 C: アラート機能

CO2 が 1000ppm を超えた場合に `st.warning` でアラートを表示する。

---

## 来週の予告

**Week 4: セキュリティ評価 + 最終発表**

構築したシステムに対してセキュリティ評価を行い、脆弱性の発見と対策の調査・提案を行います。

- MQTT 盗聴の実施
- API への不正リクエスト
- データ偽装（API 経由）
- ポートスキャン
- `evaluate.sh` によるセキュリティスキャン
- CIA 観点での問題と対策の整理
- グループ発表

> **予習**: MQTT の認証・暗号化、API のバリデーション、ファイアウォールの基本を調べておいてください。

---

## 参考資料

- [MCP 公式ドキュメント](https://modelcontextprotocol.io/)
- [Streamlit API Reference](https://docs.streamlit.io/library/api-reference)
- [Plotly Express](https://plotly.com/python/plotly-express/)
- [Ollama API ドキュメント](https://github.com/ollama/ollama/blob/main/docs/api.md)
- [httpx 公式ドキュメント](https://www.python-httpx.org/)
