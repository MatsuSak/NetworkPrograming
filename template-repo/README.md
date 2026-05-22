# CO2 環境測定 Web アプリ

環境測定演習 (2026) のテンプレートリポジトリです。SCD41 CO2 センサのデータを収集・可視化・分析する Web アプリケーションを構築します。

## アーキテクチャ

<!-- アーキテクチャ図は実験資料 (docs/fig/architecture-overview.drawio.svg) を参照してください -->

| サービス | 技術 | ポート |
|----------|------|--------|
| API | FastAPI | 8000 |
| Database | PostgreSQL 16 | 5432 |
| MQTT Subscriber | paho-mqtt + SQLAlchemy | — |
| MCP Server | mcp[cli] | 8001 |
| Dashboard | Streamlit | 8501 |
| LLM | Ollama (llama3.2:3b) | 11434 |

## クイックスタート

```bash
# 1. リポジトリをクローン
git clone <your-repo-url>
cd <repo-name>

# 2. 環境変数を設定
cp .env.example .env
# .env を編集して MQTT_BROKER を AP-P のIPに設定

# 3. 起動
make up

# 4. 確認
# API:        http://localhost:8000/docs
# Dashboard:  http://localhost:8501
# MCP:        http://localhost:8001
```

## 開発の進め方

### Week 1: 基盤構築
- [ ] `docker compose up` で全サービスが起動する
- [ ] `/health` エンドポイントにアクセスできる

### Week 2: API + MQTT 実装
- [ ] `services/api/app/crud.py` の TODO を実装
- [ ] `services/api/app/routers/co2.py` の TODO を実装
- [ ] `services/mqtt-subscriber/app/main.py` の TODO を実装
- [ ] `tests/test_api.py` のテストが通る

### Week 3: Dashboard + MCP + LLM
- [ ] `services/mcp-server/app/tools.py` の TODO を実装
- [ ] `services/dashboard/app/pages/01_realtime.py` を実装
- [ ] `services/dashboard/app/pages/02_chat.py` を実装
- [ ] `tests/test_mcp.py` のテストが通る

### Week 4: セキュリティ評価
- [ ] 4 つの攻撃シナリオを実施し結果を記録
- [ ] CIA 観点での問題と対策をグループで整理し発表

## コマンド一覧

```bash
make up        # 全サービス起動
make down      # 全サービス停止
make logs      # ログ表示
make test      # テスト実行
make clean     # 全削除 (volumes含む)
```

## ディレクトリ構成

```
.
├── docker-compose.yml
├── Makefile
├── .env.example
├── services/
│   ├── api/           # FastAPI (TODO: crud.py, co2.py)
│   ├── mqtt-subscriber/  # MQTT→DB (TODO: main.py)
│   ├── mcp-server/    # MCP Server (TODO: tools.py)
│   ├── dashboard/     # Streamlit (TODO: pages/)
│   ├── ollama/        # LLM
│   └── postgres/      # DB初期化
├── tests/             # 統合テスト (TODO)
└── docs/              # ドキュメントテンプレート
```
