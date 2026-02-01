import os
import json
import httpx
from fastapi import FastAPI, HTTPException, Depends, Header
from fastapi.middleware.cors import CORSMiddleware
from redis.asyncio import Redis
from shared.auth import get_current_user
import logging


logger = logging.getLogger("car_cache_service")
logger.setLevel(logging.INFO)
# Voliteľne: pridať handler, ak ešte nie je (CloudWatch si väčšinou automaticky zbiera stdout)
handler = logging.StreamHandler()
formatter = logging.Formatter(
    "%(asctime)s %(levelname)s %(name)s %(message)s"
)
handler.setFormatter(formatter)
logger.addHandler(handler)


# Load configuration from environment
REDIS_HOST = os.getenv("REDIS_HOST", "master.car-cache.pddyvd.euc1.cache.amazonaws.com")
REDIS_PORT = int(os.getenv("REDIS_PORT", "6379"))
CAR_SERVICE_URL = os.getenv("CAR_SERVICE_URL","http://alb-car-service-1101234567.eu-central-1.elb.amazonaws.com:81")  # e.g. http://car-service-alb-...:8000
CACHE_TTL = int(os.getenv("CACHE_TTL", "60"))  # seconds

# Initialize FastAPI and Redis
app = FastAPI(title="CarInsight - Car Cache Service")

redis_client = Redis(
    host=REDIS_HOST,
    port=REDIS_PORT,
    db=0,
    ssl=True,
    ssl_cert_reqs=None,      
    ssl_check_hostname=False 
)

# CORS middleware (adjust origins as needed)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Helper to generate cache key for all cars per user
def _cache_key_all(user_id: str) -> str:
    return f"cars:{user_id}:all"

# Helper to generate cache key for single car
def _cache_key_one(car_id: str) -> str:
    return f"car:{car_id}"


@app.get("/")
def root():
    return {"message": "Car cache service is running"}

@app.get("/cars")
async def get_cars(user_id: str = Depends(get_current_user), authorization: str = Header(None)):
    logger.info(f"GET /cars called by user_id={user_id}")
    logger.debug(f"Authorization header: {authorization}")

    # Generate cache key for all cars of the user
    key = _cache_key_all(user_id)
    logger.info(f"Looking up cache key: {key}")

    # Try Redis cache
    cached = await redis_client.get(key)
    if cached:
        logger.info("Cache hit for key %s", key)
        return json.loads(cached)
    logger.info("Cache miss for key %s, forwarding to CarService", key)

    # Cache miss: forward request to CarService
    headers = {"Authorization": authorization} if authorization else {}
    logger.debug(f"Forwarding headers: {headers}")

    try:
        async with httpx.AsyncClient(timeout=httpx.Timeout(10.0)) as client:
            resp = await client.get(f"{CAR_SERVICE_URL}/cars", headers=headers)
        logger.info("Received response from CarService: status_code=%s", resp.status_code)
    except httpx.TimeoutException as e:
        logger.error("Timeout when calling CarService: %s", e)
        raise HTTPException(status_code=504, detail="Upstream timeout")
    except httpx.RequestError as e:
        logger.error("RequestError when calling CarService: %s", e)
        raise HTTPException(status_code=502, detail="Upstream request error")

    if resp.status_code != 200:
        logger.warning("Upstream returned error %s: %s", resp.status_code, resp.text)
        raise HTTPException(status_code=resp.status_code, detail=resp.text)

    data = resp.json()
    logger.info("Storing response in cache with TTL %s seconds", CACHE_TTL)

    # Store in Redis
    await redis_client.set(key, json.dumps(data), ex=CACHE_TTL)

    return data


@app.get("/cars/{car_id}")
async def get_car(car_id: str, authorization: str = Header(None)):
    key = _cache_key_one(car_id)

    cached = await redis_client.get(key)
    if cached:
        return json.loads(cached)

    # Cache miss: fetch from CarService
    headers = {"Authorization": authorization} if authorization else {}
    async with httpx.AsyncClient() as client:
        resp = await client.get(f"{CAR_SERVICE_URL}/cars/{car_id}", headers=headers)
    if resp.status_code != 200:
        raise HTTPException(status_code=resp.status_code, detail=resp.text)

    data = resp.json()
    await redis_client.set(key, json.dumps(data), ex=CACHE_TTL)

    return data
