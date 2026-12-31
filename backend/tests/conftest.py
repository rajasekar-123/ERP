import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient

from app.core import ratelimit
from app.db import session as dbsession
from app.db.base import Base
import app.models  # noqa: F401
from app.main import create_app

PW = "Str0ngPassword!"


@pytest_asyncio.fixture
async def client(tmp_path):
    ratelimit.reset()
    engine = dbsession.init_engine(f"sqlite+aiosqlite:///{tmp_path/'t.db'}")
    async with engine.begin() as c:
        await c.run_sync(Base.metadata.create_all)
    app = create_app()
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        yield ac
    await engine.dispose()


async def register(client, company, email, name="Admin User"):
    r = await client.post("/api/v1/auth/register-company", json={
        "company_name": company, "admin_name": name, "email": email, "password": PW})
    assert r.status_code == 201, r.text
    return r.json()


def auth(tokens):
    return {"Authorization": f"Bearer {tokens['access_token']}"}


@pytest_asyncio.fixture
async def two_tenants(client):
    a = await register(client, "Acme Manufacturing", "admin@acme.example.com")
    b = await register(client, "Globex Retail", "admin@globex.example.com")
    return a, b
