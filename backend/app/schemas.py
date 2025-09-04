from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime


class ReferenceIn(BaseModel):
    sensor_name: str = Field(..., min_length=1, max_length=100)
    value: float
    unit: Optional[str] = None
    valid_from: Optional[datetime] = None
    valid_to: Optional[datetime] = None 
    created_by: Optional[str] = None
    comment: Optional[str] = None

class ReferenceOut(BaseModel):
    id: int
    sensor_name: str
    value: float
    unit: Optional[str]
    valid_from: datetime
    valid_to: Optional[datetime]
    created_by: Optional[str]
    created_at: datetime
    comment: Optional[str]

class Anomaly(BaseModel):
    sensor_name: str
    measured_at: datetime
    measured_value: float
    deviation_percent: Optional[float] = None
    status: Optional[str] = None

class AnomalyLog(BaseModel):
    id: int
    sensor_name: str
    measured_at: datetime
    measured_value: float
    deviation_flag: bool


class SensorDataIn(BaseModel):
    sensor_name: str
    measured_value: float
    unit: Optional[str] = None
    measured_at: Optional[datetime] = None
