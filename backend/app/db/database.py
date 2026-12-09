import os
from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base
from app.core.config import normalizar_database_url, settings

load_dotenv()

# Lee DATABASE_URL desde variables de entorno y normaliza postgres:// -> postgresql:// (Neon SSL)
SQLALCHEMY_DATABASE_URL = normalizar_database_url(os.getenv("DATABASE_URL") or settings.DATABASE_URL)

# connect_args es necesario únicamente para SQLite
connect_args = {"check_same_thread": False} if SQLALCHEMY_DATABASE_URL.startswith("sqlite") else {}

engine = create_engine(
    SQLALCHEMY_DATABASE_URL,
    connect_args=connect_args,
    pool_pre_ping=True,
    pool_recycle=300,
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

