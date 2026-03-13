# Compatibility wrapper for legacy code expecting require_permission
def require_permission(roles):
    if isinstance(roles, list):
        return require_role(*roles)
    return require_role(roles)
"""
Keycloak JWT authentication middleware.
Validates Bearer tokens against Keycloak's JWKS endpoint.
"""
import os
import time
from typing import List, Optional
from functools import lru_cache

import httpx
from fastapi import Depends, HTTPException, status, Request
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from jose import jwt, JWTError, ExpiredSignatureError
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
import structlog

from app.database import get_db
from app.models.models import User, UserRole

log = structlog.get_logger()
security = HTTPBearer()

KEYCLOAK_URL   = os.environ.get("KEYCLOAK_URL", "http://localhost:8080")
KEYCLOAK_REALM = os.environ.get("KEYCLOAK_REALM", "tender-platform")
CLIENT_ID      = os.environ.get("KEYCLOAK_CLIENT_ID", "tender-web")
JWKS_URL       = f"{KEYCLOAK_URL}/realms/{KEYCLOAK_REALM}/protocol/openid-connect/certs"

# Simple in-memory JWKS cache (1-hour TTL)
_jwks_cache: dict = {"keys": None, "fetched_at": 0}
JWKS_TTL = 3600


async def _get_jwks() -> dict:
    now = time.time()
    if _jwks_cache["keys"] and (now - _jwks_cache["fetched_at"]) < JWKS_TTL:
        return _jwks_cache["keys"]

    async with httpx.AsyncClient(timeout=10) as client:
        resp = await client.get(JWKS_URL)
        resp.raise_for_status()
        _jwks_cache["keys"] = resp.json()
        _jwks_cache["fetched_at"] = now
        log.info("JWKS refreshed", url=JWKS_URL)
        return _jwks_cache["keys"]


async def _decode_token(token: str) -> dict:
    try:
        jwks = await _get_jwks()
        # jose accepts JWKS dicts directly
        payload = jwt.decode(
            token,
            jwks,
            algorithms=["RS256"],
            audience=CLIENT_ID,
            options={"verify_aud": False},  # Keycloak public client may omit aud
        )
        return payload
    except ExpiredSignatureError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Token expired")
    except JWTError as e:
        log.warning("JWT decode failed", error=str(e))
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token")


async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: AsyncSession = Depends(get_db),
) -> User:
    payload = await _decode_token(credentials.credentials)

    keycloak_id: str = payload.get("sub", "")
    email: str       = payload.get("email", "")
    name: str        = payload.get("name", payload.get("preferred_username", "Unknown"))
    roles: List[str] = payload.get("realm_access", {}).get("roles", [])

    # Determine highest role
    role = UserRole.viewer
    for r in ["admin", "manager", "reviewer", "viewer"]:
        if r in roles:
            role = UserRole(r)
            break

    # Get or create user in DB
    result = await db.execute(select(User).where(User.keycloak_id == keycloak_id))
    user = result.scalar_one_or_none()

    if user is None:
        user = User(keycloak_id=keycloak_id, email=email, name=name, role=role)
        db.add(user)
        await db.commit()
        await db.refresh(user)
        log.info("New user created", email=email, role=role)
    elif user.role != role:
        user.role = role
        await db.commit()

    return user


def require_role(*allowed_roles: str):
    """FastAPI dependency — raises 403 if user role not in allowed_roles."""
    async def checker(user: User = Depends(get_current_user)) -> User:
        if user.role.value not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Role '{user.role.value}' is not permitted. Required: {allowed_roles}"
            )
        return user
    return checker


# Convenience role dependencies
require_admin    = require_role("admin")
require_manager  = require_role("admin", "manager")
require_reviewer = require_role("admin", "manager", "reviewer")
require_any      = require_role("admin", "manager", "reviewer", "viewer")
