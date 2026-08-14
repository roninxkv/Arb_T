import pytest


def test_get_portfolio_creates_default_account(client):
    resp = client.get("/api/paper/portfolio")
    assert resp.status_code == 200
    body = resp.json()
    assert body["cash"] == 100_000.0
    assert body["initial_cash"] == 100_000.0
    assert body["positions"] == []
    assert body["total_equity"] == 100_000.0


def test_market_order_fills_immediately(client):
    resp = client.post("/api/paper/orders", json={"symbol": "AAPL", "side": "buy", "quantity": 10})
    assert resp.status_code == 201
    body = resp.json()
    assert body["status"] == "filled"
    assert body["fill_price"] is not None

    portfolio = client.get("/api/paper/portfolio").json()
    assert len(portfolio["positions"]) == 1
    assert portfolio["positions"][0]["symbol"] == "AAPL"
    assert portfolio["positions"][0]["quantity"] == 10
    assert portfolio["cash"] < 100_000.0


def test_limit_buy_order_stays_pending_when_price_not_crossed(client):
    resp = client.post(
        "/api/paper/orders",
        json={"symbol": "AAPL", "side": "buy", "quantity": 10, "order_type": "limit", "limit_price": 0.01},
    )
    assert resp.status_code == 201
    assert resp.json()["status"] == "pending"

    portfolio = client.get("/api/paper/portfolio").json()
    assert portfolio["positions"] == []


def test_limit_sell_order_fills_immediately_when_crossed(client):
    client.post("/api/paper/orders", json={"symbol": "AAPL", "side": "buy", "quantity": 10})
    prices = client.get("/api/prices/AAPL").json()
    last_price = prices[-1]["close"]

    resp = client.post(
        "/api/paper/orders",
        json={
            "symbol": "AAPL",
            "side": "sell",
            "quantity": 5,
            "order_type": "limit",
            # a sell limit fills once market price >= limit_price, so a limit
            # well below market is an easy floor to clear immediately.
            "limit_price": last_price * 0.1,
        },
    )
    assert resp.status_code == 201
    assert resp.json()["status"] == "filled"


def test_process_pending_returns_empty_when_nothing_crosses(client):
    client.post(
        "/api/paper/orders",
        json={"symbol": "AAPL", "side": "buy", "quantity": 10, "order_type": "limit", "limit_price": 0.01},
    )
    resp = client.post("/api/paper/orders/process-pending")
    assert resp.status_code == 200
    assert resp.json() == []


def test_sell_without_existing_position_opens_short(client):
    resp = client.post("/api/paper/orders", json={"symbol": "MSFT", "side": "sell", "quantity": 5})
    assert resp.status_code == 201
    assert resp.json()["status"] == "filled"

    portfolio = client.get("/api/paper/portfolio").json()
    position = next(p for p in portfolio["positions"] if p["symbol"] == "MSFT")
    assert position["quantity"] == -5


def test_cancel_pending_order(client):
    order = client.post(
        "/api/paper/orders",
        json={"symbol": "AAPL", "side": "buy", "quantity": 10, "order_type": "limit", "limit_price": 0.01},
    ).json()
    resp = client.post(f"/api/paper/orders/{order['id']}/cancel")
    assert resp.status_code == 200
    assert resp.json()["status"] == "cancelled"

    resp2 = client.post(f"/api/paper/orders/{order['id']}/cancel")
    assert resp2.status_code == 400


def test_cancel_filled_order_fails(client):
    order = client.post("/api/paper/orders", json={"symbol": "AAPL", "side": "buy", "quantity": 10}).json()
    resp = client.post(f"/api/paper/orders/{order['id']}/cancel")
    assert resp.status_code == 400


def test_round_trip_at_same_price_returns_to_original_cash(client):
    # both fills happen "today" against the same deterministic mock quote,
    # so a full round trip nets to exactly zero realized P&L.
    client.post("/api/paper/orders", json={"symbol": "AAPL", "side": "buy", "quantity": 10})
    client.post("/api/paper/orders", json={"symbol": "AAPL", "side": "sell", "quantity": 10})
    after = client.get("/api/paper/portfolio").json()
    assert after["positions"] == []
    assert after["cash"] == pytest.approx(100_000.0)
    assert after["total_realized_pnl"] == pytest.approx(0.0)


def test_invalid_quantity_400(client):
    resp = client.post("/api/paper/orders", json={"symbol": "AAPL", "side": "buy", "quantity": -1})
    assert resp.status_code == 400


def test_invalid_side_422(client):
    resp = client.post("/api/paper/orders", json={"symbol": "AAPL", "side": "hold", "quantity": 1})
    assert resp.status_code == 422


def test_limit_order_without_limit_price_400(client):
    resp = client.post(
        "/api/paper/orders", json={"symbol": "AAPL", "side": "buy", "quantity": 1, "order_type": "limit"}
    )
    assert resp.status_code == 400


def test_list_orders_returns_newest_first(client):
    client.post("/api/paper/orders", json={"symbol": "AAPL", "side": "buy", "quantity": 1})
    client.post("/api/paper/orders", json={"symbol": "MSFT", "side": "buy", "quantity": 1})
    orders = client.get("/api/paper/orders").json()
    assert len(orders) == 2
    assert orders[0]["symbol"] == "MSFT"


def test_separate_named_accounts_are_isolated(client):
    client.post("/api/paper/orders", params={"account": "alice"}, json={"symbol": "AAPL", "side": "buy", "quantity": 5})
    alice = client.get("/api/paper/portfolio", params={"account": "alice"}).json()
    bob = client.get("/api/paper/portfolio", params={"account": "bob"}).json()
    assert len(alice["positions"]) == 1
    assert bob["positions"] == []
    assert bob["cash"] == 100_000.0
