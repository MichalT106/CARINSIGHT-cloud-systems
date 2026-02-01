import boto3
import uuid
import os
from botocore.exceptions import ClientError
from models import CarIn
from s3 import delete_car_image_from_s3
from dotenv import load_dotenv

# Načítaj .env premenné
load_dotenv()

# Konfigurácia z .env
AWS_REGION = os.getenv("AWS_REGION", "eu-central-1")
CARS_TABLE_NAME = os.getenv("DYNAMODB_CARS_TABLE", "Cars")

# Inicializácia dynamodb tabuľky
dynamodb = boto3.resource("dynamodb", region_name=AWS_REGION)
cars_table = dynamodb.Table(CARS_TABLE_NAME)


def create_car(user_id: str, car: CarIn):
    car_id = str(uuid.uuid4())
    item = {
        "car_id": car_id,
        "user_id": user_id,
        "image_url": None,

        "vin": car.vin,
        "make": car.make,
        "model": car.model,
        "year": car.year,
        "fuel_type": car.fuel_type,
        "transmission": car.transmission,
        "engine": car.engine,
        "max_power_kw": car.max_power_kw,
        "odometer": car.odometer,
        "has_image": car.has_image,
        "car_type": car.car_type,
        "license_plate": car.license_plate,
    }

    item = {k: v for k, v in item.items() if v is not None}

    cars_table.put_item(Item=item)
    return item


def get_all_cars(user_id: str):
    try:
        response = cars_table.query(
            IndexName="user_id-index",  
            KeyConditionExpression="user_id = :user_id",  
            ExpressionAttributeValues={":user_id": user_id}
        )
        items = response.get("Items", [])
        return items
    except ClientError as e:
        print(f"Error getting cars: {e}")
        return []



def get_car(car_id: str):
    try:
        response = cars_table.get_item(Key={"car_id": car_id})
        return response.get("Item")
    except ClientError as e:
        print(f"Error getting car: {e}")
        return None


def update_car(car_id: str, **fields):
    updates = {k: v for k, v in fields.items() if v is not None}
    if not updates:
        return None

    update_expr_parts = []
    expr_attr_names = {}
    expr_attr_values = {}

    for i, (key, value) in enumerate(updates.items()):
        placeholder_name = f"#attr{i}"
        placeholder_value = f":val{i}"
        update_expr_parts.append(f"{placeholder_name} = {placeholder_value}")
        expr_attr_names[placeholder_name] = key
        expr_attr_values[placeholder_value] = value

    update_expression = "SET " + ", ".join(update_expr_parts)

    try:
        response = cars_table.update_item(
            Key={"car_id": car_id},
            UpdateExpression=update_expression,
            ExpressionAttributeNames=expr_attr_names,
            ExpressionAttributeValues=expr_attr_values,
            ReturnValues="ALL_NEW"
        )
        return response.get("Attributes")
    except ClientError as e:
        print(f"Update failed: {e}")
        return None


def update_car_image(car_id: str, image_url: str):
    try:
        response = cars_table.update_item(
            Key={"car_id": car_id},
            UpdateExpression="SET image_url = :img",
            ExpressionAttributeValues={":img": image_url},
            ReturnValues="UPDATED_NEW"
        )
        return response.get("Attributes")
    except ClientError as e:
        print(f"Failed to update image_url: {e}")
        return None


def delete_car(car_id: str):
    try:
        cars_table.delete_item(Key={"car_id": car_id})
        return True
    except ClientError as e:
        print(f"Delete failed: {e}")
        return False


def delete_car_and_image(car_id: str):
    car = get_car(car_id)
    if not car:
        return False

    image_url = car.get("image_url")
    if image_url:
        delete_car_image_from_s3(image_url)

    return delete_car(car_id)

def update_car_has_image(car_id: str, has_image: bool):
    try:
        # Aktualizácia hodnoty 'has_image' na True
        response = cars_table.update_item(
            Key={"car_id": car_id},
            UpdateExpression="SET has_image = :val",
            ExpressionAttributeValues={":val": has_image},
            ReturnValues="UPDATED_NEW"
        )
        return response.get("Attributes")
    except ClientError as e:
        print(f"Failed to update 'has_image': {e}")
        return None


def get_car(car_id: str):
    response = cars_table.get_item(Key={"car_id": car_id})
    return response.get("Item")

def remove_car_image(car_id: str, image_url: str):
    try:
        # Odstránenie obrázka zo S3
        delete_car_image_from_s3(image_url)

        # Aktualizácia databázy na odstránenie URL obrázka a nastavenie has_image na False
        response = cars_table.update_item(
            Key={"car_id": car_id},
            UpdateExpression="SET image_url = :val, has_image = :has_image_val",
            ExpressionAttributeValues={
                ":val": None,
                ":has_image_val": False
            },
            ReturnValues="UPDATED_NEW"
        )
        return response.get("Attributes")
    except ClientError as e:
        print(f"Failed to remove image from DynamoDB or S3: {e}")
        return None