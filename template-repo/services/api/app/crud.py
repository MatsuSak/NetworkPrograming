"""CRUD operations for CO2 readings.

TODO: 以下の関数を実装してください。
"""

from datetime import datetime

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from .models import CO2Reading
from .schemas import CO2ReadingCreate


async def create_reading(db: AsyncSession, data: CO2ReadingCreate) -> CO2Reading:
    """新しいCO2測定値をDBに保存する。

    TODO: CO2ReadingCreate → CO2Reading に変換し、DBに追加して返す。
    ヒント:
    1. CO2Reading インスタンスを作成
    2. db.add() でセッションに追加
    3. db.commit() でコミット
    4. db.refresh() で最新状態を取得
    """
    # --- ここから実装 ---
    reading = CO2Reading(
        co2=data.co2,
        temperature=data.temperature,
        humidity=data.humidity,
    )
    if data.timestamp:
        reading.timestamp = data.timestamp
    
    db.add(reading)
    await db.commit()
    await db.refresh(reading)
    
    return reading
    # --- ここまで ---


async def get_readings(
    db: AsyncSession,
    *,
    since: datetime | None = None,
    until: datetime | None = None,
    limit: int = 100,
) -> list[CO2Reading]:
    """CO2測定値を時系列で取得する。

    TODO: since/until で時間範囲を絞り、最新 limit 件を返す。
    ヒント:
    1. select(CO2Reading) でクエリ作成
    2. since があれば .where(CO2Reading.timestamp >= since) でフィルタ
    3. until があれば .where(CO2Reading.timestamp <= until) でフィルタ
    4. .order_by(CO2Reading.timestamp.desc()) で新しい順
    5. .limit(limit) で件数制限
    6. db.execute() で実行し .scalars().all() で結果取得
    """
    # --- ここから実装 ---
    stmt = select(CO2Reading)
    
    # 2. since が指定されていれば .where(CO2Reading.timestamp >= since) を追加
    if since:
        stmt = stmt.where(CO2Reading.timestamp >= since)
        
    # 3. until が指定されていれば .where(CO2Reading.timestamp <= until) を追加
    if until:
        stmt = stmt.where(CO2Reading.timestamp <= until)
        
    # 4. .order_by(CO2Reading.timestamp.desc()) で新しい順にソート
    stmt = stmt.order_by(CO2Reading.timestamp.desc())
    
    # 5. .limit(limit) で件数制限
    stmt = stmt.limit(limit)
    
    # 6. await db.execute(stmt) で実行し、.scalars().all() で結果を取得
    result = await db.execute(stmt)
    return list(result.scalars().all())
    # --- ここまで ---


async def get_stats(
    db: AsyncSession,
    *,
    since: datetime | None = None,
    until: datetime | None = None,
) -> dict:
    """CO2測定値の統計情報を取得する。

    TODO: count, mean (avg), stddev, min, max, 期間を計算して返す。
    ヒント:
    - func.count(), func.avg(), func.stddev_pop(), func.min(), func.max() を使う
    - since/until フィルタを適用
    """
    # --- ここから実装 ---
    stmt = select(
        func.count(CO2Reading.id),
        func.avg(CO2Reading.co2),
        func.stddev_pop(CO2Reading.co2),
        func.min(CO2Reading.co2),
        func.max(CO2Reading.co2),
        func.min(CO2Reading.timestamp),
        func.max(CO2Reading.timestamp),
    )
    
    # 2. since / until フィルタを適用
    if since is not None:
        stmt = stmt.where(CO2Reading.timestamp >= since)
        
    if until is not None:
        stmt = stmt.where(CO2Reading.timestamp <= until)
        
    # 3. 結果を dict で返す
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
    # --- ここまで ---
