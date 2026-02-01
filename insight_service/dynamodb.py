import boto3
from botocore.exceptions import ClientError
from models import InsightIn
import uuid
from datetime import date, datetime, timedelta
from decimal import Decimal
from boto3.dynamodb.conditions import Key

TABLE_NAME = "Insights"
dynamodb = boto3.resource('dynamodb', region_name='eu-central-1')
table = dynamodb.Table(TABLE_NAME)

def create_insight(user_id: str, insight: InsightIn):
    insight_id = str(uuid.uuid4())
    item = {
        "insight_id": insight_id,
        "user_id": user_id,  
        "car_id": insight.car_id,
        "type": insight.type,
        "description": insight.description or "", 
        "date": insight.date.isoformat(),
        "odometer": insight.odometer,
        "expiry_date": insight.expiry_date.isoformat() if insight.expiry_date else None,
        "station_name": insight.station_name or "",  
        "note": insight.note or "",  
        "price": Decimal(str(insight.price)) if insight.price else None,
        "next_change": insight.next_change, 
        "start_date": insight.start_date.isoformat() if insight.start_date else None,
        "end_date": insight.end_date.isoformat() if insight.end_date else None,
        "country": insight.country or "",  
        "service_type": insight.service_type or "",  
        "created_at": insight.created_at.isoformat() if insight.created_at else datetime.utcnow().isoformat(),  # Ak je None, nastavíme na aktuálny čas
        "updated_at": insight.updated_at.isoformat() if insight.updated_at else datetime.utcnow().isoformat()  # Ak je None, nastavíme na aktuálny čas
    }
    table.put_item(Item=item)
    return item

def get_insight(insight_id: str):
    response = table.get_item(Key={"insight_id": insight_id})
    item = response.get("Item")
    if not item:
        raise Exception("Insight not found")
    return item

def get_insights_for_car(car_id: str):
    try:
        response = table.query(
            IndexName="car_id-index",  
            KeyConditionExpression=Key("car_id").eq(car_id)
        )
        return response.get("Items", [])
    except ClientError as e:
        print(f"Error getting insights for car {car_id}")
        return []

def update_insight(insight_id: str, updated_data: InsightIn):
    response = table.get_item(Key={"insight_id": insight_id})
    item = response.get("Item")
    if not item:
        raise Exception("Insight not found")

    item.update({
        "car_id": updated_data.car_id,
        "type": updated_data.type,
        "description": updated_data.description or "",
        "date": updated_data.date.isoformat(),
        "odometer": updated_data.odometer,
        "expiry_date": updated_data.expiry_date.isoformat() if updated_data.expiry_date else None,
        "station_name": updated_data.station_name or "",
        "note": updated_data.note or "",
        "price": Decimal(str(updated_data.price)) if updated_data.price else None,
        "next_change": updated_data.next_change,
        "start_date": updated_data.start_date.isoformat() if updated_data.start_date else None,
        "end_date": updated_data.end_date.isoformat() if updated_data.end_date else None,
        "country": updated_data.country or "",
        "service_type": updated_data.service_type or "",
        "updated_at": datetime.utcnow().isoformat() 
    })

    table.put_item(Item=item)
    return item


def delete_insight(insight_id: str):
    response = table.get_item(Key={"insight_id": insight_id})
    item = response.get("Item")
    if not item:
        raise Exception("Insight not found")

    table.delete_item(Key={"insight_id": insight_id})
    return {"message": "Insight deleted successfully"}

def get_upcoming_insights(car_id: str):
    now = datetime.utcnow().date()
    thirty_days_later = now + timedelta(days=30)

    now_str = now.isoformat()
    later_str = thirty_days_later.isoformat()

    response = table.query(
        IndexName="car_id-date-index",  
        KeyConditionExpression=Key("car_id").eq(car_id) & Key("date").between(now_str, later_str)
    )

    return response.get("Items", [])
