from pydantic import BaseModel
from typing import Optional
from datetime import date, datetime

class InsightIn(BaseModel):
    car_id: str
    type: str  # napr. "STK", "servis", "olej"
    date: date
    odometer: Optional[int] = None
    expiry_date: Optional[datetime] = None
    station_name: Optional[str] = None
    note: Optional[str] = None
    price: Optional[float] = None
    next_change: Optional[int] = None
    start_date: Optional[datetime] = None
    end_date: Optional[datetime] = None
    country: Optional[str] = None
    service_type: Optional[str] = None
    description: Optional[str] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

class InsightOut(InsightIn):
    insight_id: str
    user_id: str