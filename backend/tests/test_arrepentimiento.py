from tests.ayudantes import cuerpo_pedido


def test_arrepentimiento_sin_sesion(client, cliente, producto):
    resp_compra = client.post(
        "/pedidos/",
        json=cuerpo_pedido(producto.id, cantidad=1),
        headers=cliente["headers"],
    )
    assert resp_compra.status_code == 201
    pedido_id = resp_compra.json()["id"]
    assert client.get(f"/productos/{producto.id}").json()["stock"] == 1

    # Solicitud pública sin headers Authorization en /arrepentimiento
    resp_arr = client.post(
        "/arrepentimiento",
        json={"pedido_id": pedido_id, "email": cliente["email"]},
    )
    assert resp_arr.status_code == 201
    data = resp_arr.json()
    assert data.get("codigo", "").startswith("ARR-")
    assert data.get("codigo_tramite", "").startswith("ARR-")

    # El stock debe haberse restituido de 1 a 2
    assert client.get(f"/productos/{producto.id}").json()["stock"] == 2


def test_arrepentimiento_no_revela(client):
    for ruta in ("/arrepentimiento", "/api/arrepentimiento"):
        resp = client.post(
            ruta,
            json={"pedido_id": 99999, "email": "nadie@dulcevicio.com"},
        )
        assert resp.status_code == 201
        data = resp.json()
        assert data.get("codigo", "").startswith("ARR-")
        assert data.get("codigo_tramite", "").startswith("ARR-")
