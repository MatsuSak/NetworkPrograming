"""LLMチャットページ.

TODO: 以下を実装してください。
  1. Ollama API の tool calling を使って LLM とチャット
  2. LLM が必要に応じて MCP Server のツールを呼び出せるようにする
  3. チャット履歴を st.session_state で管理
"""

import streamlit as st

st.header("CO2 データ分析チャット")

# TODO: ここを実装してください
#
# ── アーキテクチャ ──────────────────────────────────────────
# このページは「オーケストレーター」として Ollama と MCP Server を仲介します:
#
#   ユーザー入力
#       ↓
#   Ollama (/api/chat + tools)
#       ↓ tool_calls を返す
#   このページが MCP Server のツールを実行
#       ↓ tool 結果を Ollama に返す
#   Ollama が最終回答を生成
#
# ── ヒント ──────────────────────────────────────────────────
#   import asyncio, httpx
#   from mcp.client.streamable_http import streamablehttp_client
#   from mcp import ClientSession
#   import os
#   OLLAMA_BASE_URL = os.getenv(
#       "OLLAMA_BASE_URL",
#       f"http://{os.getenv('OLLAMA_HOST', 'ollama')}:{os.getenv('OLLAMA_PORT', '11434')}",
#   )
#   OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "llama3.2:3b")
#   MCP_BASE_URL = os.getenv("MCP_BASE_URL", "http://mcp-server:8001")
#
#   1. TOOLS リストを定義 (Ollama の tool calling 形式):
#      MCP Server に登録されている4つのツールに対応させる
#      [{"type": "function", "function": {"name": "get_latest_co2", ...}}, ...]
#
#   2. call_mcp_tool(name, arguments) ヘルパー関数:
#      async with streamablehttp_client(url) → ClientSession → session.call_tool()
#      結果の .content[0].text を返す
#
#   3. st.session_state に messages リストを初期化
#
#   4. st.chat_input() でユーザー入力を受け取る
#
#   5. Ollama API に tools 付きでリクエスト:
#      httpx.post(f"{OLLAMA_BASE_URL}/api/chat", json={
#          "model": OLLAMA_MODEL,
#          "messages": messages,
#          "tools": TOOLS,
#          "stream": False,
#      })
#
#   6. レスポンスの message に tool_calls があれば:
#      a. tool_calls の各要素から name と arguments を取り出す
#      b. call_mcp_tool(name, arguments) で MCP ツールを実行
#      c. 結果を messages に追加 ({"role": "tool", "content": result})
#      d. 再度 Ollama に送信して最終回答を取得
#
#   7. st.chat_message() で会話を表示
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

