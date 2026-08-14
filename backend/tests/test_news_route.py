def test_get_news_by_explicit_symbols(client):
    resp = client.get("/api/news", params={"symbols": "AAPL,MSFT", "since": "2024-05-01"})
    assert resp.status_code == 200
    body = resp.json()
    assert len(body) > 0
    for article in body:
        assert set(article["tickers"]).issubset({"AAPL", "MSFT"})
        assert article["source"] == "mock"


def test_get_news_default_macro_universe(client):
    resp = client.get("/api/news", params={"since": "2024-05-01"})
    assert resp.status_code == 200
    assert len(resp.json()) > 0


def test_get_news_by_pair(client):
    resp = client.get("/api/news", params={"symbol_a": "KO", "symbol_b": "PEP", "since": "2024-05-01"})
    assert resp.status_code == 200
    for article in resp.json():
        assert set(article["tickers"]).issubset({"KO", "PEP"})


def test_get_news_by_watchlist(client):
    created = client.post("/api/watchlists", json={"name": "news-test", "symbols": ["XOM", "CVX"]}).json()
    resp = client.get("/api/news", params={"watchlist_id": created["id"], "since": "2024-05-01"})
    assert resp.status_code == 200
    for article in resp.json():
        assert set(article["tickers"]).issubset({"XOM", "CVX"})


def test_get_news_unknown_watchlist_404(client):
    resp = client.get("/api/news", params={"watchlist_id": 999})
    assert resp.status_code == 404


def test_get_news_is_idempotent_on_repeated_calls(client):
    params = {"symbols": "AAPL", "since": "2024-05-01"}
    r1 = client.get("/api/news", params=params).json()
    r2 = client.get("/api/news", params=params).json()
    assert [a["url"] for a in r1] == [a["url"] for a in r2]


def test_get_news_respects_limit(client):
    resp = client.get("/api/news", params={"since": "2024-01-01", "limit": 3})
    assert resp.status_code == 200
    assert len(resp.json()) <= 3
