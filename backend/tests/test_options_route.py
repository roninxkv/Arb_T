def test_get_option_chain(client):
    resp = client.get("/api/options/chain", params={"symbol": "AAPL", "as_of": "2024-06-03"})
    assert resp.status_code == 200
    body = resp.json()
    assert body["symbol"] == "AAPL"
    assert body["spot"] > 0
    assert len(body["contracts"]) > 0
    c = body["contracts"][0]
    assert set(["strike", "option_type", "bid", "ask", "mid", "moneyness", "intrinsic_value", "breakeven"]).issubset(c)


def test_get_option_chain_single_expiration(client):
    full = client.get("/api/options/chain", params={"symbol": "AAPL", "as_of": "2024-06-03"}).json()
    expiration = full["expirations"][0]
    resp = client.get(
        "/api/options/chain",
        params={"symbol": "AAPL", "as_of": "2024-06-03", "expiration": expiration},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["expirations"] == [expiration]


def test_get_option_chain_is_deterministic(client):
    params = {"symbol": "MSFT", "as_of": "2024-06-03"}
    r1 = client.get("/api/options/chain", params=params).json()
    r2 = client.get("/api/options/chain", params=params).json()
    assert r1 == r2
