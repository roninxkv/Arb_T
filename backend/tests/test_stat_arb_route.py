import pytest


def test_post_pca(client):
    resp = client.post(
        "/api/stat-arb/pca",
        json={"symbols": ["AAPL", "MSFT", "GOOGL", "SPY", "QQQ"], "start": "2024-01-01", "end": "2024-12-31"},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert len(body["explained_variance_ratio"]) == body["n_components"]
    assert len(body["factor_returns"]) > 0


def test_post_pca_requires_two_symbols_400(client):
    resp = client.post("/api/stat-arb/pca", json={"symbols": ["AAPL"]})
    assert resp.status_code == 400


def test_post_kalman_hedge(client):
    resp = client.post(
        "/api/stat-arb/kalman-hedge",
        json={"symbol_a": "KO", "symbol_b": "PEP", "start": "2024-01-01", "end": "2024-12-31"},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["symbol_a"] == "KO"
    assert len(body["points"]) > 0
    assert body["current_beta"] == pytest.approx(body["points"][-1]["beta"])


def test_post_basket_hedge(client):
    resp = client.post(
        "/api/stat-arb/basket-hedge",
        json={
            "target_symbol": "AAPL",
            "basket_symbols": ["MSFT", "GOOGL", "SPY"],
            "start": "2024-01-01",
            "end": "2024-12-31",
        },
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["target_symbol"] == "AAPL"
    assert set(body["basket_symbols"]) == {"MSFT", "GOOGL", "SPY"}
    assert len(body["spread"]) > 0


def test_get_vol_relative_value_default_universe(client):
    resp = client.get("/api/stat-arb/vol-relative-value", params={"as_of": "2024-06-03"})
    assert resp.status_code == 200
    body = resp.json()
    assert len(body["results"]) >= 2
    spreads = [r["iv_minus_rv"] for r in body["results"]]
    assert spreads == sorted(spreads)


def test_get_vol_relative_value_explicit_symbols(client):
    resp = client.get(
        "/api/stat-arb/vol-relative-value", params={"symbols": "AAPL,MSFT,GOOGL", "as_of": "2024-06-03"}
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["universe"] == ["AAPL", "GOOGL", "MSFT"]


def test_stat_arb_endpoints_invalid_range_400(client):
    resp = client.post(
        "/api/stat-arb/pca",
        json={"symbols": ["AAPL", "MSFT"], "start": "2024-06-01", "end": "2024-01-01"},
    )
    assert resp.status_code == 400
