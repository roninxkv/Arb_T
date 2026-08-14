def _chain(client, symbol="AAPL", as_of="2024-06-03"):
    return client.get("/api/options/chain", params={"symbol": symbol, "as_of": as_of}).json()


def test_get_catalog_lists_all_ten_strategies(client):
    resp = client.get("/api/strategies/catalog")
    assert resp.status_code == 200
    names = {entry["name"] for entry in resp.json()}
    assert names == {
        "vertical_spread", "straddle", "strangle", "butterfly", "iron_condor",
        "collar", "covered_call", "cash_secured_put", "calendar_spread", "diagonal_spread",
    }


def test_build_vertical_spread(client):
    chain = _chain(client)
    exp = chain["expirations"][0]
    strikes = sorted({c["strike"] for c in chain["contracts"] if c["expiration"] == exp})
    body = {
        "symbol": "AAPL",
        "strategy": "vertical_spread",
        "as_of": "2024-06-03",
        "expiration": exp,
        "strikes": {"long_strike": strikes[6], "short_strike": strikes[8]},
        "option_type": "call",
    }
    resp = client.post("/api/strategies/build", json=body)
    assert resp.status_code == 200
    result = resp.json()
    assert result["strategy"] == "vertical_spread"
    assert result["strategy_type"] == "relative_value"
    assert len(result["legs"]) == 2
    assert len(result["payoff_at_expiration"]) > 0


def test_build_iron_condor(client):
    chain = _chain(client)
    exp = chain["expirations"][0]
    strikes = sorted({c["strike"] for c in chain["contracts"] if c["expiration"] == exp})
    body = {
        "symbol": "AAPL",
        "strategy": "iron_condor",
        "as_of": "2024-06-03",
        "expiration": exp,
        "strikes": {
            "put_long_strike": strikes[2],
            "put_short_strike": strikes[4],
            "call_short_strike": strikes[8],
            "call_long_strike": strikes[10],
        },
    }
    resp = client.post("/api/strategies/build", json=body)
    assert resp.status_code == 200
    result = resp.json()
    assert len(result["legs"]) == 4
    assert result["max_profit"] is not None
    assert result["max_loss"] is not None


def test_build_calendar_spread_uses_two_expirations(client):
    chain = _chain(client)
    exp, far_exp = chain["expirations"][0], chain["expirations"][1]
    strikes = sorted({c["strike"] for c in chain["contracts"] if c["expiration"] == exp})
    body = {
        "symbol": "AAPL",
        "strategy": "calendar_spread",
        "as_of": "2024-06-03",
        "near_expiration": exp,
        "far_expiration": far_exp,
        "strikes": {"strike": strikes[6]},
        "option_type": "call",
    }
    resp = client.post("/api/strategies/build", json=body)
    assert resp.status_code == 200
    result = resp.json()
    expirations = {leg["expiration"] for leg in result["legs"]}
    assert expirations == {exp, far_exp}


def test_build_missing_required_strike_400(client):
    chain = _chain(client)
    exp = chain["expirations"][0]
    body = {
        "symbol": "AAPL",
        "strategy": "vertical_spread",
        "as_of": "2024-06-03",
        "expiration": exp,
        "strikes": {"long_strike": 100},
        "option_type": "call",
    }
    resp = client.post("/api/strategies/build", json=body)
    assert resp.status_code == 400


def test_build_unknown_symbol_data_gap_400(client):
    body = {
        "symbol": "AAPL",
        "strategy": "straddle",
        "as_of": "2024-06-03",
        "expiration": "1999-01-01",
        "strikes": {"strike": 100},
    }
    resp = client.post("/api/strategies/build", json=body)
    assert resp.status_code == 400
