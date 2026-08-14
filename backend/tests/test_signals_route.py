def test_refresh_signals_by_explicit_pairs(client):
    resp = client.post(
        "/api/signals/refresh",
        json={"pairs": [["KO", "PEP"]], "start": "2023-01-01", "end": "2024-06-30", "window": 20},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert len(body) == 1
    row = body[0]
    assert row["symbol_a"] == "KO"
    assert row["symbol_b"] == "PEP"
    assert row["status"] in ("watching", "candidate", "triggered", "open", "closed", "invalidated")
    assert "cointegration" in row["evidence"]
    assert "adf_on_spread" in row["evidence"]


def test_refresh_signals_is_idempotent_upsert(client):
    body = {"pairs": [["KO", "PEP"]], "start": "2023-01-01", "end": "2024-06-30", "window": 20}
    r1 = client.post("/api/signals/refresh", json=body).json()
    r2 = client.post("/api/signals/refresh", json=body).json()
    assert r1[0]["id"] == r2[0]["id"]

    listed = client.get("/api/signals").json()
    assert len(listed) == 1


def test_refresh_signals_by_watchlist(client):
    client.post("/api/watchlists", json={"name": "sig-test", "symbols": ["AAPL", "MSFT", "GOOGL"]})
    resp = client.post(
        "/api/signals/refresh",
        json={"watchlist": "sig-test", "start": "2024-01-01", "end": "2024-12-31", "window": 20},
    )
    assert resp.status_code == 200
    assert len(resp.json()) == 3  # 3 choose 2


def test_refresh_signals_unknown_watchlist_404(client):
    resp = client.post("/api/signals/refresh", json={"watchlist": "nope"})
    assert resp.status_code == 404


def test_list_signals_filters_by_status(client):
    client.post(
        "/api/signals/refresh",
        json={"pairs": [["KO", "PEP"]], "start": "2023-01-01", "end": "2024-06-30", "window": 20},
    )
    all_signals = client.get("/api/signals").json()
    status = all_signals[0]["status"]

    filtered = client.get("/api/signals", params={"status": status}).json()
    assert all(s["status"] == status for s in filtered)

    other_status = "invalidated" if status != "invalidated" else "closed"
    filtered_empty = client.get("/api/signals", params={"status": other_status}).json()
    assert filtered_empty == []
