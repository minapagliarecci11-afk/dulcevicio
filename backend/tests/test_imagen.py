def test_archivo_trampa_da_415(client, admin, producto):
    archivo_trampa = ("trampa.png", b"esto es texto plano, no es un png real", "image/png")
    resp = client.post(
        f"/productos/{producto.id}/imagen",
        files={"archivo": archivo_trampa},
        headers=admin["headers"],
    )
    assert resp.status_code == 415


def test_cliente_no_puede_subir_imagen(client, cliente, producto):
    png_valido = (
        "valido.png",
        b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01\x08\x06\x00\x00\x00\x1f\x15c4",
        "image/png",
    )
    resp = client.post(
        f"/productos/{producto.id}/imagen",
        files={"archivo": png_valido},
        headers=cliente["headers"],
    )
    assert resp.status_code == 403


def test_sin_sesion_no_puede_subir_imagen(client, producto):
    png_valido = (
        "valido.png",
        b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01\x08\x06\x00\x00\x00\x1f\x15c4",
        "image/png",
    )
    resp = client.post(
        f"/productos/{producto.id}/imagen",
        files={"archivo": png_valido},
    )
    assert resp.status_code == 401
