import os
import time
from typing import Any, AsyncGenerator, Dict, List, Optional
from uuid import UUID

import jwt
from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession

from backend.db.session import get_db

# Secret keys and constants for JWT
JWT_SECRET = os.getenv("SECRET_KEY", "generate-a-secure-secret-key-here")
ALGORITHM = "HS256"

security_bearer = HTTPBearer(auto_error=False)


# Simple In-Memory Rate Limiter (sliding window) to avoid external Redis dependencies in local dev
class InMemoryRateLimiter:
    def __init__(self, requests_limit: int = 20, window_seconds: int = 60):
        self.requests_limit = requests_limit
        self.window_seconds = window_seconds
        # Maps client IP -> list of timestamps
        self.history: Dict[str, List[float]] = {}

    def is_rate_limited(self, client_ip: str) -> bool:
        now = time.time()
        # Clean expired timestamps
        cutoff = now - self.window_seconds
        timestamps = self.history.get(client_ip, [])
        timestamps = [ts for ts in timestamps if ts > cutoff]
        self.history[client_ip] = timestamps

        if len(timestamps) >= self.requests_limit:
            return True

        self.history[client_ip].append(now)
        return False


# Instantiate standard API rate limiter
global_limiter = InMemoryRateLimiter(requests_limit=30, window_seconds=60)


async def check_rate_limit(request: Request):
    """Dependency checking API rate limits based on client host IP."""
    client_ip = request.client.host if request.client else "unknown_ip"
    if global_limiter.is_rate_limited(client_ip):
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Rate limit exceeded. Maximum 30 requests per minute.",
        )


async def get_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security_bearer),
    token: Optional[str] = None,
) -> Dict[str, Any]:
    """Dependency validating JWT and returning parsed user credentials."""
    raw_token = None
    if credentials:
        raw_token = credentials.credentials
    elif token:
        raw_token = token
    else:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authorization token is missing.",
        )

    token = raw_token
    try:
        payload = jwt.decode(token, JWT_SECRET, algorithms=[ALGORITHM])
        user_id: str = payload.get("sub")
        role: str = payload.get("role", "user")
        if not user_id:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Token payload is invalid.",
            )
        return {"id": UUID(user_id), "role": role}
    except jwt.PyJWTError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authorization token is invalid or expired.",
        )


class RoleChecker:
    """Helper checking current user roles authorizations."""

    def __init__(self, allowed_roles: List[str]):
        self.allowed_roles = allowed_roles

    def __call__(
        self, current_user: Dict[str, Any] = Depends(get_current_user)
    ) -> Dict[str, Any]:
        user_role = current_user.get("role")
        if user_role not in self.allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Insufficient permissions to perform this action.",
            )
        return current_user
