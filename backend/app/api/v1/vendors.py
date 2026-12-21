from fastapi import APIRouter

from app.schemas.procurement import VendorCreate, VendorRead
from app.services.repository import create_vendor, list_vendors

router = APIRouter(prefix="/vendors", tags=["vendors"])


@router.get("", response_model=list[VendorRead])
async def get_vendors() -> list[VendorRead]:
    """List suppliers and scorecard metrics for the active outlet."""
    return list_vendors()


@router.post("", response_model=VendorRead, status_code=201)
async def add_vendor(payload: VendorCreate) -> VendorRead:
    """Create a new supplier profile."""
    return create_vendor(payload)
