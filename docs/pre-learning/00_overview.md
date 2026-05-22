# 環境測定実験 --- 事前学習資料

## 1. 実験の概要

本実験では、Raspberry Pi（RPi）ネットワークを用いた **CO2 センサデータの可視化 Web アプリケーション** をグループで開発します。
センサデータの取得からクラウド連携・AI 活用までを一貫して体験し、ネットワークを介したデータの取得と可視化を実践してみることを目的としています。

### 基本情報

| 項目 | 内容 |
|------|------|
| 期間 | 4 週間（各回 4 時間、計 16 時間） |
| 受講者 | 学部生 60〜70 名 |
| 開発形態 | グループ開発（5〜6 名 / 班） |
| 使用機材 | Raspberry Pi 4, 3B+／CO2 センサ（SCD41） |
| 備考 | Git、Docker を事前にインストールしておくこと |


## 2. 実験の全体像

![システム概要](../fig/architecture-overview.drawio.svg)

各週でグループが取り組む内容は以下のとおりです。

### 第 1 週：環境構築とネットワーク理解

Raspberry Pi Imager で OS をインストールするところから始め、各グループの RPi を WiFi アクセスポイントとしてセットアップします。hostapd（WiFi AP）・dnsmasq（DHCP）・nftables（NAT/ファイアウォール）の設定内容を理解しながら、ネットワークの基礎を実践的に学びます。その後、グループ WiFi に接続してネットワーク経路を調べ、テンプレートリポジトリをクローンして Docker Compose で全 6 サービスを起動します。最後に MQTT ブローカーから CO2 センサデータが届くことを確認し、この先 3 週間の開発基盤を整えます。

- Raspberry Pi OS のインストールと WiFi AP の構築（hostapd / dnsmasq / nftables）
- グループ WiFi 接続とネットワーク調査（`ping` / `traceroute`）
- テンプレートリポジトリのクローンと `.env` 設定
- Docker Compose による 6 サービスの起動と動作確認
- MQTT ブローカーからのセンサデータ受信確認

### 第 2 週：API + MQTT Subscriber 実装

テンプレートの穴埋めコードを実装し、センサデータが DB に保存され API で取得できるパイプラインを完成させます。

- `crud.py` に DB 操作（CRUD）を実装
- `co2.py` に REST API エンドポイントを実装
- MQTT Subscriber でセンサデータを自動的に DB へ保存
- pytest による E2E テストでデータフロー全体の動作を確認

### 第 3 週：Dashboard + MCP + LLM

Streamlit でリアルタイムダッシュボードを構築し、LLM チャットで CO2 データについて自然言語で質問・回答できるシステムを実装します。

- MCP Server に 4 つのデータ取得ツールを実装
- Streamlit でリアルタイム CO2 グラフを表示
- Ollama（LLM）を使ったチャット画面を実装
- MCP 経由で LLM がデータを参照して回答できることを確認

### 第 4 週：工学倫理 + セキュリティ評価 + 最終発表

まず工学倫理について実際の事例をもとに学び、エンジニアとしての責任とセキュリティ技術の倫理的な使い方を理解します。そのうえで自グループのシステムに対してセキュリティ評価を行い、脆弱性の発見と対策について調査・議論します。最後にグループ発表で 4 週間の成果を共有します。

- 工学倫理：実際の事故・不正事例からエンジニアの責任を学ぶ
- 攻撃シナリオを実施
- 発見した脆弱性に対する対策を検討
- 結果をまとめ、5 分間のグループ発表

## 3. 技術スタック

本実験で扱う主要技術を以下にまとめます。

