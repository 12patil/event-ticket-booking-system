"""
Test configuration and shared fixtures.

All fixtures are function-scoped. Each test:
  1. Gets its own AsyncSession from the shared engine.
  2. After the test completes, a separate cleanup engine truncates all tables.

Using function scope throughout avoids the event-loop mismatch that occurs
when session-scoped SQLAlchemy async engines share a connection with
function-scoped tests under pytest-asyncio.
"""
import uuid
from datetime import datetime, timedelta, timezone
from typing import AsyncGenerator

import pytest_asyncio
import pytest
from httpx import AsyncClient, ASGITransport
from sqlalchemy import text
from sqlalchemy.ext.asyncio import (
    AsyncSession,
    create_async_engine,
    async_sessionmaker,
)

from app.main import app
from app.database import Base, get_db
from app.core.config import settings
from app.core.security import hash_password, create_access_token
from app.models.user import User
from app.models.event import Event

# ---------------------------------------------------------------------------
# Two engines: one for the tests themselves, one for teardown TRUNCATE.
# Both are function-scoped (created fresh per test module run) so they share
# the same event loop as the test.
# ---------------------------------------------------------------------------
DATABASE_URL = settings.DATABASE_URL


def make_engine():
    return create_async_engine(DATABASE_URL, echo=False)


# ---------------------------------------------------------------------------
# One-time table creation — runs before the first test in the session.
# We do this synchronously via psycopg2 so we don't create async objects
# on a session-scoped loop.
# ---------------------------------------------------------------------------
def pytest_configure(config):
    """Create tables synchronously before any test runs."""
    import psycopg2
    from sqlalchemy import create_engine as sync_create_engine
    from app.database import Base

    sync_url = DATABASE_URL.replace("postgresql+asyncpg", "postgresql")
    engine = sync_create_engine(sync_url, echo=False)
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    engine.dispose()


# ---------------------------------------------------------------------------
# Function-scoped DB session
# ---------------------------------------------------------------------------
@pytest_asyncio.fixture
async def db_session() -> AsyncGenerator[AsyncSession, None]:
    """Fresh AsyncSession per test; truncates all tables on teardown."""
    engine = make_engine()
    factory = async_sessionmaker(engine, expire_on_commit=False)
    async with factory() as session:
        yield session
    await engine.dispose()

    # Cleanup: separate engine so we don't reuse an in-use connection
    cleanup_engine = make_engine()
    async with cleanup_engine.begin() as conn:
        await conn.execute(
            text("TRUNCATE TABLE bookings, events, users RESTART IDENTITY CASCADE")
        )
    await cleanup_engine.dispose()


@pytest_asyncio.fixture
async def client(db_session: AsyncSession) -> AsyncGenerator[AsyncClient, None]:
    """httpx AsyncClient wired to FastAPI with the test session injected."""
    async def override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = override_get_db
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        yield ac
    app.dependency_overrides.clear()


# ---------------------------------------------------------------------------
# User fixtures
# ---------------------------------------------------------------------------
@pytest_asyncio.fixture
async def admin_user(db_session: AsyncSession) -> User:
    user = User(
        id=str(uuid.uuid4()),
        email=f"admin_{uuid.uuid4().hex[:6]}@test.com",
        full_name="Test Admin",
        hashed_password=hash_password("adminpass"),
        is_admin=True,
    )
    db_session.add(user)
    await db_session.commit()
    await db_session.refresh(user)
    return user


@pytest_asyncio.fixture
async def regular_user(db_session: AsyncSession) -> User:
    user = User(
        id=str(uuid.uuid4()),
        email=f"user_{uuid.uuid4().hex[:6]}@test.com",
        full_name="Test User",
        hashed_password=hash_password("userpass"),
        is_admin=False,
    )
    db_session.add(user)
    await db_session.commit()
    await db_session.refresh(user)
    return user


@pytest_asyncio.fixture
async def another_user(db_session: AsyncSession) -> User:
    user = User(
        id=str(uuid.uuid4()),
        email=f"other_{uuid.uuid4().hex[:6]}@test.com",
        full_name="Another User",
        hashed_password=hash_password("otherpass"),
        is_admin=False,
    )
    db_session.add(user)
    await db_session.commit()
    await db_session.refresh(user)
    return user


@pytest.fixture
def admin_token(admin_user: User) -> str:
    return create_access_token({"sub": admin_user.id, "is_admin": True})


@pytest.fixture
def user_token(regular_user: User) -> str:
    return create_access_token({"sub": regular_user.id, "is_admin": False})


@pytest.fixture
def another_user_token(another_user: User) -> str:
    return create_access_token({"sub": another_user.id, "is_admin": False})


@pytest_asyncio.fixture
async def sample_event(db_session: AsyncSession) -> Event:
    event = Event(
        id=str(uuid.uuid4()),
        event_code=f"EVT-{uuid.uuid4().hex[:6].upper()}",
        name="Sample Concert",
        venue="City Arena",
        category="concert",
        event_datetime=datetime.now(timezone.utc) + timedelta(days=30),
        ticket_price=500.00,
        seats_available=100,
    )
    db_session.add(event)
    await db_session.commit()
    await db_session.refresh(event)
    return event
