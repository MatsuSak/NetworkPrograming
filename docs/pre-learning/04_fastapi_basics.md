# FastAPI 入門

## 1. FastAPI とは

**FastAPI** は Python 製の Web API フレームワークです。
型ヒントを活用した自動バリデーション・自動ドキュメント生成が特徴で、非同期処理にも対応しています。

本演習では、MQTT で受信した CO2 センサデータを保存・提供する REST API を FastAPI で構築します。

### 特徴

- **高速**: ASGI ベースで非同期 I/O に対応
- **型安全**: Python の型ヒントと Pydantic によるバリデーション
- **自動ドキュメント**: OpenAPI（Swagger UI / ReDoc）を自動生成
- **簡潔**: 少ないコードで API を実装可能

## 2. ASGI とは

**ASGI（Asynchronous Server Gateway Interface）** は Python の非同期 Web サーバインタフェースです。
従来の WSGI（Flask/Django で使用）は同期処理のみでしたが、ASGI は非同期処理を扱えます。

![WSGI vs ASGI](../fig/concepts-async.drawio.svg)

FastAPI は ASGI サーバ **Uvicorn** 上で動作します。

```bash
# Uvicorn で FastAPI アプリを起動
uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```

## 3. 最初の API

```python
# main.py
from fastapi import FastAPI

app = FastAPI()

@app.get("/")
async def root():
    return {"message": "環境測定実験 API"}

@app.get("/health")
async def health_check():
    return {"status": "ok"}
```

起動後、ブラウザで以下の URL にアクセスできます。

- `http://localhost:8000/` --- API レスポンス
- `http://localhost:8000/docs` --- Swagger UI（対話的ドキュメント）
- `http://localhost:8000/redoc` --- ReDoc（読みやすいドキュメント）

## 4. パスオペレーション

HTTP メソッドに対応するデコレータで API エンドポイントを定義します。

```python
from fastapi import FastAPI

app = FastAPI()

# GET: データの取得
@app.get("/sensors")
async def list_sensors():
    return [{"id": "room101"}, {"id": "room102"}]

# GET: パスパラメータ
@app.get("/sensors/{room_id}")
async def get_sensor(room_id: str):
    return {"room_id": room_id, "co2": 650}

# GET: クエリパラメータ
@app.get("/sensors/{room_id}/history")
async def get_history(room_id: str, limit: int = 100):
    return {"room_id": room_id, "limit": limit, "data": []}

# POST: データの作成
@app.post("/sensors/{room_id}/data")
async def post_data(room_id: str, co2: float):
    return {"room_id": room_id, "co2": co2, "saved": True}
```

## 5. Pydantic モデル

**Pydantic** はデータのバリデーションとシリアライズを行うライブラリです。
FastAPI ではリクエストボディやレスポンスの型定義に使います。

```python
from datetime import datetime
from pydantic import BaseModel, Field

class SensorData(BaseModel):
    room_id: str = Field(..., example="room101")
    co2: float = Field(..., ge=0, le=5000, description="CO2濃度 (ppm)")
    temperature: float | None = Field(None, description="気温 (℃)")
    timestamp: datetime = Field(default_factory=datetime.now)

class SensorResponse(BaseModel):
    status: str
    data: SensorData
```

```python
from fastapi import FastAPI

app = FastAPI()

@app.post("/data", response_model=SensorResponse)
async def receive_data(sensor_data: SensorData):
    # sensor_data は自動的にバリデーションされる
    # 不正な値（例: co2 = -100）は 422 エラーになる
    return SensorResponse(status="ok", data=sensor_data)
```

### バリデーションエラーの例

```bash
curl -X POST http://localhost:8000/data \
  -H "Content-Type: application/json" \
  -d '{"room_id": "room101", "co2": -100}'
```

```json
{
  "detail": [
    {
      "loc": ["body", "co2"],
      "msg": "Input should be greater than or equal to 0",
      "type": "greater_than_equal"
    }
  ]
}
```

## 6. async/await（非同期処理）

FastAPI は非同期関数をネイティブにサポートしています。
I/O 待ちが発生する処理（DB アクセス、外部 API 呼び出し等）で特に有効です。

```python
import httpx
from fastapi import FastAPI

app = FastAPI()

@app.get("/external")
async def call_external_api():
    # async/await で非同期 HTTP リクエスト
    async with httpx.AsyncClient() as client:
        response = await client.get("https://api.example.com/data")
    return response.json()
```

### 同期関数と非同期関数の使い分け

```python
# 非同期関数: I/O 処理がある場合
@app.get("/async-example")
async def async_endpoint():
    data = await fetch_from_database()
    return data

# 同期関数: CPU バウンドな処理の場合（FastAPI が自動でスレッドプールに委譲）
@app.get("/sync-example")
def sync_endpoint():
    result = heavy_computation()
    return result
```

## 7. 依存性注入（Dependency Injection）

FastAPI の **Depends** を使うと、共通処理を関数として切り出し、再利用できます。

```python
from fastapi import Depends, FastAPI, Header, HTTPException

app = FastAPI()

# DB セッションを提供する依存関数
async def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# API キーを検証する依存関数
async def verify_api_key(x_api_key: str = Header()):
    if x_api_key != "secret-key":
        raise HTTPException(status_code=401, detail="Invalid API key")

@app.get("/data")
async def get_data(db=Depends(get_db), _=Depends(verify_api_key)):
    # db と API キー検証が自動的に注入される
    return db.query(SensorData).all()
```

## 8. 本演習での API 設計

```python
from fastapi import APIRouter

router = APIRouter(prefix="/co2", tags=["co2"])

# センサデータの一覧取得
@router.get("/")
async def list_readings(limit: int = 100):
    ...

# センサデータの登録（MQTT Subscriber 経由で DB に保存されたデータ）
@router.post("/", status_code=201)
async def post_reading(data: CO2ReadingCreate):
    ...

# 統計情報の取得
@router.get("/stats")
async def reading_stats():
    ...
```

## 参考リンク

- [FastAPI 公式ドキュメント](https://fastapi.tiangolo.com/)
- [FastAPI チュートリアル（日本語）](https://fastapi.tiangolo.com/ja/tutorial/)
- [Pydantic 公式ドキュメント](https://docs.pydantic.dev/)
- [Uvicorn 公式](https://www.uvicorn.org/)
- [OpenAPI 仕様](https://www.openapis.org/)
