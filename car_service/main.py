import os
import json
from fastapi import FastAPI, HTTPException, UploadFile, File, Depends, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.openapi.utils import get_openapi
from typing import List
from dotenv import load_dotenv
from redis.asyncio import Redis

from models import CarIn, CarOut
from dynamodb import (
    create_car, get_all_cars, get_car,
    update_car, delete_car_and_image, update_car_image, update_car_has_image, remove_car_image
)
from s3 import upload_car_image
from shared.auth import get_current_user

load_dotenv()

# Initialize Redis client for cache invalidation
REDIS_HOST = os.getenv("REDIS_HOST","master.insight-cache.pddyvd.euc1.cache.amazonaws.com")
REDIS_PORT = int(os.getenv("REDIS_PORT", "6379"))
redis_client = Redis(host=REDIS_HOST, port=REDIS_PORT, db=0, decode_responses=True)


app = FastAPI(title="CarInsight - Car Service")

# CORS pre frontend (uprav podľa potreby)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 📌 Swagger/OpenAPI - pridanie Auth tlačidla
def custom_openapi():
    if app.openapi_schema:
        return app.openapi_schema
    openapi_schema = get_openapi(
        title="CarInsight - Car Service",
        version="0.1.0",
        description="API for managing car data with Cognito auth",
        routes=app.routes,
    )
    openapi_schema["components"]["securitySchemes"] = {
        "HTTPBearer": {
            "type": "http",
            "scheme": "bearer"
        }
    }
    openapi_schema["security"] = [{"HTTPBearer": []}]
    app.openapi_schema = openapi_schema
    return app.openapi_schema

app.openapi = custom_openapi

# Cache key helpers
def _cache_key_all(user_id: str) -> str:
    return f"cars:{user_id}:all"

def _cache_key_one(car_id: str) -> str:
    return f"car:{car_id}"

@app.get("/")
def root():
    return {"message": "Car service is running"}


@app.post("/cars", response_model=CarOut)
def create(car: CarIn, user_id: str = Depends(get_current_user)):
    # invalidate cache
    redis_client.delete(_cache_key_all(user_id))
    return create_car(user_id, car)


@app.get("/cars", response_model=List[CarOut])
def get(user_id: str = Depends(get_current_user)):
    return get_all_cars(user_id)


@app.get("/cars/{car_id}", response_model=CarOut)
def get_one(car_id: str):
    car = get_car(car_id)
    if not car:
        raise HTTPException(status_code=404, detail="Car not found")
    return car


@app.put("/cars/{car_id}", response_model=CarOut)
def update(car_id: str, car: CarIn, user_id: str = Depends(get_current_user)):
    # Zabezpečujeme, že budú posielané všetky údaje z CarIn
    updated = update_car(car_id, **car.dict(exclude_unset=True))
    if not updated:
        raise HTTPException(status_code=404, detail="Car not found")

    # invalidate both specific and list caches
    redis_client.delete(_cache_key_one(car_id))
    redis_client.delete(_cache_key_all(user_id))
    return updated


@app.delete("/cars/{car_id}")
def delete(car_id: str, user_id: str = Depends(get_current_user)):
    success = delete_car_and_image(car_id)
    if not success:
        raise HTTPException(status_code=404, detail="Car not found")
    
    redis_client.delete(_cache_key_one(car_id))
    redis_client.delete(_cache_key_all(user_id))
    return {"message": f"Car {car_id} and image (if present) deleted"}


@app.post("/cars/image/{car_id}")
def upload(car_id: str, file: UploadFile = File(...), user_id: str = Depends(get_current_user)):
    # Overenie, či auto existuje
    car = get_car(car_id)
    if not car:
        raise HTTPException(status_code=404, detail="Car not found")

    # Nahranie obrázka na S3
    url = upload_car_image(car_id, file)
    if not url:
        raise HTTPException(status_code=500, detail="Upload to S3 failed")

    # Uloženie URL obrázka do databázy
    updated = update_car_image(car_id, url)
    if not updated:
        raise HTTPException(status_code=500, detail="Failed to save image URL")

    # Nastavenie hodnoty 'has_image' na True po úspešnom nahratí obrázka
    update_car_has_image(car_id, True)

    # invalidate caches
    redis_client.delete(_cache_key_one(car_id))
    redis_client.delete(_cache_key_all(user_id))

    return {"image_url": url}


@app.delete("/cars/image/{car_id}")
def delete_image(car_id: str, user_id: str = Depends(get_current_user)):
    # Overenie, či auto existuje
    car = get_car(car_id)
    if not car:
        raise HTTPException(status_code=404, detail="Car not found")

    # Získanie URL obrázka z databázy
    image_url = car.get("image_url")
    if not image_url:
        raise HTTPException(status_code=400, detail="No image to delete")

    # Volanie funkcie na vymazanie obrázka zo S3 a databázy
    remove_car_image(car_id, image_url)

    # invalidate caches
    redis_client.delete(_cache_key_one(car_id))
    redis_client.delete(_cache_key_all(user_id))

    return {"message": f"Image for car {car_id} deleted successfully"}