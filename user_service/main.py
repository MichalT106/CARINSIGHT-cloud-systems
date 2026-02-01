from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, EmailStr
from fastapi.middleware.cors import CORSMiddleware
import os
import boto3
import hmac
import hashlib
import base64
from dotenv import load_dotenv

load_dotenv()

# ENV premenné
COGNITO_USER_POOL_ID = os.getenv("COGNITO_USER_POOL_ID")
COGNITO_CLIENT_ID = os.getenv("COGNITO_CLIENT_ID")
COGNITO_CLIENT_SECRET = os.getenv("COGNITO_CLIENT_SECRET")
AWS_REGION = os.getenv("AWS_REGION", "eu-central-1")

if not all([COGNITO_USER_POOL_ID, COGNITO_CLIENT_ID, COGNITO_CLIENT_SECRET]):
    raise ValueError("Missing AWS Cognito environment variables")

# Cognito klient
client = boto3.client("cognito-idp", region_name=AWS_REGION)

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 🔐 Výpočet SECRET_HASH
def get_secret_hash(username: str) -> str:
    message = username + COGNITO_CLIENT_ID
    dig = hmac.new(
        COGNITO_CLIENT_SECRET.encode("utf-8"),
        message.encode("utf-8"),
        hashlib.sha256
    ).digest()
    return base64.b64encode(dig).decode()

# 📦 Modely
class UserData(BaseModel):
    email: EmailStr
    password: str

class ConfirmCode(BaseModel):
    email: EmailStr
    code: str

# ✅ Registrácia
@app.post("/register")
def register(data: UserData):
    try:
        response = client.sign_up(
            ClientId=COGNITO_CLIENT_ID,
            Username=data.email,
            Password=data.password,
            SecretHash=get_secret_hash(data.email),
            UserAttributes=[{"Name": "email", "Value": data.email}]
        )
        return {"message": "Registration successful. Check your email for the confirmation code."}
    except client.exceptions.UsernameExistsException:
        raise HTTPException(status_code=400, detail="User already exists")
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# ✅ Potvrdenie účtu
@app.post("/confirm")
def confirm_user(data: ConfirmCode):
    try:
        client.confirm_sign_up(
            ClientId=COGNITO_CLIENT_ID,
            Username=data.email,
            ConfirmationCode=data.code,
            SecretHash=get_secret_hash(data.email)
        )
        return {"message": "User confirmed successfully"}
    except client.exceptions.CodeMismatchException:
        raise HTTPException(status_code=400, detail="Invalid confirmation code")
    except client.exceptions.UserNotFoundException:
        raise HTTPException(status_code=404, detail="User not found")
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# ✅ Prihlásenie
@app.post("/login")
def login(data: UserData):
    try:
        auth_response = client.initiate_auth(
            ClientId=COGNITO_CLIENT_ID,
            AuthFlow="USER_PASSWORD_AUTH",
            AuthParameters={
                "USERNAME": data.email,
                "PASSWORD": data.password,
                "SECRET_HASH": get_secret_hash(data.email)
            }
        )
        return {"message": "Login successful", "token": auth_response["AuthenticationResult"]}
    except client.exceptions.NotAuthorizedException:
        raise HTTPException(status_code=401, detail="Incorrect email or password")
    except client.exceptions.UserNotConfirmedException:
        raise HTTPException(status_code=403, detail="User not confirmed")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Login failed: {str(e)}")
