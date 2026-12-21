from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_invalid_bearer_header_rejected() -> None:
    resp = client.get("/api/v1/vendors", headers={"Authorization": "Basic abc"})
    assert resp.status_code == 401


def test_anonymous_demo_outlet_still_works() -> None:
    resp = client.get("/api/v1/vendors")
    assert resp.status_code == 200
