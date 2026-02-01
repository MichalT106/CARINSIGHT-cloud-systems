import os
import json
import httpx
from fastapi import FastAPI, HTTPException, Depends, Header
from fastapi.middleware.cors import CORSMiddleware
from redis.asyncio import Redis
from shared.auth import get_current_user
import logging

# Logger setup
logger = logging.getLogger("insight_cache_service")
logger.setLevel(logging.INFO)
handler = logging.StreamHandler()
formatter = logging.Formatter("%(asctime)s %(levelname)s %(name)s %(message)s")
handler.setFormatter(formatter)
logger.addHandler(handler)

# Load configuration from environment
REDIS_HOST = os.getenv("REDIS_HOST", "master.insight-cache.pddyvd.euc1.cache.amazonaws.com")
REDIS_PORT = int(os.getenv("REDIS_PORT", "6379"))
INSIGHT_SERVICE_URL = os.getenv("INSIGHT_SERVICE_URL", "http://alb-insight-service-1044839188.eu-central-1.elb.amazonaws.com:81")
CACHE_TTL = int(os.getenv("CACHE_TTL", "60"))  # seconds

# Initialize FastAPI and Redis
app = FastAPI(title="CarInsight - Insight Cache Service")

redis_client = Redis(
    host=REDIS_HOST,
    port=REDIS_PORT,
    db=0,
    ssl=True,
    ssl_cert_reqs=None,
    ssl_check_hostname=False
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Helper to generate cache keys
def _cache_key_all(car_id: str) -> str:
    return f"insights:{car_id}:all"

def _cache_key_one(insight_id: str) -> str:
    return f"insight:{insight_id}"

def _cache_key_upcoming(car_id: str) -> str:
    return f"insights:{car_id}:upcoming"

@app.get("/")
def root():
    return {"message": "Insight cache service is running"}

@app.get("/insights/{car_id}")
async def get_insights(car_id: str, user_id: str = Depends(get_current_user), authorization: str = Header(None)):
    key = _cache_key_all(car_id)
    cached = await redis_client.get(key)
    if cached:
        return json.loads(cached)

    headers = {"Authorization": authorization} if authorization else {}
    async with httpx.AsyncClient() as client:
        resp = await client.get(f"{INSIGHT_SERVICE_URL}/insights/{car_id}", headers=headers)
    if resp.status_code != 200:
        raise HTTPException(status_code=resp.status_code, detail=resp.text)

    data = resp.json()
    await redis_client.set(key, json.dumps(data), ex=CACHE_TTL)
    return data

@app.get("/insights/detail/{insight_id}")
async def get_insight(insight_id: str, user_id: str = Depends(get_current_user), authorization: str = Header(None)):
    key = _cache_key_one(insight_id)
    cached = await redis_client.get(key)
    if cached:
        return json.loads(cached)

    headers = {"Authorization": authorization} if authorization else {}
    async with httpx.AsyncClient() as client:
        resp = await client.get(f"{INSIGHT_SERVICE_URL}/insights/detail/{insight_id}", headers=headers)
    if resp.status_code != 200:
        raise HTTPException(status_code=resp.status_code, detail=resp.text)

    data = resp.json()
    await redis_client.set(key, json.dumps(data), ex=CACHE_TTL)
    return data

@app.get("/insights/upcoming/{car_id}")
async def get_upcoming_insights(car_id: str, user_id: str = Depends(get_current_user), authorization: str = Header(None)):
    key = _cache_key_upcoming(car_id)
    cached = await redis_client.get(key)
    if cached:
        return json.loads(cached)

    headers = {"Authorization": authorization} if authorization else {}
    async with httpx.AsyncClient() as client:
        resp = await client.get(f"{INSIGHT_SERVICE_URL}/insights/upcoming/{car_id}", headers=headers)
    if resp.status_code != 200:
        raise HTTPException(status_code=resp.status_code, detail=resp.text)

    data = resp.json()
    await redis_client.set(key, json.dumps(data), ex=CACHE_TTL)
    return data