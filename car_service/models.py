from pydantic import BaseModel
from typing import Optional

class CarIn(BaseModel):
    vin: Optional[str] = None
    make: Optional[str] = None
    model: Optional[str] = None
    year: Optional[int] = None
    fuel_type: Optional[str] = None
    transmission: Optional[str] = None
    engine: Optional[str] = None
    max_power_kw: Optional[int] = None
    odometer: Optional[int] = None
    has_image: Optional[bool] = False
    car_type: Optional[str] = None
    license_plate: Optional[str] = None

class CarOut(CarIn):
    car_id: str
    user_id: str
    image_url: Optional[str] = None
