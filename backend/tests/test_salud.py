def test_salud_responde_con_la_base(client):
    resp = client.get("/salud")
    assert resp.status_code == 200
    assert resp.json() == {"estado": "ok", "base": "ok"}
