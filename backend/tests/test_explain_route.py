def test_explain_signal(client):
    resp = client.post(
        "/api/explain",
        json={"kind": "signal", "data": {"symbol_a": "KO", "symbol_b": "PEP", "status": "watching"}},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["source"] == "template"
    assert "KO/PEP" in body["text"]


def test_explain_real_pair_analysis_end_to_end(client):
    pair = client.get(
        "/api/pairs/analyze",
        params={"symbol_a": "KO", "symbol_b": "PEP", "start": "2024-01-01", "end": "2024-06-30", "window": 20},
    ).json()
    resp = client.post("/api/explain", json={"kind": "pair_breakdown", "data": pair})
    assert resp.status_code == 200
    assert "KO/PEP" in resp.json()["text"]


def test_explain_real_stat_result_end_to_end(client):
    pair = client.get(
        "/api/pairs/analyze",
        params={"symbol_a": "KO", "symbol_b": "PEP", "start": "2024-01-01", "end": "2024-06-30", "window": 20},
    ).json()
    resp = client.post("/api/explain", json={"kind": "stat_test", "data": pair["cointegration"]})
    assert resp.status_code == 200
    assert pair["cointegration"]["interpretation"] in resp.json()["text"]


def test_explain_unknown_kind_422(client):
    resp = client.post("/api/explain", json={"kind": "not_a_kind", "data": {}})
    assert resp.status_code == 422


def test_explain_missing_data_field_422(client):
    resp = client.post("/api/explain", json={"kind": "signal"})
    assert resp.status_code == 422
