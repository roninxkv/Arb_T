def test_get_pair_analysis_returns_full_shape(client):
    resp = client.get(
        "/api/pairs/analyze",
        params={
            "symbol_a": "KO",
            "symbol_b": "PEP",
            "start": "2024-01-01",
            "end": "2024-06-30",
            "window": 20,
        },
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["symbol_a"] == "KO"
    assert body["symbol_b"] == "PEP"
    assert len(body["prices_a"]) == len(body["prices_b"])
    assert len(body["prices_a"]) > 0
    assert -1.0 <= body["correlation"] <= 1.0
    assert isinstance(body["hedge_ratio"], float)
    assert len(body["zscore"]) == len(body["spread"]) - body["window"] + 1
    for stat_key in ("cointegration", "adf_on_spread", "half_life"):
        stat = body[stat_key]
        assert set(["result", "interpretation", "statistics", "significance", "warnings", "assumptions"]).issubset(
            stat
        )


def test_get_pair_analysis_rejects_same_symbol(client):
    resp = client.get(
        "/api/pairs/analyze", params={"symbol_a": "AAPL", "symbol_b": "aapl"}
    )
    assert resp.status_code == 400


def test_get_pair_analysis_rejects_invalid_range(client):
    resp = client.get(
        "/api/pairs/analyze",
        params={"symbol_a": "AAPL", "symbol_b": "MSFT", "start": "2024-06-01", "end": "2024-01-01"},
    )
    assert resp.status_code == 400


def test_get_pair_analysis_is_deterministic(client):
    params = {"symbol_a": "XOM", "symbol_b": "CVX", "start": "2024-01-01", "end": "2024-04-01"}
    r1 = client.get("/api/pairs/analyze", params=params).json()
    r2 = client.get("/api/pairs/analyze", params=params).json()
    assert r1 == r2
