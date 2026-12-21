from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException

from app.core.auth import get_current_outlet_id
from app.schemas.phase2 import (
    GPOJoinRequest,
    GPOPoolRead,
    RecipeCostRead,
    RecipeCreate,
    ThreeWayMatchRequest,
    ThreeWayMatchResponse,
)
from app.services.phase2 import (
    create_recipe,
    join_gpo_pool,
    list_gpo_pools,
    list_recipes,
    run_three_way_match,
)

router = APIRouter(tags=["phase2"])


@router.post("/matching/three-way", response_model=ThreeWayMatchResponse)
async def three_way_match(
    payload: ThreeWayMatchRequest,
    outlet_id: Annotated[str, Depends(get_current_outlet_id)],
) -> ThreeWayMatchResponse:
    """Run 3-way PO vs received quantity vs invoice matching."""
    return run_three_way_match(payload, outlet_id=outlet_id)


@router.get("/recipes", response_model=list[RecipeCostRead])
async def get_recipes(
    outlet_id: Annotated[str, Depends(get_current_outlet_id)],
) -> list[RecipeCostRead]:
    """List menu recipes with dynamically recalculated ingredient costs and margins."""
    return list_recipes(outlet_id=outlet_id)


@router.post("/recipes", response_model=RecipeCostRead, status_code=201)
async def add_recipe(
    payload: RecipeCreate,
    outlet_id: Annotated[str, Depends(get_current_outlet_id)],
) -> RecipeCostRead:
    """Create a menu recipe and compute its live food-cost percentage."""
    return create_recipe(payload, outlet_id=outlet_id)


@router.get("/gpo/pools", response_model=list[GPOPoolRead])
async def get_gpo_pools() -> list[GPOPoolRead]:
    """List neighborhood Group Purchasing (GPO) pools."""
    return list_gpo_pools()


@router.post("/gpo/pools/{pool_id}/join", response_model=GPOPoolRead)
async def commit_to_gpo_pool(
    pool_id: str,
    payload: GPOJoinRequest,
    outlet_id: Annotated[str, Depends(get_current_outlet_id)],
) -> GPOPoolRead:
    """Commit outlet demand to a neighborhood GPO bulk pool."""
    try:
        return join_gpo_pool(pool_id, payload.qty, outlet_id=outlet_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
