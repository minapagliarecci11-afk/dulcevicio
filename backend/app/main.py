import os
from contextlib import asynccontextmanager
from pathlib import Path
from fastapi import FastAPI, Depends, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.staticfiles import StaticFiles
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.config import settings
from app.db.database import engine, Base, SessionLocal
from app.dependencies import get_db
import app.models  # Asegura el registro de todos los modelos (Producto, Usuario, Pedido, ItemPedido, SolicitudRevocacion)

from app.routers.auth import router as auth_router
from app.routers.productos import router as productos_router
from app.routers.pedidos import router as pedidos_router
from app.routers.usuarios import router as usuarios_router
from app.schemas.pedido import ArrepentimientoRequest
from app.seed import cargar_seed_desde_json
from app.services import pedido_service

# Crear tablas en base de datos si no existen
Base.metadata.create_all(bind=engine)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Inicializa tablas y carga idempotente de usuarios/productos al arrancar el servidor."""
    if not os.environ.get("PYTEST_CURRENT_TEST"):
        Base.metadata.create_all(bind=engine)
        db = SessionLocal()
        try:
            cargar_seed_desde_json(db)
        except Exception as exc:
            db.rollback()
            print(f"Aviso en carga inicial automática: {exc}")
        finally:
            db.close()
    yield


app = FastAPI(
    title=settings.PROJECT_NAME,
    description="""
    ## API Comercial Dulce Vicio 🍰
    Pastelería artesanal orientada a jóvenes de 12 a 20 años.
    
    ### Módulos Principales:
    - **Catálogo de Productos:** Consulta pública, gestión administrativa protegida y subida segura de imágenes.
    - **Autenticación & Ley 25.326:** Registro con consentimiento, emisión y renovación de tokens JWT Bearer, perfil y derechos ARCO.
    - **Checkout Transaccional de Pedidos:** Validación de stock, cálculo de importes con base de datos y control de integridad.
    - **Defensa del Consumidor & Arrepentimiento:** Conforme a **Ley Nacional N° 24.240**, **Res. 424/2020** y **Disposición 954/2025**.
    """,
    version="1.0.0",
    lifespan=lifespan,
)

# Compresión GZip para respuestas >= 1000 bytes
app.add_middleware(GZipMiddleware, minimum_size=1000)

# Configurar middleware de CORS (permite Vercel producción, previews *.vercel.app y desarrollo local)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.origins,
    allow_origin_regex=settings.CORS_ORIGIN_REGEX,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class StaticConCache(StaticFiles):
    """Subclase de StaticFiles que agrega Cache-Control inmutable de 30 días en respuestas 200."""

    async def get_response(self, path: str, scope):
        response = await super().get_response(path, scope)
        if response.status_code == 200:
            response.headers["Cache-Control"] = "public, max-age=2592000, immutable"
        return response


# Montaje seguro de carpetas estáticas con caché para imágenes subidas y demo
Path("uploads/productos").mkdir(parents=True, exist_ok=True)
BASE_APP_DIR = Path(__file__).resolve().parent
UPLOADS_DIR = BASE_APP_DIR.parent / "uploads"
(UPLOADS_DIR / "productos").mkdir(parents=True, exist_ok=True)
DEMO_DIR = BASE_APP_DIR / "static" / "demo"
DEMO_DIR.mkdir(parents=True, exist_ok=True)

app.mount("/static", StaticConCache(directory=str(UPLOADS_DIR)), name="static")
app.mount("/demo", StaticConCache(directory=str(DEMO_DIR)), name="demo")

# Incluir routers modulares
app.include_router(auth_router)
app.include_router(productos_router)
app.include_router(pedidos_router)
app.include_router(usuarios_router)


@app.get("/", tags=["General"])
def read_root():
    return {
        "marca": "Dulce Vicio",
        "eslogan": "El gusto artesanal que le debíamos a la ciudad 🍰✨",
        "redes": {
            "instagram": "@dulcevicio.pasteleria",
            "tiktok": "@dulcevicio_oficial"
        },
        "docs_url": "/docs",
        "endpoints": {
            "auth": "/auth",
            "productos": "/productos",
            "pedidos": "/pedidos",
            "usuarios": "/usuarios",
            "arrepentimiento_publico": "/api/arrepentimiento",
            "defensa_consumidor": "/api/ley-24240"
        },
        "normativas": {
            "ley_24240": "Defensa del Consumidor (Botón de Arrepentimiento)",
            "disp_954_2025": "Código único de revocación y restitución de stock",
            "ley_25326": "Protección de Datos Personales (Derechos ARCO)"
        }
    }


@app.get("/salud", tags=["General"])
def salud(db: Session = Depends(get_db)):
    """Verifica que la API y la conexión a la base de datos respondan correctamente."""
    db.execute(text("SELECT 1"))
    return {"estado": "ok", "base": "ok"}


@app.post("/api/arrepentimiento", status_code=status.HTTP_201_CREATED, tags=["Defensa del Consumidor - Ley 24.240"])
@app.post("/arrepentimiento", status_code=status.HTTP_201_CREATED, include_in_schema=False)
def procesar_arrepentimiento_publico(
    solicitud: ArrepentimientoRequest,
    db: Session = Depends(get_db),
):
    """
    Botón de Arrepentimiento público conforme al Art. 34 de la Ley 24.240,
    la Resolución 424/2020 y la Disposición 954/2025.
    Permite solicitar la revocación sin requerir autenticación previa, restituyendo stock
    si el pedido corresponde y sin revelar si un número de pedido inexistente existe o no.
    """
    return pedido_service.procesar_arrepentimiento_publico(
        db=db,
        pedido_id=solicitud.pedido_id,
        email=solicitud.email,
        motivo=solicitud.motivo,
    )


@app.get("/api/ley-24240", tags=["Defensa del Consumidor - Ley 24.240"])
def obtener_info_ley_24240():
    """
    Información legal exigida por la Ley 24.240 de Defensa del Consumidor en Argentina.
    """
    return {
        "ley": "Ley Nacional N° 24.240 de Defensa del Consumidor (República Argentina)",
        "organismo_control": "Dirección Nacional de Defensa del Consumidor y Arbitraje del Consumo",
        "derechos_fundamentales": {
            "art_4_informacion": "El consumidor tiene derecho a ser provisto en forma cierta, clara y detallada de todo lo relacionado con las características de los productos que adquiere y las condiciones de su comercialización.",
            "art_8_bis_trato_digno": "Los proveedores deberán garantizar condiciones de atención y trato digno y equitativo a los consumidores y usuarios.",
            "art_10_ter_bajas": "El consumidor puede rescindir la compra o servicio por el mismo medio en que fue contratado.",
            "art_34_revocacion": "En ventas por medios postales o electrónicos, el consumidor tiene el derecho de revocar la aceptación durante el plazo de DIEZ (10) días corridos contados a partir de la fecha en que se entregue el bien o se celebre el contrato.",
            "res_424_2020": "Disposición obligatoria del Botón de Arrepentimiento de manera visible y accesible en la página de inicio.",
            "disp_954_2025": "Emisión inmediata de código identificador y reversión transaccional sin penalidades."
        }
    }
