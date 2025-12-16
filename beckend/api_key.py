import os
from fastapi import Header, HTTPException, status

def get_api_key(api_key: str = Header(..., alias="api-key")):
    keys = os.getenv("API_KEYS", "").split(",")
    if api_key not in keys:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid API Key"
        )

