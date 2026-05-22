# Docker 入門

## 1. コンテナとは何か

**コンテナ** とは、アプリケーションとその実行環境（ライブラリ・設定ファイル等）をひとまとめにパッケージングする技術です。
仮想マシン（VM）と異なり、ホスト OS のカーネルを共有するため軽量・高速に動作します。

![Docker コンテナアーキテクチャ](../fig/concepts-docker.drawio.svg)

### コンテナの利点

- **環境の再現性**: 「自分の PC では動くのに...」がなくなる
- **分離性**: コンテナ間は互いに独立している
- **可搬性**: 同じイメージをどの環境でも実行できる

## 2. イメージとコンテナの関係

| 用語 | 説明 | たとえ |
|------|------|--------|
| **イメージ** | コンテナの設計図（テンプレート） | クラスの定義 |
| **コンテナ** | イメージから生成された実行中のインスタンス | クラスのインスタンス |

```bash
# イメージの一覧を確認
docker images

# コンテナの一覧を確認（実行中のもの）
docker ps

# 停止中のコンテナも含めて一覧
docker ps -a
```

## 3. Dockerfile

`Dockerfile` はイメージのビルド手順を記述するファイルです。
FastAPI サーバの Dockerfile を簡略化した例で説明します。

```dockerfile
# ベースイメージの指定
FROM python:3.12-slim

# 作業ディレクトリの設定
WORKDIR /app

# 依存パッケージ定義ファイルをコピー
COPY requirements.txt .

# パッケージのインストール
RUN pip install --no-cache-dir -r requirements.txt

# アプリケーションコードをコピー
COPY app/ ./app/

# コンテナ起動時に実行するコマンド
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

### よく使う命令

| 命令 | 説明 |
|------|------|
| `FROM` | ベースイメージを指定する |
| `WORKDIR` | 作業ディレクトリを設定する |
| `COPY` | ホストからコンテナにファイルをコピーする |
| `RUN` | ビルド時にコマンドを実行する |
| `CMD` | コンテナ起動時のデフォルトコマンドを指定する |
| `EXPOSE` | 使用するポート番号をドキュメントとして記載する |

```bash
# イメージをビルド
docker build -t my-fastapi-app .

# コンテナを起動
docker run -p 8000:8000 my-fastapi-app
```

## 4. Docker Compose

複数のコンテナをまとめて管理するためのツールが **Docker Compose** です。
本演習では MQTT ブローカ・FastAPI・Streamlit などを同時に立ち上げます。

```yaml
# docker-compose.yml（本演習での構成の一部を抜粋）
services:
  postgres:
    image: postgres:16-alpine
    ports:
      - "5432:5432"

  api:
    build: ./services/api
    ports:
      - "8000:8000"
    depends_on:
      - postgres

  dashboard:
    build: ./services/dashboard
    ports:
      - "8501:8501"
    depends_on:
      - api
```

```bash
# 全サービスをバックグラウンドで起動
docker compose up -d

# ログを確認
docker compose logs -f api

# 全サービスを停止・削除
docker compose down
```

## 5. Volume（データの永続化）

コンテナを削除するとコンテナ内のデータは失われます。
**Volume** を使うことで、データをホスト側に永続化できます。

```yaml
services:
  db:
    image: postgres:16-alpine
    volumes:
      - db-data:/var/lib/postgresql/data  # 名前付き Volume

volumes:
  db-data:  # Volume の定義
```

## 6. Network（コンテナ間通信）

Docker Compose で定義されたサービスは、同一のネットワーク内に配置されます。
**サービス名がそのままホスト名** として使えるのが重要なポイントです。

```python
# Docker ネットワーク内でサービス名をホスト名として使う例
import httpx

resp = httpx.get("http://api:8000/co2/")  # サービス名で接続できる
```

## 7. よく使うコマンドまとめ

```bash
# コンテナ内でシェルを起動（デバッグ用）
docker compose exec api bash

# 特定サービスだけ再ビルド
docker compose build api

# 未使用のリソースを一括削除
docker system prune
```

## 参考リンク

- [Docker 公式ドキュメント](https://docs.docker.com/)
- [Dockerfile リファレンス](https://docs.docker.com/reference/dockerfile/)
- [Docker Compose リファレンス](https://docs.docker.com/compose/compose-file/)
- [Docker 入門（日本語）](https://docs.docker.jp/)
