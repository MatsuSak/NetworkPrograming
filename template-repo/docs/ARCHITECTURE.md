# アーキテクチャドキュメント

## システム構成図

<!-- 図は実験資料 (docs/fig/) を参照してください -->

## サービス一覧

| サービス | ポート | 役割 |
|----------|--------|------|
| postgres | 5432 | _____(TODO: 記入)_____ |
| api | 8000 | _____(TODO: 記入)_____ |
| mqtt-subscriber | — | _____(TODO: 記入)_____ |
| mcp-server | 8001 | _____(TODO: 記入)_____ |
| dashboard | 8501 | _____(TODO: 記入)_____ |
| ollama | 11434 | _____(TODO: 記入)_____ |

## データフロー

1. SCD41センサが _____(TODO)_____ 秒ごとにCO2を測定
2. MQTT Publisher が `_____(TODO: トピック名)_____` トピックにJSON送信
3. MQTT Subscriber がメッセージを受信し _____(TODO)_____ に保存
4. FastAPI が _____(TODO)_____ エンドポイントでデータを提供
5. Dashboard が _____(TODO)_____ を使ってグラフ表示

## 使用技術

| カテゴリ | 技術 | 選定理由 |
|----------|------|----------|
| API Framework | FastAPI | _____(TODO: 記入)_____ |
| Database | PostgreSQL | _____(TODO: 記入)_____ |
| Message Broker | Mosquitto (MQTT) | _____(TODO: 記入)_____ |
| Dashboard | Streamlit | _____(TODO: 記入)_____ |
| LLM | Ollama | _____(TODO: 記入)_____ |
| AI連携 | MCP | _____(TODO: 記入)_____ |

## ネットワーク構成

<!-- 図は実験資料 (docs/fig/) を参照してください -->

- AP-P のサブネット: _____(TODO)_____
- AP-CN のサブネット: _____(TODO)_____
- NAPT の方向: _____(TODO)_____
