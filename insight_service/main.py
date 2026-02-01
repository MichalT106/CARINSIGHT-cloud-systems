import os
import json
from fastapi import FastAPI, HTTPException, Depends
from redis.asyncio import Redis
from typing import List
from fastapi.middleware.cors import CORSMiddleware
from models import InsightIn, InsightOut
from dynamodb import (
    create_insight, get_insight, get_insights_for_car,
    get_upcoming_insights, update_insight, delete_insight
)
from shared.auth import get_current_user

# Load environment variables
REDIS_HOST = os.getenv("REDIS_HOST", "master.insight-cache.pddyvd.euc1.cache.amazonaws.com")
REDIS_PORT = int(os.getenv("REDIS_PORT", "6379"))


# Initialize Redis client
redis_client = Redis(host=REDIS_HOST, port=REDIS_PORT, db=0, decode_responses=True)

app = FastAPI(title="CarInsight - Insight Service")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Helper functions for cache keys
def _cache_key_all(car_id: str) -> str:
    return f"insights:{car_id}:all"

def _cache_key_one(insight_id: str) -> str:
    return f"insight:{insight_id}"

def _cache_key_upcoming(car_id: str) -> str:
    return f"insights:{car_id}:upcoming"

@app.get("/")
def root():
    return {"message": "Insight service is running "}

@app.post("/insights", response_model=InsightOut)
async def create(insight: InsightIn, user_id: str = Depends(get_current_user)):
    try:
        item = create_insight(user_id, insight)
        
        # Invalidate related cache
        redis_client.delete(_cache_key_all(insight.car_id))
        redis_client.delete(_cache_key_upcoming(insight.car_id))
        
        return item
    except Exception:
        raise HTTPException(status_code=400, detail="Failed to create insight.")

@app.get("/insights/{car_id}", response_model=List[InsightOut])
async def get_all(car_id: str, user_id: str = Depends(get_current_user)):
    try:
        insights = get_insights_for_car(car_id)
        return insights
    except Exception:
        raise HTTPException(status_code=404, detail=f"Insights for car {car_id} not found.")

@app.get("/insights/detail/{insight_id}", response_model=InsightOut)
async def get_one(insight_id: str, user_id: str = Depends(get_current_user)):
    try:
        insight = get_insight(insight_id)
        return insight
    except Exception:
        raise HTTPException(status_code=404, detail=f"Insight {insight_id} not found.")

@app.get("/insights/upcoming/{car_id}", response_model=List[InsightOut])
async def upcoming(car_id: str, user_id: str = Depends(get_current_user)):
    try:
        upcoming_insights = get_upcoming_insights(car_id)
        return upcoming_insights
    except Exception:
        raise HTTPException(status_code=404, detail=f"Upcoming insights for car {car_id} not found.")

@app.put("/insights/{insight_id}", response_model=InsightOut)
async def update(insight_id: str, updated_data: InsightIn, user_id: str = Depends(get_current_user)):
    try:
        updated_insight = update_insight(insight_id, updated_data)
        
        # Invalidate related cache
        redis_client.delete(_cache_key_one(insight_id))
        redis_client.delete(_cache_key_all(updated_insight["car_id"]))
        redis_client.delete(_cache_key_upcoming(updated_insight["car_id"]))
        
        return updated_insight
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Failed to update insight {insight_id}: {e}")

@app.delete("/insights/{insight_id}")
async def delete(insight_id: str, user_id: str = Depends(get_current_user)):
    try:
        insight = get_insight(insight_id)  # Fetch the insight to get car_id
        delete_insight(insight_id)
        
        # Invalidate related cache
        redis_client.delete(_cache_key_one(insight_id))
        redis_client.delete(_cache_key_all(insight["car_id"]))
        redis_client.delete(_cache_key_upcoming(insight["car_id"]))
        
        return {"message": f"Insight {insight_id} deleted successfully."}
    except Exception:
        raise HTTPException(status_code=400, detail=f"Failed to delete insight {insight_id}.")
