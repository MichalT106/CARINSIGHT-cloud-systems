import os
import boto3
from botocore.exceptions import ClientError
from dotenv import load_dotenv

# Načítanie .env premenných
load_dotenv()

# Načítanie premenných z prostredia
BUCKET_NAME = os.environ.get("BUCKET_NAME", "carinsight-images")  # Zabezpeč, že v .env súbore bude definovaná táto premenná
AWS_REGION = os.environ.get("AWS_REGION", "eu-central-1")  # Predvolené nastavenie na "eu-central-1"

# Inicializácia S3 klienta
s3 = boto3.client("s3", region_name=AWS_REGION)

def upload_car_image(car_id: str, file):
    try:
        # Kontrola prípony
        filename = file.filename
        if "." not in filename:
            raise ValueError("Neplatný názov súboru")
        file_extension = filename.split(".")[-1]

        # Objekt key v S3
        object_key = f"cars/{car_id}.{file_extension}"

        # Upload
        s3.upload_fileobj(
            file.file,
            BUCKET_NAME,
            object_key,
            ExtraArgs={"ContentType": file.content_type}
        )

        # Verejná URL obrázka
        url = f"https://{BUCKET_NAME}.s3.amazonaws.com/{object_key}"
        return url

    except ClientError as e:
        print(f"Upload failed (AWS error): {e}")
        return None
    except Exception as e:
        print(f"Upload failed (General error): {e}")
        return None

def delete_car_image_from_s3(image_url: str):
    try:
        # Získanie objekt key z URL
        object_key = image_url.split(f"{BUCKET_NAME}.s3.amazonaws.com/")[-1]

        # Vymazanie zo S3
        s3.delete_object(Bucket=BUCKET_NAME, Key=object_key)
        print(f"Deleted S3 object: {object_key}")

    except ClientError as e:
        print(f"Failed to delete from S3: {e}")
