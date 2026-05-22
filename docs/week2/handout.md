# Week 2: API + MQTT Subscriber 実装

**環境測定実験 (2026)**

---

## 本日の概要

今日はバックエンドのデータパイプラインを実装します。
テンプレートに用意された穴埋め箇所を実装し、**センサ → MQTT → DB → API** のデータフローを完成させることがゴールです。
まず DB 操作 (CRUD) と API エンドポイントを実装してデータの読み書きをできるようにし、次に MQTT Subscriber でセンサデータを自動的に DB に保存する仕組みを作ります。

> **`<AP-P-IP>`** は教員から指示された AP-P の IP アドレスに読み替えてください）。

### 本日の目標

| # | 目標 | 確認方法 |
|---|------|----------|
| 1 | `template-repo/services/api/app/crud.py` の CRUD 操作を実装する | ビルドが通る（動作確認は実験2・4） |
| 2 | `template-repo/services/api/app/routers/co2.py` の API エンドポイントを実装する | Swagger UI で動作確認 |
| 3 | `template-repo/services/mqtt-subscriber/app/main.py` の受信処理を実装する | MQTT メッセージが DB に保存される |
| 4 | E2E データフローが動作する | センサ → MQTT → DB → API の一貫した流れ |

### グループ実験の流れ

1. **実験 1** --- `crud.py` に `create_reading` / `get_readings` / `get_stats` を実装する
2. **実験 2** --- `co2.py` に REST API エンドポイント（POST / GET）を実装し、Swagger UI で確認する
3. **実験 3** --- MQTT Subscriber の `on_message` コールバックを実装し、受信データを DB に保存する
4. **実験 4** --- pytest で E2E テストを実行し、データフロー全体が動作することを確認する

---

## 本日のデータフロー

今日実装する部分を太字で示します。

![Week 2 データフロー](../fig/architecture-week2.drawio.svg)

---

## 基礎知識: CRUD とレイヤ構成

### CRUD とは

データを扱うアプリの基本操作は **C**reate（作成）/ **R**ead（読み取り）/ **U**pdate（更新）/ **D**elete（削除）の4種に集約され、頭文字を取って **CRUD** と呼びます。本プロジェクトのセンサデータは「測定値を保存（Create）」「保存値を取得（Read）」が中心で、`crud.py` の `create_reading`（Create）、`get_readings` / `get_stats`（Read）がこれに対応します。

### なぜ `crud.py` を分けるのか（レイヤ構成）

本 API は責務ごとにファイルを分離しています。

| 層 | ファイル | 責務 |
|---|---|---|
| ルーター | `routers/co2.py` | HTTP リクエスト/レスポンスの受け口（URL・ステータスコード） |
| CRUD（データアクセス層） | `crud.py` | DB への問い合わせ・保存ロジック |
| モデル | `models.py` | DB テーブルの構造（SQLAlchemy ORM） |
| スキーマ | `schemas.py` | 入出力データの検証・整形（Pydantic） |

DB アクセスを `crud.py` に集約することで、ルーターは「どの URL で何を返すか」に専念でき、DB ロジックのテスト（実験4の pytest）も容易になります。

### モデルとスキーマの違い（混同しやすい点）

- **モデル (`CO2Reading`)**: DB のテーブル1行に対応する ORM オブジェクト。`crud.py` が生成・取得する。
- **スキーマ (`CO2ReadingCreate` / `CO2ReadingResponse`)**: API の入出力 JSON の形を定義し、検証する Pydantic クラス。

実験1では「スキーマ（入力）→ モデル（DB保存）→ スキーマ（応答）」という変換を実装します。`create_reading` が `CO2ReadingCreate` を受け取り `CO2Reading` を返すのはこのためです。

---

## 基礎知識: async SQLAlchemy

本プロジェクトの API は非同期 (async) の SQLAlchemy を使用しています。

```python
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

# クエリの実行
stmt = select(CO2Reading).where(CO2Reading.co2 > 400)
result = await db.execute(stmt)
readings = result.scalars().all()

# データの追加
reading = CO2Reading(co2=500.0, temperature=25.0)
db.add(reading)
await db.commit()
await db.refresh(reading)  # DB が生成した id, timestamp を取得
```

