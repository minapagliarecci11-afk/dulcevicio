"""
Script de precarga idempotente para Dulce Vicio.
Ejecutar desde backend/ con:
    python -m app.seed
Variables de entorno opcionales/requeridas para administrador:
    SEED_ADMIN_EMAIL
    SEED_ADMIN_PASSWORD
"""
import os
import sys
from datetime import datetime, timezone

from app.core.security import hash_password
from app.db.database import Base, SessionLocal, engine
import app.models  # noqa: F401 - Registra todos los modelos en Base.metadata
from app.models.pedidos import Usuario
from app.models.producto import Producto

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


def seed() -> None:
    """Ejecuta la precarga idempotente de administrador y productos demo."""
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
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
            print("! SEED_ADMIN_EMAIL / SEED_ADMIN_PASSWORD no configurados; se omite creación de admin.")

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
