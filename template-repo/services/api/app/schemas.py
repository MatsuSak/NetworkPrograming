from datetime import datetime

from pydantic import BaseModel


class CO2ReadingBase(BaseModel):
    co2: float
    temperature: float | None = None
    humidity: float | None = None


class CO2ReadingCreate(CO2ReadingBase):
    timestamp: datetime | None = None


class CO2ReadingResponse(CO2ReadingBase):
    id: int
    timestamp: datetime

    model_config = {"from_attributes": True}


class CO2Stats(BaseModel):
    count: int
    mean: float | None
    stddev: float | None
    min: float | None
    max: float | None
    start: datetime | None
    end: datetime | None
