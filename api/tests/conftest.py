import os

URL = os.environ.get(
    "TEST_DATABASE_URL",
    "postgresql+asyncpg://postgres:postgres@localhost:54329/itinerary_admin_test",
)
os.environ.update(
    APP_ENV="test",
    DATABASE_URL=URL,
    ADMIN_EMAILS="boss@example.com",
    ADMIN_API_SECRET="test-secret",
    MAIN_API_URL="http://main",
)

import uuid  # noqa: E402
from datetime import timedelta  # noqa: E402

import httpx  # noqa: E402
import pytest  # noqa: E402
from sqlalchemy import text  # noqa: E402
from sqlalchemy.engine import make_url  # noqa: E402
from sqlalchemy.ext.asyncio import create_async_engine  # noqa: E402

from app.db import SessionLocal, engine  # noqa: E402
from app.main import app  # noqa: E402
from app.models import Agency, Base, Membership, User, utcnow  # noqa: E402


@pytest.fixture(scope="session", autouse=True)
async def database():
    url = make_url(URL)
    assert "test" in url.database, "Tests erase their database"
    server = create_async_engine(url.set(database="postgres"), isolation_level="AUTOCOMMIT")
    async with server.connect() as conn:
        if not await conn.scalar(
            text("SELECT 1 FROM pg_database WHERE datname = :n"), {"n": url.database}
        ):
            await conn.execute(text(f'CREATE DATABASE "{url.database}"'))
    await server.dispose()
    async with engine.begin() as conn:
        await conn.execute(text("DROP SCHEMA public CASCADE"))
        await conn.execute(text("CREATE SCHEMA public"))
        await conn.run_sync(Base.metadata.create_all)
    yield
    await engine.dispose()


@pytest.fixture(autouse=True)
async def empty_tables(database):
    yield
    async with engine.begin() as conn:
        for table in reversed(Base.metadata.sorted_tables):
            await conn.execute(table.delete())


@pytest.fixture
async def anyone():
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app),
        base_url="http://test",
        headers={"X-Requested-With": "fetch"},
    ) as c:
        yield c


@pytest.fixture
async def admin(anyone):
    res = await anyone.post("/api/auth/dev-login", json={"email": "boss@example.com"})
    assert res.status_code == 204
    return anyone


async def add(*rows) -> None:
    async with SessionLocal() as db:
        for row in rows:
            db.add(row)
            await db.flush()
        await db.commit()


async def seed_agency(name: str, owner_email: str, **cols) -> uuid.UUID:
    agency = Agency(
        **{"id": uuid.uuid4(), "name": name, "trial_ends_at": utcnow() + timedelta(days=7)} | cols
    )
    user = User(id=uuid.uuid4(), email=owner_email)
    await add(agency, user, Membership(user_id=user.id, agency_id=agency.id, role="owner"))
    return agency.id
