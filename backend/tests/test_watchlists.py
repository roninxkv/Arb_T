def test_create_and_get_watchlist(client):
    resp = client.post("/api/watchlists", json={"name": "core", "symbols": ["aapl", "msft", "aapl"]})
    assert resp.status_code == 201
    body = resp.json()
    assert body["name"] == "core"
    assert body["symbols"] == ["AAPL", "MSFT"]

    resp2 = client.get(f"/api/watchlists/{body['id']}")
    assert resp2.status_code == 200
    assert resp2.json()["symbols"] == ["AAPL", "MSFT"]


def test_create_watchlist_requires_name(client):
    resp = client.post("/api/watchlists", json={"name": "  ", "symbols": []})
    assert resp.status_code == 400


def test_create_watchlist_rejects_duplicate_name(client):
    client.post("/api/watchlists", json={"name": "dupe", "symbols": []})
    resp = client.post("/api/watchlists", json={"name": "dupe", "symbols": []})
    assert resp.status_code == 409


def test_get_watchlist_404(client):
    resp = client.get("/api/watchlists/999")
    assert resp.status_code == 404


def test_replace_and_delete_watchlist(client):
    created = client.post("/api/watchlists", json={"name": "swap", "symbols": ["AAPL"]}).json()
    wid = created["id"]

    replaced = client.put(f"/api/watchlists/{wid}", json={"name": "swap", "symbols": ["KO", "PEP"]})
    assert replaced.status_code == 200
    assert replaced.json()["symbols"] == ["KO", "PEP"]

    deleted = client.delete(f"/api/watchlists/{wid}")
    assert deleted.status_code == 204
    assert client.get(f"/api/watchlists/{wid}").status_code == 404


def test_list_watchlists_sorted_by_name(client):
    client.post("/api/watchlists", json={"name": "zeta", "symbols": []})
    client.post("/api/watchlists", json={"name": "alpha", "symbols": []})
    names = [w["name"] for w in client.get("/api/watchlists").json()]
    assert names == sorted(names)


def test_universe_returns_default_symbols_and_sectors(client):
    resp = client.get("/api/universe")
    assert resp.status_code == 200
    body = resp.json()
    assert "AAPL" in body["default_symbols"]
    assert set(body["sectors"]).issuperset({"mega_cap_tech", "energy"})