> **注意**: MQTT Subscriber は同期 SQLAlchemy を使用しています (paho-mqtt のコールバックスレッドとの整合性のため)。

---

## 実験 1: crud.py の実装 

**対象ファイル**: `services/api/app/crud.py`

### 既存コードの理解

まず関連ファイルを確認しましょう。

**モデル** (`services/api/app/models.py`):

```python
class CO2Reading(Base):
    __tablename__ = "co2_readings"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    timestamp: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(UTC)
    )
    co2: Mapped[float] = mapped_column(Double, nullable=False)
    temperature: Mapped[float | None] = mapped_column(Double, nullable=True)
    humidity: Mapped[float | None] = mapped_column(Double, nullable=True)
```

**スキーマ** (`services/api/app/schemas.py`):

```python
class CO2ReadingBase(BaseModel):
    co2: float
    temperature: float | None = None
    humidity: float | None = None

class CO2ReadingCreate(CO2ReadingBase):
    timestamp: datetime | None = None

class CO2ReadingResponse(CO2ReadingBase):
    id: int
    timestamp: datetime

class CO2Stats(BaseModel):
    count: int
    mean: float | None
    stddev: float | None
    min: float | None
    max: float | None
    start: datetime | None
    end: datetime | None
```

### TODO 1-1: `create_reading` 関数

```python
async def create_reading(db: AsyncSession, data: CO2ReadingCreate) -> CO2Reading:
```

**やるべきこと**:

1. `CO2ReadingCreate` スキーマから `CO2Reading` モデルのインスタンスを作成
2. `db.add()` でセッションに追加
3. `await db.commit()` でコミット
4. `await db.refresh(reading)` で DB が生成した `id` と `timestamp` を取得
5. `reading` を返す

**ヒント**:

```python
reading = CO2Reading(
    co2=data.co2,
    temperature=data.temperature,
    humidity=data.humidity,
)
if data.timestamp:
    reading.timestamp = data.timestamp
```

### TODO 1-2: `get_readings` 関数

```python
async def get_readings(
    db: AsyncSession, *, since=None, until=None, limit=100
) -> list[CO2Reading]:
```

**やるべきこと**:

1. `select(CO2Reading)` でベースクエリを作成
2. `since` が指定されていれば `.where(CO2Reading.timestamp >= since)` を追加
3. `until` が指定されていれば `.where(CO2Reading.timestamp <= until)` を追加
4. `.order_by(CO2Reading.timestamp.desc())` で新しい順にソート
5. `.limit(limit)` で件数制限
6. `await db.execute(stmt)` で実行し、`.scalars().all()` で結果を取得

### TODO 1-3: `get_stats` 関数

```python
async def get_stats(db: AsyncSession, *, since=None, until=None) -> dict:
```

**やるべきこと**:

1. 集計クエリを作成:

   ```python
   stmt = select(
       func.count(CO2Reading.id),
       func.avg(CO2Reading.co2),
       func.stddev_pop(CO2Reading.co2),
       func.min(CO2Reading.co2),
       func.max(CO2Reading.co2),
       func.min(CO2Reading.timestamp),
       func.max(CO2Reading.timestamp),
   )
   ```

2. `since` / `until` フィルタを適用
3. 結果を `dict` で返す:

   ```python
   row = (await db.execute(stmt)).one()
   return {
       "count": row[0],
       "mean": float(row[1]) if row[1] else None,
       "stddev": float(row[2]) if row[2] else None,
       "min": float(row[3]) if row[3] else None,
       "max": float(row[4]) if row[4] else None,
       "start": row[5],
       "end": row[6],
   }
   ```

### 動作確認

まずビルドと起動が通ることを確認します。

```bash
docker compose up -d --build api
docker compose logs -f api
```

- ログに `SyntaxError` / `ImportError` やスタックトレースが出ず、API が起動すれば OK です。
- この時点では **ルーター (`co2.py`) が未実装（実験2）** のため、`http://localhost:8000/docs` や `curl` でエンドポイントを叩くと `NotImplementedError` で **500** になります。これは想定どおりです。
- `crud.py` の実際の動作確認は、**実験2（Swagger UI で POST/GET）** と **実験4（pytest）** で行います。実験1では「ビルドが通り、構文・import 上の誤りが無いこと」までを確認します。

