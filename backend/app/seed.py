"""
Script de precarga idempotente para Dulce Vicio.
Ejecutar desde backend/ con:
    python -m app.seed
Variables de entorno opcionales/requeridas para administrador:
    SEED_ADMIN_EMAIL
    SEED_ADMIN_PASSWORD
"""
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.security import hash_password
from app.db.database import Base, SessionLocal, engine
import app.models  # noqa: F401 - Registra todos los modelos en Base.metadata
from app.models.pedidos import Usuario
from app.models.producto import Producto

SEED_JSON_PATH = Path(__file__).resolve().parent.parent / "seed_data.json"

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

PRODUCTOS_INICIALES = [
    {
        "nombre": "Tiramisú",
        "precio_final": 4500.0,
        "cuotas_cantidad": 3,
        "cuotas_valor": 1500.0,
        "garantia_meses": 1,
        "stock": 20,
        "descripcion": "Clásico postre italiano reversionado: capas de vainillas artesanales embebidas en café espresso especial, crema sedosa de mascarpone y lluvia de cacao amargo 100%.",
        "imagen_url": "/demo/tiramisu.jpg",
        "categoria": "Postres Fríos",
    },
    {
        "nombre": "Brownie",
        "precio_final": 3000.0,
        "cuotas_cantidad": 3,
        "cuotas_valor": 1000.0,
        "garantia_meses": 1,
        "stock": 35,
        "descripcion": "El brownie más fudgy y chocolatoso de la ciudad. Crocante por fuera, húmedo por dentro, con trozos de nueces tostadas y chocolate semiamargo derretido.",
        "imagen_url": "/demo/brownie.jpg",
        "categoria": "Chocolatería",
    },
    {
        "nombre": "Chocotorta",
        "precio_final": 4000.0,
        "cuotas_cantidad": 3,
        "cuotas_valor": 1333.33,
        "garantia_meses": 1,
        "stock": 25,
        "descripcion": "La reina de los cumpleaños argentinos: galletitas de chocolate humedecidas en leche chocolatada, intercaladas con la combinación perfecta de dulce de leche repostero y queso crema.",
        "imagen_url": "/demo/chocotorta.jpg",
        "categoria": "Favoritos Argentinos",
    },
    {
        "nombre": "Turrón de Quaker",
        "precio_final": 4500.0,
        "cuotas_cantidad": 3,
        "cuotas_valor": 1500.0,
        "garantia_meses": 1,
        "stock": 18,
        "descripcion": "Pura nostalgia y sabor casero. Avena tostada crocante, manteca de primera calidad, cacao intenso y dulce de leche entre capas de galletitas crocantes.",
        "imagen_url": "/demo/turron_quaker.jpg",
        "categoria": "Favoritos Argentinos",
    },
    {
        "nombre": "Budín de Pan",
        "precio_final": 2500.0,
        "cuotas_cantidad": 3,
        "cuotas_valor": 833.33,
        "garantia_meses": 1,
        "stock": 15,
        "descripcion": "Elaborado con receta de la abuela, pan brioche de masa madre, toque de ralladura de naranja y vainilla bourbon, bañado en caramelo rubio brillante.",
        "imagen_url": "/demo/budin_de_pan.jpg",
        "categoria": "Postres Tradicionales",
    },
    {
        "nombre": "Flan",
        "precio_final": 3000.0,
        "cuotas_cantidad": 3,
        "cuotas_valor": 1000.0,
        "garantia_meses": 1,
        "stock": 22,
        "descripcion": "Flan casero extra cremoso de huevos de campo, cocido a baño maría lento. Acompañado de caramelo dorado y opción de dulce de leche repostero.",
        "imagen_url": "/demo/flan.jpg",
        "categoria": "Postres Tradicionales",
    },
    {
        "nombre": "Cookie",
        "precio_final": 2500.0,
        "cuotas_cantidad": 3,
        "cuotas_valor": 833.33,
        "garantia_meses": 1,
        "stock": 50,
        "descripcion": "Cookie estilo New York gigante (180g), centro suave y derretido repleto de chips de chocolate con leche y escamas de sal marina.",
        "imagen_url": "/demo/cookie.svg",
        "categoria": "Cookies & Bocados",
    },
]


def _parse_datetime(valor: Optional[str]) -> Optional[datetime]:
    if not valor:
        return None
    if isinstance(valor, datetime):
        return valor
    return datetime.fromisoformat(valor)


def sincronizar_secuencias_postgres(db: Session) -> None:
    """Ajusta las secuencias SERIAL/IDENTITY en PostgreSQL tras inserciones con ID explícito."""
    if not db.bind or db.bind.dialect.name != "postgresql":
        return
    for tabla in ("usuarios", "productos"):
        db.execute(
            text(
                f"SELECT setval(pg_get_serial_sequence('{tabla}', 'id'), "
                f"COALESCE((SELECT MAX(id) FROM {tabla}), 1), "
                f"(SELECT COUNT(*) > 0 FROM {tabla}))"
            )
        )


