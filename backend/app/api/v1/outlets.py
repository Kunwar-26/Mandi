from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Header

from app.core.auth import get_optional_user_id
from app.schemas.procurement import OutletCreate, OutletRead
from app.services.repository import create_outlet, list_outlets

router = APIRouter(prefix="/outlets", tags=["outlets"])


@router.get("", response_model=list[OutletRead])
async def get_outlets(
    authorization: Annotated[str | None, Header()] = None,
) -> list[OutletRead]:
    """List outlets belonging to the current owner (or demo outlet)."""
    user_id = get_optional_user_id(authorization)
    return list_outlets(owner_user_id=user_id)


@router.post("", response_model=OutletRead, status_code=201)
async def add_outlet(
    payload: OutletCreate,
    authorization: Annotated[str | None, Header()] = None,
) -> OutletRead:
    """Create a new outlet for multi-location management."""
    user_id = get_optional_user_id(authorization)
    return create_outlet(payload=payload, owner_user_id=user_id)
