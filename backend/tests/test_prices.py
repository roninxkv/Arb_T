def test_get_prices_returns_bars(client):
    resp = client.get(
        "/api/prices/AAPL", params={"start": "2024-01-01", "end": "2024-01-31"}
    )
    assert resp.status_code == 200
    bars = resp.json()
    assert len(bars) > 0
    first = bars[0]
    assert set(["ts", "open", "high", "low", "close", "volume", "source"]).issubset(first)
    assert first["high"] >= first["low"]


def test_get_prices_invalid_range(client):
    resp = client.get(
        "/api/prices/AAPL", params={"start": "2024-02-01", "end": "2024-01-01"}
    )
    assert resp.status_code == 400


def test_get_prices_is_deterministic(client):
    params = {"start": "2024-01-01", "end": "2024-01-10"}
    r1 = client.get("/api/prices/MSFT", params=params).json()
    r2 = client.get("/api/prices/MSFT", params=params).json()
    assert r1 == r2
