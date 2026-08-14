def test_risk_dashboard_no_positions(client):
    resp = client.get("/api/risk/dashboard")
    assert resp.status_code == 200
    body = resp.json()
    assert body["gross_exposure"] == 0
    assert body["net_exposure"] == 0
    assert body["portfolio_beta"] is None
    assert any("no open positions" in w for w in body["warnings"])


def test_risk_dashboard_with_position(client):
    client.post("/api/paper/orders", json={"symbol": "AAPL", "side": "buy", "quantity": 10})
    resp = client.get("/api/risk/dashboard")
    assert resp.status_code == 200
    body = resp.json()
    assert body["gross_exposure"] > 0
    assert body["concentration"]["max_weight"] == 1.0
    assert body["portfolio_beta"] is not None
    assert body["portfolio_volatility"] is not None
    assert body["var_95"] is not None
    assert body["var_95"]["result"] > 0
    assert body["neutrality"] is not None
    assert len(body["equity_curve"]) >= 1


def test_risk_dashboard_short_lookback_warns_instead_of_crashing(client):
    client.post("/api/paper/orders", json={"symbol": "AAPL", "side": "buy", "quantity": 10})
    resp = client.get("/api/risk/dashboard", params={"lookback_days": 20})
    assert resp.status_code == 200
    body = resp.json()
    assert body["portfolio_beta"] is None
    assert any("return observations" in w for w in body["warnings"])


def test_risk_dashboard_two_positions_concentration_split(client):
    client.post("/api/paper/orders", json={"symbol": "AAPL", "side": "buy", "quantity": 10})
    client.post("/api/paper/orders", json={"symbol": "MSFT", "side": "buy", "quantity": 10})
    resp = client.get("/api/risk/dashboard")
    body = resp.json()
    assert set(body["concentration"]["weights"].keys()) == {"AAPL", "MSFT"}
    assert body["concentration"]["max_weight"] < 1.0


def test_risk_dashboard_isolated_by_account(client):
    client.post("/api/paper/orders", params={"account": "alice"}, json={"symbol": "AAPL", "side": "buy", "quantity": 10})
    alice = client.get("/api/risk/dashboard", params={"account": "alice"}).json()
    bob = client.get("/api/risk/dashboard", params={"account": "bob"}).json()
    assert alice["gross_exposure"] > 0
    assert bob["gross_exposure"] == 0
