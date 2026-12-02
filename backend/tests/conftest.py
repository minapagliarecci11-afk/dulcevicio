import os

os.environ.setdefault("DATABASE_URL", "sqlite://")
os.environ.setdefault("SECRET_KEY", "solo-para-tests")

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

import app.models  # noqa: F401 - Asegura el registro de todos los modelos
from app.db.database import Base
from app.dependencies import get_db
from app.main import app
from app.models.pedidos import Usuario
from app.models.producto import Producto
from tests.ayudantes import registrar, token_de

SQLALCHEMY_TEST_URL = "sqlite://"

engine = create_engine(
    SQLALCHEMY_TEST_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


@pytest.fixture()
def db_session():
    Base.metadata.create_all(bind=engine)
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()
        Base.metadata.drop_all(bind=engine)


@pytest.fixture()
def client(db_session):
    def override_get_db():
        try:
            yield db_session
        finally:
            pass

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()


@pytest.fixture()
def cliente(client):
    email = "cliente.test@dulcevicio.com"
    password = "password123"
    resp = registrar(client, nombre="Cliente Test", email=email, password=password, acepto_tratamiento=True)
    assert resp.status_code == 201, resp.text
    token = token_de(client, email=email, password=password)
    return {
        "usuario": resp.json(),
        "email": email,
        "password": password,
        "token": token,
        "headers": {"Authorization": f"Bearer {token}"},
    }


@pytest.fixture()
def admin(client, db_session):
    email = "admin.test@dulcevicio.com"
    password = "adminpassword123"
    resp = registrar(client, nombre="Admin Test", email=email, password=password, acepto_tratamiento=True)
    assert resp.status_code == 201, resp.text
    usuario = db_session.query(Usuario).filter(Usuario.email == email).first()
    usuario.rol = "admin"
    db_session.commit()
    token = token_de(client, email=email, password=password)
    return {
        "usuario": resp.json(),
        "email": email,
        "password": password,
        "token": token,
        "headers": {"Authorization": f"Bearer {token}"},
    }


@pytest.fixture()
def producto(db_session):
    prod = Producto(
        nombre="Tiramisú Artesanal",
        precio_final=4500.0,
        cuotas_cantidad=3,
        cuotas_valor=1500.0,
        garantia_meses=1,
        stock=2,
        descripcion="Postre artesanal con mascarpone y café espresso.",
        imagen_url="/demo/tiramisu.jpg",
        categoria="Postres Fríos",
    )
    db_session.add(prod)
    db_session.commit()
    db_session.refresh(prod)
    return prod
