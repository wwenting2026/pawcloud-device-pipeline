import sqlite3
from datetime import datetime
from fastapi import FastAPI
from pydantic import BaseModel, Field, field_validator

DB = "data/device_data.db"
app = FastAPI()

ANOMALY_TYPES = {"low_food", "low_water", "low_activity"}

class DeviceReading(BaseModel):
    device_id: str
    pet_type: str
    timestamp: str
    food_intake: float = Field(ge=0)
    water_count: float = Field(ge=0)
    weight: float = Field(gt=0)
    activity_level: float = Field(ge=0)
    is_anomaly: int = Field(ge=0, le=1)
    anomaly_type: str | None = None

    @field_validator("pet_type")
    @classmethod
    def pet_ok(cls, v):
        if v not in ("cat", "dog"):
            raise ValueError("pet_type 只能是 cat 或 dog")
        return v

    @field_validator("timestamp")
    @classmethod
    def ts_ok(cls, v):
        datetime.fromisoformat(v)  # 不是合法 ISO 时间就直接 422
        return v

    @field_validator("anomaly_type")
    @classmethod
    def at_ok(cls, v, info):
        if info.data.get("is_anomaly") == 1 and v not in ANOMALY_TYPES:
            raise ValueError("is_anomaly=1 时 anomaly_type 必须是 low_food/low_water/low_activity")
        return v

INSERT_SQL = """INSERT INTO device_data
(device_id, pet_type, timestamp, food_intake, water_count,
 weight, activity_level, is_anomaly, anomaly_type)
VALUES (?,?,?,?,?,?,?,?,?)"""

@app.post("/device-data")
def add_reading(r: DeviceReading):
    conn = sqlite3.connect(DB)
    try:
        conn.execute(INSERT_SQL, tuple(r.model_dump().values()))
        conn.commit()
    finally:
        conn.close()
    return {"ok": True, "inserted": r.model_dump()}