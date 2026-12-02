def registrar(
    client,
    nombre: str = "Sofía Martínez",
    email: str = "sofia@dulcevicio.com",
    password: str = "clave1234",
    acepto_tratamiento: bool = True,
    telefono: str | None = "+54 11 5555-0000",
):
    payload = {
        "nombre": nombre,
        "email": email,
        "password": password,
        "telefono": telefono,
        "acepto_tratamiento": acepto_tratamiento,
    }
    return client.post("/auth/register", json=payload)


def token_de(client, email: str, password: str) -> str:
    resp = client.post("/auth/login", data={"username": email, "password": password})
    assert resp.status_code == 200, f"Login falló: {resp.status_code} {resp.text}"
    return resp.json()["access_token"]


def cuerpo_pedido(producto_id: int, cantidad: int = 1) -> dict:
    return {"items": [{"producto_id": producto_id, "cantidad": cantidad}]}
