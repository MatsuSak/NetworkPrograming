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

st.info("このページは未実装です。上のヒントを参考に実装してください。（実装の際，この行は削除してください）")
