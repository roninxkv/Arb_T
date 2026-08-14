def test_create_backtest_and_get_it(client):
    resp = client.post(
        "/api/backtests",
        json={
            "symbol_a": "KO",
            "symbol_b": "PEP",
            "start": "2023-01-01",
            "end": "2024-06-30",
            "window": 20,
        },
    )
    assert resp.status_code == 201
    body = resp.json()
    assert body["symbol_a"] == "KO"
    assert body["symbol_b"] == "PEP"
    assert "sharpe" in body["metrics"]
    assert len(body["equity_curve"]) > 0

    fetched = client.get(f"/api/backtests/{body['id']}")
    assert fetched.status_code == 200
    assert fetched.json()["id"] == body["id"]


def test_list_backtests_returns_summaries(client):
    client.post(
        "/api/backtests",
        json={"symbol_a": "AAPL", "symbol_b": "MSFT", "start": "2023-01-01", "end": "2024-06-30"},
    )
    resp = client.get("/api/backtests")
    assert resp.status_code == 200
    body = resp.json()
    assert len(body) == 1
    assert "metrics" in body[0]
    assert "equity_curve" not in body[0]


def test_create_backtest_rejects_same_symbol(client):
    resp = client.post("/api/backtests", json={"symbol_a": "AAPL", "symbol_b": "aapl"})
    assert resp.status_code == 400


def test_get_backtest_404(client):
    assert client.get("/api/backtests/999").status_code == 404
