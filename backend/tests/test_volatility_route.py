def test_get_volatility_summary(client):
    resp = client.get("/api/volatility/summary", params={"symbol": "AAPL", "as_of": "2024-06-03"})
    assert resp.status_code == 200
    body = resp.json()
    assert body["current_iv"] > 0
    assert body["current_rv"] > 0
    assert body["regime"]["result"] in ("low", "normal", "elevated", "high")


def test_get_term_structure(client):
    resp = client.get("/api/volatility/term-structure", params={"symbol": "AAPL", "as_of": "2024-06-03"})
    assert resp.status_code == 200
    body = resp.json()
    assert len(body["points"]) >= 2
    assert "slope" in body["fit"]["result"]


def test_get_skew_requires_expiration(client):
    resp = client.get("/api/volatility/skew", params={"symbol": "AAPL", "as_of": "2024-06-03"})
    assert resp.status_code == 422


def test_get_skew(client):
    chain = client.get("/api/options/chain", params={"symbol": "AAPL", "as_of": "2024-06-03"}).json()
    expiration = chain["expirations"][0]
    resp = client.get(
        "/api/volatility/skew",
        params={"symbol": "AAPL", "expiration": expiration, "as_of": "2024-06-03"},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["expiration"] == expiration
    assert len(body["points"]) >= 3


def test_get_dispersion_default_basket(client):
    resp = client.get("/api/volatility/dispersion", params={"as_of": "2024-06-03"})
    assert resp.status_code == 200
    body = resp.json()
    assert body["index_symbol"] == "SPY"
    assert 0.0 <= body["fit"]["result"] <= 1.0


def test_get_dispersion_custom_weights(client):
    resp = client.get(
        "/api/volatility/dispersion",
        params={
            "index": "SPY",
            "components": "AAPL,MSFT",
            "weights": "0.6,0.4",
            "as_of": "2024-06-03",
        },
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["weights"] == {"AAPL": 0.6, "MSFT": 0.4}


def test_get_dispersion_mismatched_weights_400(client):
    resp = client.get(
        "/api/volatility/dispersion",
        params={"components": "AAPL,MSFT", "weights": "1.0"},
    )
    assert resp.status_code == 400
