from app.models.pedidos import Usuario
from app.models.producto import Producto
from app.seed import cargar_seed_desde_json


def test_cargar_seed_desde_json_es_idempotente_y_actualiza_rol(db_session):
    # Pre-crear un usuario existente con rol distinto para validar actualización de rol y hashed_password
    usuario_previo = Usuario(
        nombre="Admin Previo",
        email="minapagliarecci@iresm.edu.ar",
        telefono="1234",
        hashed_password="hash-viejo-invalido",
        rol="cliente",
        acepto_tratamiento=True,
        activo=True,
    )
    db_session.add(usuario_previo)
    db_session.commit()

    resumen_1 = cargar_seed_desde_json(db_session)
    assert resumen_1["usuarios_actualizados"] == 1
    assert resumen_1["usuarios_creados"] == 6
    assert resumen_1["productos_creados"] == 9

    db_session.refresh(usuario_previo)
    assert usuario_previo.rol == "admin"
    assert usuario_previo.hashed_password.startswith("$2b$")

    # Segunda corrida debe ser idempotente (sin duplicar usuarios ni productos)
    total_usuarios = db_session.query(Usuario).count()
    total_productos = db_session.query(Producto).count()
    assert total_usuarios == 7
    assert total_productos == 9

    resumen_2 = cargar_seed_desde_json(db_session)
    assert resumen_2["usuarios_creados"] == 0
    assert resumen_2["productos_creados"] == 0
    assert db_session.query(Usuario).count() == total_usuarios
    assert db_session.query(Producto).count() == total_productos
