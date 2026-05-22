"""MCP Tools for CO2 sensor data.

TODO: 4つのツールを実装してください。
各ツールは FastAPI (http://api:8000) を呼び出してデータを取得します。
"""

import httpx
from mcp.server.fastmcp import FastMCP

from .config import API_BASE_URL

mcp = FastMCP("CO2 Sensor MCP Server")


@mcp.tool()
async def get_latest_co2(limit: int = 10) -> str:
    """最新のCO2測定値を取得する。

    TODO: GET /co2/?limit={limit} を呼び出し、結果を文字列で返す。
    ヒント:
      - httpx.AsyncClient() を使って API にリクエスト
      - response.json() で結果をパース
      - 人間が読みやすい形式で文字列として返す
    """
    # --- ここから実装 ---
    raise NotImplementedError("get_latest_co2 を実装してください")
    # --- ここまで ---


@mcp.tool()
async def get_co2_stats(since: str | None = None, until: str | None = None) -> str:
    """CO2測定値の統計情報（平均・標準偏差・最小・最大）を取得する。

    TODO: GET /co2/stats にクエリパラメータを付けて呼び出す。
    ヒント:
      - params dict を作り、since/until が None でないものだけ含める
      - 統計値を読みやすくフォーマットして返す
    """
    # --- ここから実装 ---
    raise NotImplementedError("get_co2_stats を実装してください")
    # --- ここまで ---


@mcp.tool()
async def check_co2_level(threshold: float = 1000.0) -> str:
    """現在のCO2レベルが閾値を超えているか判定する。

    TODO:
      1. get_latest_co2(limit=1) 相当のAPIコールで最新値を取得
      2. CO2値が threshold を超えていれば警告メッセージ
      3. 超えていなければ正常メッセージを返す
    """
    # --- ここから実装 ---
    raise NotImplementedError("check_co2_level を実装してください")
    # --- ここまで ---


@mcp.tool()
async def get_co2_trend(minutes: int = 60) -> str:
    """直近N分間のCO2トレンド（上昇・下降・安定）を分析する。

    TODO:
      1. since パラメータを計算して GET /co2/ を呼び出す
      2. 取得データの前半と後半の平均を比較
      3. トレンド（上昇↑ / 下降↓ / 安定→）を判定して返す
    """
    # --- ここから実装 ---
    raise NotImplementedError("get_co2_trend を実装してください")
    # --- ここまで ---
