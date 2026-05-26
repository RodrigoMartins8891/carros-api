"""
Integration tests — spins up FastAPI with an in-memory SQLite DB.
"""
import pytest
import pytest_asyncio
from httpx import AsyncClient, ASGITransport
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession

from app.main import app
from app.core.database import get_db, Base
from app.core.security import get_password_hash
from app.models.models import User

TEST_DB_URL = "sqlite+aiosqlite:///:memory:"

test_engine = create_async_engine(TEST_DB_URL, echo=False)
TestSession = async_sessionmaker(test_engine, class_=AsyncSession, expire_on_commit=False)


async def override_get_db():
    async with TestSession() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise


@pytest_asyncio.fixture(autouse=True)
async def setup_db():
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    # Seed admin user
    async with TestSession() as session:
        user = User(
            email="admin@test.com",
            hashed_password=get_password_hash("admin123"),
            is_active=True,
            is_superuser=True,
        )
        session.add(user)
        await session.commit()
    app.dependency_overrides[get_db] = override_get_db
    yield
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
    app.dependency_overrides.clear()


@pytest_asyncio.fixture
async def client():
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as ac:
        yield ac


@pytest_asyncio.fixture
async def auth_headers(client):
    r = await client.post(
        "/api/v1/auth/token",
        data={"username": "admin@test.com", "password": "admin123"},
    )
    assert r.status_code == 200
    token = r.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


# ── Health ────────────────────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_health(client):
    r = await client.get("/health")
    assert r.status_code == 200
    assert r.json()["status"] == "healthy"


# ── Auth ──────────────────────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_login(client):
    r = await client.post(
        "/api/v1/auth/token",
        data={"username": "admin@test.com", "password": "admin123"},
    )
    assert r.status_code == 200
    assert "access_token" in r.json()


@pytest.mark.asyncio
async def test_login_wrong_password(client):
    r = await client.post(
        "/api/v1/auth/token",
        data={"username": "admin@test.com", "password": "wrong"},
    )
    assert r.status_code == 401


# ── Marcas ────────────────────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_create_and_list_marca(client, auth_headers):
    r = await client.post(
        "/api/v1/marcas/", json={"nome_marca": "Toyota"}, headers=auth_headers
    )
    assert r.status_code == 201
    assert r.json()["nome_marca"] == "Toyota"

    r = await client.get("/api/v1/marcas/")
    assert r.status_code == 200
    assert len(r.json()) == 1


@pytest.mark.asyncio
async def test_create_marca_duplicate(client, auth_headers):
    await client.post("/api/v1/marcas/", json={"nome_marca": "Honda"}, headers=auth_headers)
    r = await client.post("/api/v1/marcas/", json={"nome_marca": "Honda"}, headers=auth_headers)
    assert r.status_code == 409


@pytest.mark.asyncio
async def test_delete_marca(client, auth_headers):
    r = await client.post(
        "/api/v1/marcas/", json={"nome_marca": "Fiat"}, headers=auth_headers
    )
    marca_id = r.json()["id"]
    r = await client.delete(f"/api/v1/marcas/{marca_id}", headers=auth_headers)
    assert r.status_code == 204


# ── Modelos ───────────────────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_create_modelo(client, auth_headers):
    r = await client.post("/api/v1/marcas/", json={"nome_marca": "VW"}, headers=auth_headers)
    marca_id = r.json()["id"]

    r = await client.post(
        "/api/v1/modelos/",
        json={"nome": "Golf", "valor_fipe": 90000, "marca_id": marca_id},
        headers=auth_headers,
    )
    assert r.status_code == 201
    assert r.json()["nome"] == "Golf"


@pytest.mark.asyncio
async def test_modelos_frontend_endpoint(client, auth_headers):
    r = await client.post("/api/v1/marcas/", json={"nome_marca": "Ford"}, headers=auth_headers)
    marca_id = r.json()["id"]
    await client.post(
        "/api/v1/modelos/",
        json={"nome": "Ka", "valor_fipe": 45000, "marca_id": marca_id},
        headers=auth_headers,
    )
    r = await client.get("/api/v1/modelos/frontend")
    assert r.status_code == 200
    body = r.json()
    assert "total" in body
    assert "modelos" in body
    assert body["total"] >= 1
    assert "valor_fipe_formatado" in body["modelos"][0]


# ── Carros ────────────────────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_create_carro(client, auth_headers):
    r = await client.post("/api/v1/marcas/", json={"nome_marca": "Chevrolet"}, headers=auth_headers)
    marca_id = r.json()["id"]
    r = await client.post(
        "/api/v1/modelos/",
        json={"nome": "Onix", "valor_fipe": 70000, "marca_id": marca_id},
        headers=auth_headers,
    )
    modelo_id = r.json()["id"]

    r = await client.post(
        "/api/v1/carros/",
        json={
            "modelo_id": modelo_id,
            "ano": 2022,
            "combustivel": "Flex",
            "num_portas": 4,
            "cor": "Branco",
            "quilometragem": 30000,
            "valor_anuncio": 68000,
        },
        headers=auth_headers,
    )
    assert r.status_code == 201
    body = r.json()
    assert body["cor"] == "Branco"
    assert body["modelo"]["nome"] == "Onix"
    assert body["modelo"]["marca"]["nome_marca"] == "Chevrolet"


@pytest.mark.asyncio
async def test_list_carros_paginated(client, auth_headers):
    r = await client.get("/api/v1/carros/?page=1&page_size=10")
    assert r.status_code == 200
    body = r.json()
    assert "total" in body
    assert "items" in body
