import os
import requests
from fastapi import Depends, HTTPException, Security
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from jose import jwt, JWTError
from jose.utils import base64url_decode
from typing import Dict
from functools import lru_cache

# Bezpečnostná schéma
security = HTTPBearer()

# Konfigurácia
COGNITO_REGION = os.getenv("AWS_REGION", "eu-central-1")
COGNITO_USER_POOL_ID = os.getenv("COGNITO_USER_POOL_ID", "eu-central-1_1puSwnO31")
COGNITO_ISSUER = f"https://cognito-idp.{COGNITO_REGION}.amazonaws.com/{COGNITO_USER_POOL_ID}"
COGNITO_JWKS_URL = f"{COGNITO_ISSUER}/.well-known/jwks.json"
ALGORITHM = "RS256"

# JWKS – kľúče na overenie podpisu tokenu
@lru_cache()
def get_jwks() -> Dict:
    response = requests.get(COGNITO_JWKS_URL)
    if response.status_code != 200:
        raise Exception("Failed to fetch JWKS")
    return response.json()

def get_current_user(credentials: HTTPAuthorizationCredentials = Security(security)) -> str:
    token = credentials.credentials

    try:
        # Získaj hlavičku tokenu pre extrakciu kid
        unverified_header = jwt.get_unverified_header(token)
        kid = unverified_header.get("kid")
        if not kid:
            raise HTTPException(status_code=401, detail="Missing 'kid' in token header")

        # Nájdeš správny verejný kľúč podľa kid
        jwks = get_jwks()
        key = next((k for k in jwks["keys"] if k["kid"] == kid), None)
        if not key:
            raise HTTPException(status_code=401, detail="Public key not found")

        # Overenie podpisu
        payload = jwt.decode(
            token,
            key,
            algorithms=[ALGORITHM],
            audience=None,  # nastav ak máš nastavený audience v Cognito
            issuer=COGNITO_ISSUER
        )

        user_id = payload.get("sub")
        if not user_id:
            raise HTTPException(status_code=401, detail="Invalid token payload")

        return user_id

    except JWTError as e:
        raise HTTPException(status_code=401, detail=f"Token verification failed: {str(e)}")
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
