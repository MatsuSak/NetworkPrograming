# LLM + MCP 入門

## 1. LLM（大規模言語モデル）とは

**LLM（Large Language Model）** は大量のテキストデータで学習された AI モデルです。
自然言語の理解・生成を行い、質問応答・要約・コード生成など多様なタスクに利用できます。

### 代表的な LLM

| モデル | 開発元 | 特徴 |
|--------|--------|------|
| GPT-4o | OpenAI | 高精度、クラウド API |
| Claude | Anthropic | 安全性重視、長文処理に強い |
| Gemini | Google | マルチモーダル対応 |
| Llama 3 | Meta | オープンソース、ローカル実行可能 |
| Gemma 2 | Google | 軽量、オープンソース |

本演習ではプライバシーやコストの観点から、**ローカルで動作する LLM** を使用します。

## 2. Ollama --- ローカル LLM 実行環境

**Ollama** はローカルマシン上で LLM を簡単に実行できるツールです。
GPU がなくても CPU のみで動作します（速度は低下します）。

### 基本操作（Docker コンテナ内）

本演習では Ollama を **Docker コンテナ** として起動します（個別インストールは不要です）。

```bash
# モデルのダウンロード（コンテナ起動時に自動実行される）
ollama pull llama3.2:3b

# 対話モード（動作確認用）
ollama run llama3.2:3b
```

### API としての利用

Ollama は REST API を提供しており、プログラムから呼び出せます。

```bash
# チャット API
curl http://localhost:11434/api/chat \
  -d '{
    "model": "llama3.2:3b",
    "messages": [{"role": "user", "content": "CO2濃度が1000ppmを超えた場合の健康への影響を説明してください"}],
    "stream": false
  }'
```

```python
# Python から Ollama API を呼び出す例
import httpx

response = httpx.post("http://localhost:11434/api/chat", json={
    "model": "llama3.2:3b",
    "messages": [{"role": "user", "content": "CO2濃度が800ppmの部屋の換気について助言してください"}],
    "stream": False,
}, timeout=60)
print(response.json()["message"]["content"])
```

### Docker での利用

`docker compose up ollama` で Ollama コンテナを起動できます。
初回起動時はモデルのダウンロード（約 2GB）に数分かかります。

ホストからは `localhost:11434` でアクセスでき、Docker ネットワーク内の他コンテナからは `ollama:11434` でアクセスできます。

## 3. LLM の活用例（本演習）

本演習では以下のような場面で LLM を活用します。

- **データ分析**: CO2 濃度の傾向を自然言語で要約する
- **アラート文生成**: 異常値検出時にわかりやすい通知文を生成する
- **質問応答**: 「今日の教室の空気質はどうでしたか？」に回答する

```python
def analyze_co2_data(data: list[dict]) -> str:
    """CO2データをLLMで分析する。"""
    import httpx

    prompt = f"""
以下はある教室のCO2濃度データです（単位: ppm）。
傾向を分析し、換気の必要性について日本語で簡潔に説明してください。

データ: {data}
"""
    resp = httpx.post("http://ollama:11434/api/chat", json={
        "model": "llama3.2:3b",
        "messages": [{"role": "user", "content": prompt}],
        "stream": False,
    }, timeout=60)
    return resp.json()["message"]["content"]
```

## 4. MCP（Model Context Protocol）とは

**MCP（Model Context Protocol）** は、LLM が外部のツールやデータソースと連携するための標準プロトコルです。

### なぜ MCP が必要か

LLM は学習データに基づいて回答しますが、以下のような限界があります。

- リアルタイムのデータを持っていない
- 外部システムを操作できない
- 最新の情報にアクセスできない

MCP を使うことで、LLM がツール（関数）を呼び出し、外部データを取得したり操作を実行したりできるようになります。

```
従来:
  [ユーザ] → [LLM] → テキスト回答のみ

MCP:
  [ユーザ] → [LLM] → [MCP サーバ] → データベース / API / ファイル
                  ↑                         |
                  └─── 実行結果を返す ────┘
```

## 5. MCP の構成要素

| 要素 | 説明 |
|------|------|
| **MCP Host** | LLM を実行するアプリケーション |
| **MCP Client** | MCP サーバと通信するクライアント |
| **MCP Server** | ツールやデータを提供するサーバ |
| **Tool** | LLM が呼び出せる関数（例：データ取得、計算） |
| **Resource** | LLM が参照できるデータソース |

## 6. MCP サーバの実装例

本演習では、CO2 データを取得するツールを MCP サーバとして実装します。

```python
# mcp_server.py
import httpx
from mcp.server.fastmcp import FastMCP

mcp = FastMCP("環境測定ツール")

@mcp.tool()
async def get_latest_co2(limit: int = 10) -> str:
    """最新のCO2測定値を取得する"""
    async with httpx.AsyncClient() as client:
        resp = await client.get(
            "http://api:8000/co2/",
            params={"limit": limit}
        )
    readings = resp.json()
    if not readings:
        return "データがありません。"
    lines = [f"  {r['timestamp']}: CO2={r['co2']}ppm" for r in readings]
    return f"最新{len(readings)}件のCO2測定値:\n" + "\n".join(lines)

@mcp.tool()
async def get_co2_stats() -> str:
    """CO2の統計情報（件数・平均・最小・最大）を取得する"""
    async with httpx.AsyncClient() as client:
        resp = await client.get("http://api:8000/co2/stats")
    stats = resp.json()
    return (
        f"CO2統計情報:\n"
        f"  件数: {stats['count']}\n"
        f"  平均: {stats['mean']}ppm\n"
        f"  最小: {stats['min']}ppm\n"
        f"  最大: {stats['max']}ppm"
    )
```

## 7. MCP を使った対話の流れ

LLM が MCP ツールを使って回答する流れは以下のとおりです。

```
1. ユーザ: 「101号室のCO2濃度はいくつですか？」

2. LLM が判断: get_latest_co2 ツールを呼び出すべきだ

3. MCP Server が実行: get_latest_co2(limit=1)
   → "最新1件のCO2測定値:\n  2026-06-01T10:00:00+00:00: CO2=720ppm"

4. LLM が回答を生成:
   「現在のCO2濃度は720ppmです。
    一般的な基準では1000ppm以下が推奨されており、
    現在は良好な状態です。」
```

LLM はツールを呼び出すかどうかを自律的に判断します。
単純な質問にはツールを使わず、データが必要な質問にはツールを使います。

## 8. 本演習での構成

![システムアーキテクチャ](../fig/architecture-overview.drawio.svg)

### データの流れ

| 経路 | 流れ | 説明 |
|------|------|------|
| データ蓄積 | センサ → MQTT Subscriber → PostgreSQL | センサが送信した CO2 データを DB に保存 |
| データ閲覧 | ブラウザ → Streamlit → FastAPI → PostgreSQL | グラフや統計情報を表示 |
| AI チャット | ブラウザ → Streamlit (MCP Host) ⇄ Ollama / MCP Server → FastAPI → PostgreSQL | 自然言語で質問し、Dashboard が Ollama と MCP Server を仲介してデータを取得・回答 |

最終週では、この構成を使って CO2 データについて自然言語で質問・回答できるシステムを構築します。

## 参考リンク

- [Ollama 公式サイト](https://ollama.com/)
- [Ollama API リファレンス](https://github.com/ollama/ollama/blob/main/docs/api.md)
- [Model Context Protocol 公式](https://modelcontextprotocol.io/)
- [MCP 仕様（GitHub）](https://github.com/modelcontextprotocol/specification)
- [FastMCP（Python SDK）](https://github.com/modelcontextprotocol/python-sdk)
