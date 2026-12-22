from __future__ import annotations

from typing import Annotated

from fastapi import Header, HTTPException

from app.core.db import get_supabase_client
from app.services.repository import DEFAULT_OUTLET_ID, is_supabase_configured


def get_optional_user_id(authorization: str | None) -> str | None:
    """Extract Supabase user_id from Bearer JWT if present and configured."""
    if not authorization:
        return None
    if not authorization.lower().startswith("bearer "):
        raise HTTPException(status_code=401, detail="Invalid Authorization header.")
    token = authorization.split(" ", 1)[1].strip()
    if not token or not is_supabase_configured():
        return None
    client = get_supabase_client()
    user_resp = client.auth.get_user(token)
    user = getattr(user_resp, "user", None)
    if not user or not getattr(user, "id", None):
        raise HTTPException(status_code=401, detail="Invalid or expired session.")
    return str(user.id)


def get_current_outlet_id(
    authorization: Annotated[str | None, Header()] = None,
    x_outlet_id: Annotated[str | None, Header(alias="X-Outlet-Id")] = None,
) -> str:
    """Resolve the caller's outlet_id from Bearer JWT / X-Outlet-Id, or fall back to demo outlet."""
    if not authorization:
        return x_outlet_id or DEFAULT_OUTLET_ID

    if not authorization.lower().startswith("bearer "):
        raise HTTPException(status_code=401, detail="Invalid Authorization header.")

    token = authorization.split(" ", 1)[1].strip()
    if not token or not is_supabase_configured():
        return x_outlet_id or DEFAULT_OUTLET_ID

    try:
        client = get_supabase_client()
        user_resp = client.auth.get_user(token)
        user = getattr(user_resp, "user", None)
        if not user or not getattr(user, "id", None):
            raise HTTPException(status_code=401, detail="Invalid or expired session.")

        user_id = str(user.id)
        if x_outlet_id:
            owned = (
                client.table("outlets")
                .select("id")
                .eq("id", x_outlet_id)
                .eq("owner_user_id", user_id)
                .limit(1)
                .execute()
            )
            if owned.data:
                return str(owned.data[0]["id"])

        existing = (
            client.table("outlets")
            .select("id")
            .eq("owner_user_id", user_id)
            .limit(1)
            .execute()
        )
        if existing.data:
            return str(existing.data[0]["id"])

        email = getattr(user, "email", None) or "My Kitchen"
        outlet_name = email.split("@")[0].replace(".", " ").title() + " Kitchen"
        created = (
            client.table("outlets")
            .insert(
                {
                    "name": outlet_name,
                    "business_type": "restaurant",
                    "owner_user_id": user_id,
                }
            )
            .execute()
        )
        return str(created.data[0]["id"])
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=401, detail="Authentication failed.") from exc
