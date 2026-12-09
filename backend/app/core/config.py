import json
import os
from typing import List, Union
from dotenv import load_dotenv
from pydantic_settings import BaseSettings, SettingsConfigDict

load_dotenv()


def normalizar_database_url(url: str) -> str:
    """Normaliza postgres:// a postgresql:// y asegura sslmode=require en Neon."""
    raw = (url or "").strip() or "sqlite:///./ecommerce.db"
    if raw.startswith("postgres://"):
        raw = "postgresql://" + raw[len("postgres://"):]
    if raw.startswith("postgresql://") and "neon.tech" in raw and "sslmode=" not in raw:
        sep = "&" if "?" in raw else "?"
        raw = f"{raw}{sep}sslmode=require"
    return raw


class Settings(BaseSettings):
    PROJECT_NAME: str = "Dulce Vicio - Pastelería Artesanal API"
    DATABASE_URL: str = normalizar_database_url(os.getenv("DATABASE_URL", "sqlite:///./ecommerce.db"))
    FRONTEND_URL: str = "https://dulcevicio-theta.vercel.app"
    CORS_ORIGINS: Union[str, List[str]] = (
        "https://dulcevicio-theta.vercel.app,"
        "http://localhost:5173,"
        "http://localhost:3000,"
        "http://localhost:5500,"
        "http://127.0.0.1:5500,"
        "http://localhost:8000,"
        "http://127.0.0.1:8000"
    )
    CORS_ORIGIN_REGEX: str = r"^https://([a-zA-Z0-9-]+\.)*vercel\.app$"
    
    # Configuración de Seguridad y JWT
    SECRET_KEY: str = "dulce-vicio-secret-key-super-segura-2026-cambiar-en-produccion"
    ALGORITHM: str = "HS256"
    ACCESS_MIN: int = 30
    REFRESH_MIN: int = 60 * 24 * 7  # 7 días en minutos

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )

    @property
    def database_url_normalizada(self) -> str:
        return normalizar_database_url(os.getenv("DATABASE_URL") or self.DATABASE_URL)

    @property
    def origins(self) -> List[str]:
        """
        Procesa CORS_ORIGINS, FRONTEND_URL y el origen local http://localhost:5173,
        retornando una lista limpia y sin duplicados.
        """
        base_origins: List[str] = []
        if isinstance(self.CORS_ORIGINS, list):
            base_origins = [str(o).strip().rstrip("/") for o in self.CORS_ORIGINS if str(o).strip()]
        elif isinstance(self.CORS_ORIGINS, str):
            val = self.CORS_ORIGINS.strip()
            if val.startswith("[") and val.endswith("]"):
                try:
                    parsed = json.loads(val)
                    if isinstance(parsed, list):
                        base_origins = [str(o).strip().rstrip("/") for o in parsed if str(o).strip()]
                except json.JSONDecodeError:
                    base_origins = []
            if not base_origins and val:
                base_origins = [item.strip().rstrip("/") for item in val.split(",") if item.strip()]

        frontend_raw = (os.getenv("FRONTEND_URL") or self.FRONTEND_URL or "").strip()
        if frontend_raw:
            for item in frontend_raw.split(","):
                limpio = item.strip().rstrip("/")
                if limpio and limpio not in base_origins:
                    base_origins.append(limpio)

        for obligatorio in ("https://dulcevicio-theta.vercel.app", "http://localhost:5173"):
            if obligatorio not in base_origins:
                base_origins.append(obligatorio)

        return base_origins


settings = Settings()
