def test_search_tickers_finds_known_symbol(client):
    resp = client.get("/api/tickers/search", params={"q": "AAPL"})
    assert resp.status_code == 200
    results = resp.json()
    assert any(r["symbol"] == "AAPL" for r in results)


def test_search_tickers_requires_query(client):
    resp = client.get("/api/tickers/search")
    assert resp.status_code == 422


def test_search_tickers_matches_by_name(client):
    resp = client.get("/api/tickers/search", params={"q": "apple"})
    assert resp.status_code == 200
    results = resp.json()
    assert any(r["symbol"] == "AAPL" for r in results)
