def test_scan_default_universe(client):
    resp = client.get("/api/scanner", params={"start": "2024-01-01", "end": "2024-12-31", "window": 30})
    assert resp.status_code == 200
    body = resp.json()
    assert len(body["universe"]) >= 2
    n = len(body["universe"])
    assert len(body["results"]) == n * (n - 1) // 2
    assert body["skipped"] == []


def test_scan_explicit_symbols(client):
    resp = client.get(
        "/api/scanner",
        params={"symbols": "KO,PEP,XOM", "start": "2024-01-01", "end": "2024-12-31", "window": 20},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["universe"] == ["KO", "PEP", "XOM"]
    assert len(body["results"]) == 3


def test_scan_by_watchlist_id(client):
    created = client.post("/api/watchlists", json={"name": "scan-me", "symbols": ["AAPL", "MSFT"]}).json()
    resp = client.get(
        "/api/scanner",
        params={"watchlist_id": created["id"], "start": "2024-01-01", "end": "2024-12-31"},
    )
    assert resp.status_code == 200
    assert resp.json()["universe"] == ["AAPL", "MSFT"]


def test_scan_unknown_watchlist_id_404(client):
    resp = client.get("/api/scanner", params={"watchlist_id": 999})
    assert resp.status_code == 404


def test_scan_invalid_range_400(client):
    resp = client.get(
        "/api/scanner", params={"symbols": "AAPL,MSFT", "start": "2024-06-01", "end": "2024-01-01"}
    )
    assert resp.status_code == 400
