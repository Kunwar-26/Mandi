from concurrent.futures import ThreadPoolExecutor

from fastapi.testclient import TestClient

from app.main import app
from app.services.normalizer import normalize_line_item

client = TestClient(app)


def test_upload_validation_rejects_bad_files() -> None:
    bad_mime = client.post(
        "/api/v1/invoices/audit",
        files={"file": ("notes.txt", b"hello", "text/plain")},
    )
    assert bad_mime.status_code == 400

    empty_file = client.post(
        "/api/v1/invoices/audit",
        files={"file": ("bill.jpg", b"", "image/jpeg")},
    )
    assert empty_file.status_code == 400

    too_big = client.post(
        "/api/v1/invoices/audit",
        files={"file": ("huge.jpg", b"x" * (10 * 1024 * 1024 + 10), "image/jpeg")},
    )
    assert too_big.status_code == 413


def test_extreme_indian_units_normalization() -> None:
    qtl = normalize_line_item("Atta Bag", 2.5, "qtl", 3800.0, 9500.0)
    assert qtl.base_unit == "kg"
    assert qtl.normalized_base_qty == 250.0
    assert qtl.normalized_unit_price == 38.0

    multipack = normalize_line_item("Cream 12x250ml", 2, "box", 1200.0, 2400.0)
    assert multipack.base_unit == "L"
    assert multipack.normalized_base_qty == 6.0
    assert multipack.normalized_unit_price == 400.0

    doz = normalize_line_item("Paper Cups", 5, "doz", 60.0, 300.0)
    assert doz.base_unit == "pcs"
    assert doz.normalized_base_qty == 60.0
    assert doz.normalized_unit_price == 5.0


def test_not_found_and_error_paths() -> None:
    bad_po = client.post(
        "/api/v1/purchase-orders",
        json={
            "vendor_id": "nonexistent-vendor",
            "items": [{"ingredient_name": "Red Onion", "qty": 5, "unit": "kg", "expected_unit_price": 32}],
        },
    )
    assert bad_po.status_code == 404

    bad_gpo = client.post("/api/v1/gpo/pools/nonexistent-pool/join", json={"qty": 10})
    assert bad_gpo.status_code == 400


def test_concurrent_burst_requests() -> None:
    endpoints = [
        ("GET", "/api/v1/health"),
        ("GET", "/api/v1/vendors"),
        ("GET", "/api/v1/recipes"),
        ("GET", "/api/v1/gpo/pools"),
        ("GET", "/api/v1/intelligence/expiry-alerts"),
        ("GET", "/api/v1/intelligence/waste-analytics"),
        ("GET", "/api/v1/intelligence/price-forecast"),
        ("POST", "/api/v1/invoices/audit/demo"),
    ]

    def hit(idx: int) -> int:
        method, path = endpoints[idx % len(endpoints)]
        resp = client.get(path) if method == "GET" else client.post(path)
        return resp.status_code

    with ThreadPoolExecutor(max_workers=10) as pool:
        codes = list(pool.map(hit, range(32)))

    assert all(code == 200 for code in codes)
