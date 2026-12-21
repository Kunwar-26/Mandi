from fastapi import APIRouter

router = APIRouter(tags=["health"])


@router.get("/health")
async def health_check() -> dict[str, str]:
    """Liveness endpoint."""
    return {"status": "ok", "service": "mandi-backend"}