---

## 実験 2: co2.py ルーターの実装 

**対象ファイル**: `services/api/app/routers/co2.py`

### API エンドポイント一覧

実験2で実装する3つのエンドポイントの役割は次のとおりです。

| メソッド | パス | 役割 | 呼び出す CRUD | レスポンス |
|---|---|---|---|---|
| POST | `/co2/` | 測定値を1件**登録**する（Create） | `create_reading` | `CO2ReadingResponse`（201） |
| GET | `/co2/` | 測定値の**一覧**を新しい順に取得する（Read）。`since` / `until` / `limit` で絞り込み | `get_readings` | `list[CO2ReadingResponse]` |
| GET | `/co2/stats` | 期間内の**統計量**（件数・平均・標準偏差・最小・最大・期間）を集計取得する | `get_stats` | `CO2Stats` |


各エンドポイントは「HTTP の受け口」だけを担い、実際の DB 処理は実験1で実装した `crud.py` の関数に委譲します（基礎知識「CRUD とレイヤ構成」参照）。

### TODO 2-1: `POST /co2/`

```python
@router.post("/", response_model=CO2ReadingResponse, status_code=201)
async def post_reading(data: CO2ReadingCreate, db: AsyncSession = Depends(get_db)):
```

**やるべきこと**: `create_reading(db, data)` を呼び出して結果を `return` するだけです。

```python
return await create_reading(db, data)
```

### TODO 2-2: `GET /co2/`

```python
@router.get("/", response_model=list[CO2ReadingResponse])
async def list_readings(since, until, limit, db):
```

> **注意**: 上記は簡略表記です。実際のコード (`co2.py`) にはパラメータに `Query()` や `Depends(get_db)` が付いています。関数シグネチャは変更せず、**本体のみ**を実装してください。

**やるべきこと**: `get_readings` を呼び出して結果を返す。

```python
return await get_readings(db, since=since, until=until, limit=limit)
```

### TODO 2-3: `GET /co2/stats`

```python
@router.get("/stats", response_model=CO2Stats)
async def reading_stats(since, until, db):
```

**やるべきこと**: `get_stats` を呼び出して結果を返す。

### Swagger UI で動作確認

```bash
docker compose up -d --build api
```

ブラウザで `http://localhost:8000/docs` を開き、各エンドポイントを試してください。

