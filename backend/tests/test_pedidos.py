from decimal import Decimal
from tests.ayudantes import cuerpo_pedido


def test_compra_descuenta_stock(client, cliente, producto):
    assert producto.stock == 2
    resp = client.post(
        "/pedidos/",
        json=cuerpo_pedido(producto.id, cantidad=1),
        headers=cliente["headers"],
    )
    assert resp.status_code == 201, resp.text
    pedido = resp.json()
    assert pedido["estado"] == "pendiente"
    assert Decimal(str(pedido["total"])) == Decimal("4500.00")

    prod_resp = client.get(f"/productos/{producto.id}")
    assert prod_resp.status_code == 200
    assert prod_resp.json()["stock"] == 1


def test_sin_stock_da_409_y_no_toca_nada(client, cliente, producto):
    assert producto.stock == 2
    resp = client.post(
        "/pedidos/",
        json=cuerpo_pedido(producto.id, cantidad=5),
        headers=cliente["headers"],
    )
    assert resp.status_code == 409

    prod_resp = client.get(f"/productos/{producto.id}")
    assert prod_resp.status_code == 200
    assert prod_resp.json()["stock"] == 2

    mios_resp = client.get("/pedidos/mios", headers=cliente["headers"])
    assert mios_resp.status_code == 200
    assert mios_resp.json() == []


def test_precio_congelado(client, cliente, admin, producto):
    precio_original = Decimal(str(producto.precio_final)).quantize(Decimal("0.01"))
    resp_compra = client.post(
        "/pedidos/",
        json=cuerpo_pedido(producto.id, cantidad=1),
        headers=cliente["headers"],
    )
    assert resp_compra.status_code == 201
    pedido_id = resp_compra.json()["id"]

    resp_edit = client.put(
        f"/productos/{producto.id}",
        json={"precio_final": 9900.0},
        headers=admin["headers"],
    )
    assert resp_edit.status_code == 200

    resp_pedido = client.get(f"/pedidos/{pedido_id}", headers=cliente["headers"])
    assert resp_pedido.status_code == 200
    data = resp_pedido.json()
    assert Decimal(str(data["total"])) == precio_original
    assert Decimal(str(data["items"][0]["precio_unitario"])) == precio_original


def test_comprar_sin_sesion_da_401(client, producto):
    resp = client.post("/pedidos/", json=cuerpo_pedido(producto.id, cantidad=1))
    assert resp.status_code == 401


def test_admin_lista_y_cambia_estado_pedido(client, cliente, admin, producto):
    # Cliente no puede listar todos los pedidos ni cambiar estado
    assert client.get("/pedidos/", headers=cliente["headers"]).status_code == 403

    resp_compra = client.post(
        "/pedidos/",
        json=cuerpo_pedido(producto.id, cantidad=1),
        headers=cliente["headers"],
    )
    assert resp_compra.status_code == 201
    pedido_id = resp_compra.json()["id"]

    resp_lista = client.get("/pedidos/", headers=admin["headers"])
    assert resp_lista.status_code == 200
    assert len(resp_lista.json()) == 1

    # Cambiar a 'listo para entregar'
    resp_listo = client.patch(
        f"/pedidos/{pedido_id}/estado",
        json={"estado": "listo para entregar"},
        headers=admin["headers"],
    )
    assert resp_listo.status_code == 200
    assert resp_listo.json()["estado"] == "listo para entregar"

    # Cambiar a 'cancelado' devuelve stock (de 1 vuelve a 2)
    resp_cancel = client.patch(
        f"/pedidos/{pedido_id}/estado",
        json={"estado": "cancelado"},
        headers=admin["headers"],
    )
    assert resp_cancel.status_code == 200
    assert resp_cancel.json()["estado"] == "cancelado"
    assert client.get(f"/productos/{producto.id}").json()["stock"] == 2


def test_eliminar_producto_con_pedido_historico_hace_borrado_logico(client, cliente, admin, producto):
    # Crear un pedido histórico asociado al producto
    resp_compra = client.post(
        "/pedidos/",
        json=cuerpo_pedido(producto.id, cantidad=1),
        headers=cliente["headers"],
    )
    assert resp_compra.status_code == 201
    pedido_id = resp_compra.json()["id"]

    # El cliente no puede eliminar productos
    assert client.delete(f"/productos/{producto.id}", headers=cliente["headers"]).status_code == 403

    # El admin puede eliminarlo lógicamente aunque tenga pedidos asociados
    resp_del = client.delete(f"/productos/{producto.id}", headers=admin["headers"])
    assert resp_del.status_code in (200, 204)

    # GET /productos ya no debe devolverlo
    lista = client.get("/productos/").json()
    assert all(p["id"] != producto.id for p in lista)

    # El pedido histórico conserva intacto el ítem y su producto
    resp_ped = client.get(f"/pedidos/{pedido_id}", headers=cliente["headers"])
    assert resp_ped.status_code == 200
    assert resp_ped.json()["items"][0]["producto"]["nombre"] == producto.nombre