| 技術 | 役割 | 備考 |
|------|------|------|
| **Docker** | コンテナによる環境統一 | Compose でマルチコンテナ管理 |
| **MQTT** | センサデータの送受信 | 軽量 Pub/Sub プロトコル |
| **FastAPI** | バックエンド API | Python 製、非同期対応 |
| **Streamlit** | フロントエンド（可視化） | Python のみで UI 構築 |
| **Ollama** | ローカル LLM 推論 | GPU 不要で動作可能 |
| **MCP** | LLM とツールの接続 | Model Context Protocol |
| **Git / GitHub** | バージョン管理・チーム開発 | GitHub Flow を採用 |

## 4. 事前学習について

この実験をスムーズに進めるため、以下の事前学習資料を用意しました。
実験開始前に **すべて目を通してください**。

| 番号 | タイトル | 内容 | 関連する週 |
|------|----------|------|-----------|
| [01](01_docker_basics.md) | Docker 入門 | コンテナ・イメージ・Compose の基礎 | 全週 |
| [02](02_git_github.md) | Git / GitHub 入門 | バージョン管理とチーム開発の基本操作 | 全週 |
| [03](03_mqtt_basics.md) | MQTT 入門 | Pub/Sub モデルとブローカの仕組み | Week 1, 2 |
| [04](04_fastapi_basics.md) | FastAPI 入門 | Python Web API フレームワークの基礎 | Week 2 |
| [05](05_llm_mcp_basics.md) | LLM + MCP 入門 | ローカル LLM と MCP の概念 | Week 3 |

## 5. 開発環境の準備

実験初日までに以下をインストールしておいてください。

### 必須ソフトウェア

| ソフトウェア | 入手先 |
|------------|--------|
| Docker Desktop | https://www.docker.com/products/docker-desktop/ |
| Git | https://git-scm.com/downloads |
| Python 3.12 以上 | https://www.python.org/downloads/ |
| VS Code | https://code.visualstudio.com/ |

> **メモリ要件**: 本実験では Ollama（ローカル LLM）を Docker コンテナとして実行します。LLM の推論には **8GB 以上の空きメモリ（RAM）** が必要です。メモリが不足する場合は Docker Desktop の設定でメモリ割り当てを確認してください。

### VS Code 拡張機能と実験資料の閲覧

本実験の資料（ハンドアウト等）は **Markdown (.md) 形式** で配布します。
Markdown はプレーンテキストに見出し・表・画像などの書式を付けられる軽量マークアップ言語です。
VS Code でプレビュー表示すれば、整形された状態で読むことができます。

#### 必要な拡張機能

VS Code を開き、`Ctrl + Shift + X` で拡張機能パネルを表示して、以下を検索・インストールしてください。

| 拡張機能 ID | 用途 |
|------------|------|
| `shd101wyy.markdown-preview-enhanced` | Markdown プレビュー（表・画像・SVG に対応） |

#### プレビューの使い方

`.md` ファイルを開いた状態で以下のキーを押すと、整形されたプレビューが表示されます。

| 操作 | Windows / Linux | macOS |
|------|----------------|-------|
| プレビューを別タブで開く | `Ctrl + Shift + V` | `Cmd + Shift + V` |
| エディタの横に並べて表示 | `Ctrl + K` → `V` | `Cmd + K` → `V` |

## 6. 評価方法

4 週間の実験内容をまとめた **1 本のレポート（PDF）** を提出します。詳細は [README の「実験レポート」](../../README.md#実験レポート) を参照してください。

| 評価観点 | 配点目安 |
|---------|---------|
| 動作確認 | 30% |
| コード品質 | 20% |
| 考察・分析 | 30% |
| レポートの体裁 | 10% |
| 発展的取り組み | 10% |

## 参考リンク

- [Docker 公式ドキュメント](https://docs.docker.com/)
- [FastAPI 公式ドキュメント](https://fastapi.tiangolo.com/)
- [Streamlit 公式ドキュメント](https://docs.streamlit.io/)
- [Eclipse Mosquitto](https://mosquitto.org/)
- [Ollama 公式サイト](https://ollama.com/)
- [Model Context Protocol 仕様](https://modelcontextprotocol.io/)