def cargar_seed_desde_json(db: Session, json_path: Path = SEED_JSON_PATH) -> dict:
    """
    Carga de manera idempotente usuarios y productos desde backend/seed_data.json.
    - Usuarios: si el email no existe lo inserta completo; si ya existe actualiza rol y hashed_password.
    - Productos: inserta los que no existan respetando campos y estado activo.
    - PostgreSQL: sincroniza secuencias de IDs con setval.
    """
    resumen = {"usuarios_creados": 0, "usuarios_actualizados": 0, "productos_creados": 0}
    if not json_path.exists():
        return resumen

    with open(json_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    for u in data.get("usuarios", []):
        email = u["email"]
        existente = db.query(Usuario).filter(Usuario.email == email).first()
        if existente:
            existente.rol = u["rol"]
            existente.hashed_password = u["hashed_password"]
            resumen["usuarios_actualizados"] += 1
        else:
            id_valor = u.get("id")
            id_ocupado = (
                db.query(Usuario).filter(Usuario.id == id_valor).first() is not None
                if id_valor is not None
                else True
            )
            campos = {
                "nombre": u["nombre"],
                "email": email,
                "telefono": u.get("telefono"),
                "hashed_password": u["hashed_password"],
                "rol": u["rol"],
                "acepto_tratamiento": bool(u.get("acepto_tratamiento", True)),
                "fecha_consentimiento": _parse_datetime(u.get("fecha_consentimiento")),
                "activo": bool(u.get("activo", True)),
                "fecha_baja": _parse_datetime(u.get("fecha_baja")),
            }
            if not id_ocupado:
                campos["id"] = id_valor
            db.add(Usuario(**campos))
            resumen["usuarios_creados"] += 1

    db.flush()

    for p in data.get("productos", []):
        id_valor = p.get("id")
        por_id = db.query(Producto).filter(Producto.id == id_valor).first() if id_valor is not None else None
        por_nombre = (
            db.query(Producto).filter(Producto.nombre == p["nombre"]).first()
            if p.get("activo", True)
            else None
        )
        if por_id or por_nombre:
            continue

        campos_prod = {
            "nombre": p["nombre"],
            "precio_final": p["precio_final"],
            "cuotas_cantidad": p.get("cuotas_cantidad", 1),
            "cuotas_valor": p.get("cuotas_valor", 0.0),
            "garantia_meses": p.get("garantia_meses", 1),
            "stock": p.get("stock", 0),
            "descripcion": p.get("descripcion"),
            "imagen_url": p.get("imagen_url"),
            "categoria": p.get("categoria", "Pastelería"),
            "activo": bool(p.get("activo", True)),
        }
        if id_valor is not None:
            campos_prod["id"] = id_valor
        db.add(Producto(**campos_prod))
        resumen["productos_creados"] += 1

    db.flush()
    sincronizar_secuencias_postgres(db)
    db.commit()
    return resumen


def seed() -> None:
    """Ejecuta la precarga idempotente desde seed_data.json y variables de entorno."""
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        resumen = cargar_seed_desde_json(db)
        print(f"Seed JSON: {resumen}")

        admin_email = os.environ.get("SEED_ADMIN_EMAIL", "").strip()
        admin_password = os.environ.get("SEED_ADMIN_PASSWORD", "")

        if admin_email and admin_password:
            admin_existente = db.query(Usuario).filter(Usuario.email == admin_email).first()
            if not admin_existente:
                admin = Usuario(
                    nombre="Administrador Dulce Vicio",
                    email=admin_email,
                    telefono=None,
                    hashed_password=hash_password(admin_password),
                    rol="admin",
                    acepto_tratamiento=True,
                    fecha_consentimiento=datetime.now(timezone.utc),
                    activo=True,
                )
                db.add(admin)
                print(f"+ Administrador creado: {admin_email}")
            else:
                print(f"~ Administrador existente (sin cambios): {admin_email}")
        else:
            print("! SEED_ADMIN_EMAIL / SEED_ADMIN_PASSWORD no configurados; se omite creación adicional.")

        for datos_prod in PRODUCTOS_INICIALES:
            existente = db.query(Producto).filter(Producto.nombre == datos_prod["nombre"]).first()
            if not existente:
                db.add(Producto(**datos_prod))
                print(f"+ Producto creado: {datos_prod['nombre']} -> {datos_prod['imagen_url']}")
            else:
                print(f"~ Producto existente (sin duplicar): {datos_prod['nombre']}")

        db.commit()
        print("Seed idempotente finalizado correctamente.")
    except Exception as exc:
        db.rollback()
        print(f"Error durante el seed: {exc}")
        raise
    finally:
        db.close()


if __name__ == "__main__":
    seed()