1. **POST /co2/**: テストデータを登録

   ```json
   {
     "co2": 450.0,
     "temperature": 24.5,
     "humidity": 50.0
   }
   ```

2. **GET /co2/**: 登録したデータが取得できるか確認
3. **GET /co2/stats**: 統計情報が正しいか確認

### チェックポイント

- [ ] POST /co2/ で 201 が返る
- [ ] GET /co2/ でデータ一覧が返る
- [ ] GET /co2/stats で count, mean, min, max が返る

---

## 基礎知識: paho-mqtt コールバックモデル

### MQTT と pub/sub

MQTT は **ブローカー**を介した軽量な publish/subscribe 型メッセージングです。送信側（**publisher**）が**トピック**にメッセージを発行し、購読側（**subscriber**）が同じトピックを購読して受信します。本システムでは、AP-P のセンサ publisher が `sensor/co2` トピックに JSON を発行し、この MQTT Subscriber が購読して PostgreSQL に保存します。

```
SCD41 → センサ publisher(AP-P) → MQTT ブローカー → 【本 Subscriber】 → PostgreSQL
```

### コールバックモデル

paho-mqtt では、処理を関数として**登録**しておき、イベント発生時にライブラリ側がその関数を呼び出します。

```python
client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
client.on_connect = on_connect   # 接続完了時に呼ばれる
client.on_message = on_message   # メッセージ受信時に呼ばれる
client.connect(BROKER, PORT)
client.loop_forever()            # イベントループ開始 (ブロッキング)
```

`loop_forever()` が通信ループを回し、メッセージが届くたびに `on_message` が**自動で**呼ばれます。

### 実験3で登場する3つの要素

| 要素 | 状態 | 役割 |
|---|---|---|
| `on_connect` | 実装済み | 接続完了時にトピック `sensor/co2` を購読する |
| `on_message` | **実験3で実装（TODO 3-1）** | メッセージ受信ごとに呼ばれる。受信データを取り出し DB へ保存 |
| `save_reading` | 実装済み | `dict` を受け取り SQL で1行 INSERT する |

### 理解しておくこと・使うもの

- `on_message(client, userdata, msg)` の **`msg.payload` は `bytes`**。`msg.payload.decode()` で文字列化し `json.loads()` で `dict` に変換する。
- 変換した `dict` を **`save_reading(payload)`** に渡すだけで DB 保存が完了する（DB 接続・SQL は実装済み）。
- この Subscriber は **同期 SQLAlchemy** を使用（paho のコールバックスレッドで `async` を扱うのは複雑なため。API 側の async とは設計が異なる）。
- 受信 JSON 例: `{"timestamp": "...", "co2": 523.0, "temperature": 25.3, "humidity": 45.2}`

---

## 実験 3: MQTT Subscriber の実装 

**対象ファイル**: `services/mqtt-subscriber/app/main.py`

### 既存コードの理解

`on_connect` は実装済みです。接続時にトピック `sensor/co2` を購読します。

`save_reading` も実装済みです。dict を受け取って SQL で INSERT します。

```python
INSERT_SQL = text("""
    INSERT INTO co2_readings (timestamp, co2, temperature, humidity)
    VALUES (:timestamp, :co2, :temperature, :humidity)
""")
```

### TODO 3-1: `on_message` コールバック

```python
def on_message(client, userdata, msg):
```

**やるべきこと**:

1. `msg.payload` を JSON としてデコード

   ```python
   payload = json.loads(msg.payload.decode())
   ```

2. 必要なフィールドを取り出す (そのまま dict として使用可能)

3. `save_reading(payload)` を呼び出して DB に保存

4. ログ出力

   ```python
   logger.info(f"Saved: CO2={payload['co2']}ppm")
   ```

5. エラーハンドリング

   ```python
   try:
       # ... 上記の処理
   except json.JSONDecodeError:
       logger.error(f"Invalid JSON: {msg.payload}")
   except Exception as e:
       logger.error(f"Error saving reading: {e}")
   ```

### 受信メッセージの例

```json
{
  "timestamp": "2026-06-01T10:00:00+00:00",
  "co2": 523.0,
  "temperature": 25.3,
  "humidity": 45.2
}
```

### 動作確認

```bash
docker compose up -d --build mqtt-subscriber
docker compose logs -f mqtt-subscriber
```

ログに `Saved: CO2=xxx ppm` のようなメッセージが表示されれば成功です。

> **注意**: SCD41 センサは約 30 秒ごとにデータを送信するため、しばらく待ってからログを確認してください。

---

## 実験 4: E2E テストと pytest

### 4-1. データフローの確認

全サービスを再起動して、データが一貫して流れることを確認します。

```bash
docker compose up -d --build
```

以下の流れが動作するはずです。

```
SCD41 --> MQTT Broker --> MQTT Subscriber --> PostgreSQL --> FastAPI API
```

ブラウザで `http://localhost:8000/co2/` にアクセスして、センサからのリアルデータが表示されれば E2E 成功です。

### 4-2. テストの実装と実行

**対象ファイル**: `tests/test_api.py`

テストで使用する `client` フィクスチャは `tests/conftest.py` で定義されています。`httpx.Client(base_url="http://localhost:8000")` を返すので、テスト内では相対パス (`/co2/`) でリクエストできます。

テストファイルには 4 つの TODO があります。以下の要領で実装してください。

**`test_post_reading`**:

```python
def test_post_reading(self, client):
    resp = client.post("/co2/", json={"co2": 500.0, "temperature": 25.0, "humidity": 50.0})
    assert resp.status_code == 201
    data = resp.json()
    assert "id" in data
    assert data["co2"] == 500.0
```

**`test_get_readings`**:

```python
def test_get_readings(self, client):
    # まず 1 件登録
    client.post("/co2/", json={"co2": 400.0})
    resp = client.get("/co2/")
    assert resp.status_code == 200
    assert isinstance(resp.json(), list)
    assert len(resp.json()) >= 1
```

**`test_get_readings_with_limit`** と **`test_get_stats`** は、上記2つのパターンを応用して**各自で実装する課題**です（コード例は示しません）。

いずれも `tests/test_api.py` の `TestCO2Endpoints` クラス内のメソッドで、**関数シグネチャは変更せず、`# --- ここから実装 ---` 〜 `# --- ここまで ---` の本体のみ**を実装します（`pytest.skip(...)` を消して書く）。テスト関数は**値を返しません**（`return` 不要）。`assert` で条件を検証し、いずれかが偽なら pytest がそのテストを FAILED とします。

- **`test_get_readings_with_limit(self, client: httpx.Client)`**
  - 引数: `client` — `conftest.py` のフィクスチャ（`base_url` 設定済み `httpx.Client`）。相対パスでリクエスト可
  - 戻り値: なし（`assert` のみで検証）
  - 対象エンドポイント: `GET /co2/?limit=N` → `200` / `list[CO2ReadingResponse]`（実験2「API エンドポイント一覧」参照）
  - 検証手順:
    1. 複数件（例: 3 件以上）を `POST /co2/` で登録する
    2. `client.get("/co2/", params={"limit": N})`（`N` は登録件数より小さい値）でリクエストする
    3. `status_code == 200` を確認する
    4. レスポンス（リスト）の件数が **`N` 以下**であること（`limit` による件数制限が効くこと）を確認する
- **`test_get_stats(self, client: httpx.Client)`**
  - 引数: `client` — `conftest.py` のフィクスチャ（`base_url` 設定済み `httpx.Client`）
  - 戻り値: なし（`assert` のみで検証）
  - 対象エンドポイント: `GET /co2/stats` → `200` / `CO2Stats`（`count` / `mean` / `stddev` / `min` / `max` / `start` / `end`）
  - 検証手順:
    1. 数件を `POST /co2/` で登録する
    2. `client.get("/co2/stats")` でリクエストする
    3. `status_code == 200` を確認する
    4. レスポンスに `count` / `mean` / `min` / `max` が含まれることを確認する
    5. `count` が登録件数以上であり、`mean` / `min` / `max` が登録した値の範囲として妥当であることを確認する

### テスト実行

テストは **`template-repo/` 直下**で実行します。先に `docker compose up -d` でスタックを起動し、API が立ち上がるまで少し待ってから実行してください。Windows の場合は **PowerShell**（Windows Terminal）、macOS / Linux の場合はターミナルを使ってください。

```bash
# Windows (PowerShell)
docker run --rm --network container:api -v "${PWD}/tests:/app/tests" -w /app python:3.12-slim sh -c "pip install -q pytest httpx && pytest -v tests/"

# macOS / Linux
docker run --rm --network container:api -v "$(pwd)/tests:/app/tests" -w /app python:3.12-slim sh -c "pip install -q pytest httpx && pytest -v tests/"
```

> `make` が使える環境（macOS / Linux / WSL）では `make test` でも同じテストを実行できます。

### 期待される出力

正しく実装できていれば、`test_api.py` の **5 件が `PASSED`**、`test_mcp.py` の **3 件が `SKIPPED`** になります（`test_mcp.py` は **week3（MCP）用**でまだ未実装のため。week2 ではスキップが正常です）。

```
tests/test_api.py::TestHealth::test_health_endpoint PASSED
tests/test_api.py::TestCO2Endpoints::test_post_reading PASSED
tests/test_api.py::TestCO2Endpoints::test_get_readings PASSED
tests/test_api.py::TestCO2Endpoints::test_get_readings_with_limit PASSED
tests/test_api.py::TestCO2Endpoints::test_get_stats PASSED
tests/test_mcp.py::TestMCPDependencies::test_get_co2_endpoint SKIPPED
tests/test_mcp.py::TestMCPDependencies::test_get_co2_stats_endpoint SKIPPED
tests/test_mcp.py::TestMCPDependencies::test_get_co2_with_limit SKIPPED

========== 5 passed, 3 skipped ==========
```

| テスト | 期待 | 確認している内容 |
|---|---|---|
| `test_health_endpoint` | `PASSED` | `/health` が 200 / `{"status":"ok"}`（実装済み） |
| `test_post_reading` | `PASSED` | `POST /co2/` が 201、`id`・`co2` を返す |
| `test_get_readings` | `PASSED` | `GET /co2/` が 200、リストを返す |
| `test_get_readings_with_limit` | `PASSED` | `limit` で件数制限が効く |
| `test_get_stats` | `PASSED` | `GET /co2/stats` が 200、`count`/`mean`/`min`/`max` を返す |
| `test_mcp.py`（3 件） | `SKIPPED` | week3（MCP）用。week2 ではスキップが正常 |

`SKIPPED` は失敗ではありません。`FAILED` が出た場合のみ、テスト名から実装箇所を特定して修正してください（例: `test_post_reading` が `FAILED` → `crud.py` の `create_reading` または `co2.py` の `POST /co2/`）。

### チェックポイント

- [ ] pytest で test_api.py の 5 件が PASSED（test_mcp.py の 3 件は week3 用で SKIPPED が正常）
- [ ] API Swagger で POST / GET / stats が動作
- [ ] MQTT Subscriber のログに `Saved` が出力される
- [ ] GET /co2/ でセンサからのリアルデータが取得できる

---

## 成果物（最終レポートに記載）

以下の実験結果は最終レポートの **第 5 章 5-2（実験結果）** に、**考察（必須）** は **第 6 章 6-2** に記載してください。
レポートの提出要項・締切は [README.md の「実験レポート」](../../README.md#実験レポート) を参照してください。

> **重要**: 実験中にスクリーンショットやコマンド出力をこまめに保存しておくこと。

| # | 内容 | 記載方法 |
|---|------|---------|
| 1 | pytest で `test_api.py` の5件が `PASSED`（`test_mcp.py` の3件は `SKIPPED`）の画面。`5 passed, 3 skipped` のサマリ行が見えること | スクリーンショットを貼付 |
| 2 | Swagger UI で `POST /co2/` が成功している画面（リクエストとレスポンスの両方が見えること） | スクリーンショットを貼付 |
| 3 | `GET /co2/` でセンサデータ一覧が返っている画面 | スクリーンショットを貼付 |
| 4 | 実装したコード: `crud.py`, `co2.py`, `mqtt-subscriber/main.py` の変更箇所 | 等幅フォントでコードを掲載 |

**考察（必須）**:

1. MQTT Subscriber がセンサデータを受信してから DB に保存されるまでのデータフローを、コンポーネント名とプロトコルを用いて説明せよ
2. 非同期処理 (`async/await`) を API に採用する利点を、本システムの特性に即して説明せよ

---

## よくあるエラーと対処法

| エラー | 原因 | 対処 |
|--------|------|------|
| `NotImplementedError` | TODO が未実装 | `raise NotImplementedError(...)` の行を削除して実装 |
| `sqlalchemy.exc.OperationalError` | DB 接続失敗 | `docker compose ps` で postgres が healthy か確認 |
| `paho.mqtt.client.ConnectError` | MQTT ブローカー接続失敗 | `ping <AP-P-IP>` で疎通確認 |
| `422 Unprocessable Entity` | リクエストの JSON 形式が不正 | スキーマ (`schemas.py`) を確認 |
| `json.JSONDecodeError` | MQTT メッセージが JSON でない | `msg.payload.decode()` の内容をログで確認 |

---

## 来週の予告

**Week 3: Dashboard + MCP + LLM**

今週実装した API の上に、ダッシュボード (Streamlit) と LLM チャット機能を構築します。

- `services/mcp-server/app/tools.py` -- MCP ツールの実装
- `services/dashboard/app/pages/01_realtime.py` -- リアルタイムグラフ
- `services/dashboard/app/pages/02_chat.py` -- LLM チャット

> **予習**: Streamlit の基本 (`st.plotly_chart`, `st.chat_input`) と httpx の使い方を確認しておくとスムーズです。

---

## 参考資料

- [SQLAlchemy Async Session](https://docs.sqlalchemy.org/en/20/orm/extensions/asyncio.html)
- [FastAPI Dependency Injection](https://fastapi.tiangolo.com/ja/tutorial/dependencies/)
- [paho-mqtt Callbacks](https://eclipse.dev/paho/files/paho.mqtt.python/html/client.html)
- [pytest 公式ドキュメント](https://docs.pytest.org/)
