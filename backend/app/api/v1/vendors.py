from typing import Annotated

from fastapi import APIRouter, Depends

from app.core.auth import get_current_outlet_id
from app.schemas.procurement import VendorCreate, VendorRead
from app.services.repository import create_vendor, list_vendors

router = APIRouter(prefix="/vendors", tags=["vendors"])


@router.get("", response_model=list[VendorRead])
async def get_vendors(
    outlet_id: Annotated[str, Depends(get_current_outlet_id)],
) -> list[VendorRead]:
    """List suppliers and scorecard metrics for the active outlet."""
    return list_vendors(outlet_id=outlet_id)


@router.post("", response_model=VendorRead, status_code=201)
async def add_vendor(
    payload: VendorCreate,
    outlet_id: Annotated[str, Depends(get_current_outlet_id)],
) -> VendorRead:
    """Create a new supplier profile."""
    return create_vendor(payload, outlet_id=outlet_id)
