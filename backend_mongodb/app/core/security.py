import secrets

from fastapi import Depends, HTTPException, status
from fastapi.security import APIKeyHeader

from app.core.config import DISPATCHER_API_KEY

api_key_header = APIKeyHeader(
    name="X-API-Key",
    auto_error=False,
)

def require_dispatcher_api_key(
    x_api_key: str | None = Depends(api_key_header),
) -> None:
    if not x_api_key or not secrets.compare_digest(
        x_api_key,
        DISPATCHER_API_KEY,
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or missing dispatcher API key.",
        )
