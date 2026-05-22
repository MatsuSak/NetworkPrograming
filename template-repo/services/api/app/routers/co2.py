"""CO2 readings API router.

TODO: 各エンドポイントのレスポンスを実装してください。
"""

from datetime import datetime

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from ..crud import create_reading, get_readings, get_stats
from ..database import get_db
from ..schemas import CO2ReadingCreate, CO2ReadingResponse, CO2Stats

router = APIRouter(prefix="/co2", tags=["CO2"])


@router.post("/", response_model=CO2ReadingResponse, status_code=201)
async def post_reading(
    data: CO2ReadingCreate,
    db: AsyncSession = Depends(get_db),
):
    """新しいCO2測定値を登録する。

    TODO: create_reading を呼び出して結果を返す。
    """
    # --- ここから実装 ---
    raise NotImplementedError("POST /co2/ を実装してください（実装の際，この行は削除してください）")
    # --- ここまで ---


@router.get("/", response_model=list[CO2ReadingResponse])
async def list_readings(
    since: datetime | None = Query(None, description="開始日時 (ISO 8601)"),
    until: datetime | None = Query(None, description="終了日時 (ISO 8601)"),
    limit: int = Query(100, ge=1, le=1000),
    db: AsyncSession = Depends(get_db),
):
    """CO2測定値を取得する（新しい順）。

    TODO: get_readings を呼び出して結果を返す。
    """
    # --- ここから実装 ---
    raise NotImplementedError("GET /co2/ を実装してください（実装の際，この行は削除してください）")
    # --- ここまで ---


@router.get("/stats", response_model=CO2Stats)
async def reading_stats(
    since: datetime | None = Query(None),
    until: datetime | None = Query(None),
    db: AsyncSession = Depends(get_db),
):
    """CO2測定値の統計情報を取得する。

    TODO: get_stats を呼び出して結果を返す。
    """
    # --- ここから実装 ---
    raise NotImplementedError("GET /co2/stats を実装してください（実装の際，この行は削除してください）")
    # --- ここまで ---
