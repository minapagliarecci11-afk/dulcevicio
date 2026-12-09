from app.core.config import Settings, normalizar_database_url


def test_salud_responde_con_la_base(client):
    resp = client.get("/salud")
    assert resp.status_code == 200
    assert resp.json() == {"estado": "ok", "base": "ok"}


def test_normalizar_database_url_neon():
    url_postgres = "postgres://user:pass@ep-test-123.us-east-2.aws.neon.tech/neondb"
    assert (
        normalizar_database_url(url_postgres)
        == "postgresql://user:pass@ep-test-123.us-east-2.aws.neon.tech/neondb?sslmode=require"
    )
    url_con_ssl = "postgresql://user:pass@ep-test-123.us-east-2.aws.neon.tech/neondb?sslmode=require"
    assert normalizar_database_url(url_con_ssl) == url_con_ssl


def test_cors_incluye_frontend_url_y_localhost(monkeypatch):
    monkeypatch.setenv("FRONTEND_URL", "https://mi-tienda-ejemplo.invalid/")
    cfg = Settings()
    assert "https://mi-tienda-ejemplo.invalid" in cfg.origins
    assert "https://dulcevicio-theta.vercel.app" in cfg.origins
    assert "http://localhost:5173" in cfg.origins


def test_cors_headers_en_respuesta_vercel(client):
    for origin in ("https://dulcevicio-theta.vercel.app", "https://dulcevicio-git-main-test.vercel.app"):
        resp = client.get("/productos", headers={"Origin": origin})
        assert resp.status_code == 200
        assert resp.headers.get("access-control-allow-origin") == origin
        assert resp.headers.get("access-control-allow-credentials") == "true"


