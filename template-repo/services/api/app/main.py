from fastapi import FastAPI

from .routers.co2 import router as co2_router



app = FastAPI(
    title="CO2 Sensor API",
    description="環境測定演習 - CO2センサデータAPI",
    version="1.0.0",
)

app.include_router(co2_router)


@app.get("/health")
async def health():
    return {"status": "ok"}
