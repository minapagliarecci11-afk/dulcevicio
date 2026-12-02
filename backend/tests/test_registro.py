from tests.ayudantes import registrar


def test_registro_sin_consentimiento_se_rechaza(client):
    resp = registrar(
        client,
        nombre="Sin Consentimiento",
        email="sin.consentimiento@dulcevicio.com",
        password="password123",
        acepto_tratamiento=False,
    )
    assert resp.status_code == 422


def test_registro_con_consentimiento_y_login(client):
    resp = registrar(
        client,
        nombre="Lucía Gómez",
        email="lucia@dulcevicio.com",
        password="password123",
        acepto_tratamiento=True,
    )
    assert resp.status_code == 201
    data = resp.json()
    assert data["email"] == "lucia@dulcevicio.com"
    assert "password" not in data
    assert "hashed_password" not in data

    login_resp = client.post(
        "/auth/login",
        data={"username": "lucia@dulcevicio.com", "password": "password123"},
    )
    assert login_resp.status_code == 200
    tokens = login_resp.json()
    assert "access_token" in tokens
    assert tokens["token_type"] == "bearer"


def test_login_con_clave_incorrecta(client):
    registrar(
        client,
        nombre="Martín Pérez",
        email="martin@dulcevicio.com",
        password="password123",
        acepto_tratamiento=True,
    )
    resp = client.post(
        "/auth/login",
        data={"username": "martin@dulcevicio.com", "password": "clave-erronea"},
    )
    assert resp.status_code == 401
