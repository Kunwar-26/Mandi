from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_expiry_alerts_and_batch_creation() -> None:
    alerts = client.get("/api/v1/intelligence/expiry-alerts").json()
    assert len(alerts) >= 4
    assert alerts[0]["severity"] == "critical"

    created = client.post(
        "/api/v1/intelligence/stock-batches",
        json={
            "ingredient_name": "Fresh Coriander",
            "qty_remaining": 2.0,
            "unit": "kg",
            "days_until_expiry": 1,
        },
    )
    assert created.status_code == 201
    assert created.json()["severity"] == "critical"


def test_waste_analytics_and_log() -> None:
    summary = client.get("/api/v1/intelligence/waste-analytics").json()
    assert len(summary) >= 3
    assert summary[0]["estimated_loss_inr"] > 0

    updated = client.post(
        "/api/v1/intelligence/waste-logs",
        json={"ingredient_name": "Tomato", "wasted_qty": 2.5, "unit": "kg", "reason": "spoilage"},
    )
    assert updated.status_code == 201
    tomato = next(i for i in updated.json() if i["ingredient_name"] == "Tomato")
    assert tomato["wasted_qty_30d"] >= 25.0


def test_price_forecasts() -> None:
    forecasts = client.get("/api/v1/intelligence/price-forecast").json()
    assert len(forecasts) >= 3
    assert forecasts[0]["action"] in {"stock_up", "lock_rate", "buy_spot"}
    assert len(forecasts[0]["series"]) >= 6
