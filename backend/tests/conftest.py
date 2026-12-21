import pytest

from app.core.config import settings


@pytest.fixture(autouse=True, scope="session")
def isolate_from_live_supabase() -> None:
    """Keep pytest deterministic and avoid mutating live Supabase data."""
    settings.supabase_url = ""
    settings.supabase_service_role_key = ""
