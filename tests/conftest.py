"""Test fixtures for pytest."""

import asyncio
from typing import AsyncGenerator, Generator
from unittest.mock import AsyncMock, MagicMock

import pytest
from httpx import AsyncClient, ASGITransport
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker

from app.main import app
from app.database import Base, get_db
from app.models import StealthLevel, ProxyProtocol


# Test database URL
TEST_DATABASE_URL = "sqlite+aiosqlite:///:memory:"

test_engine = create_async_engine(TEST_DATABASE_URL, echo=False)
TestSessionLocal = async_sessionmaker(
    test_engine,
    class_=AsyncSession,
    expire_on_commit=False,
)


@pytest.fixture(scope="session")
def event_loop() -> Generator:
    """Create event loop for async tests."""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()


@pytest.fixture
async def db_session() -> AsyncGenerator[AsyncSession, None]:
    """Create test database session."""
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    async with TestSessionLocal() as session:
        yield session

    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)


@pytest.fixture
async def client(db_session: AsyncSession) -> AsyncGenerator[AsyncClient, None]:
    """Create test client with database override."""

    async def override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = override_get_db

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac

    app.dependency_overrides.clear()


@pytest.fixture
def mock_ray():
    """Mock Ray functions."""
    import app.service as service_module

    # Store original functions
    original_is_initialized = service_module.ray.is_initialized
    original_cluster_resources = service_module.ray.cluster_resources
    original_available_resources = service_module.ray.available_resources
    original_list_actors = service_module.list_actors
    original_get_actor = service_module.ray.get_actor

    # Mock
    service_module.ray.is_initialized = MagicMock(return_value=True)
    service_module.ray.cluster_resources = MagicMock(
        return_value={"CPU": 8.0, "memory": 16000000000.0}
    )
    service_module.ray.available_resources = MagicMock(
        return_value={"CPU": 4.0, "memory": 8000000000.0}
    )
    service_module.list_actors = MagicMock(return_value=[])
    service_module.ray.get_actor = MagicMock(side_effect=ValueError("Actor not found"))

    yield

    # Restore
    service_module.ray.is_initialized = original_is_initialized
    service_module.ray.cluster_resources = original_cluster_resources
    service_module.ray.available_resources = original_available_resources
    service_module.list_actors = original_list_actors
    service_module.ray.get_actor = original_get_actor


@pytest.fixture
def sample_browser_config() -> dict:
    """Sample browser configuration."""
    return {
        "viewport_width": 1920,
        "viewport_height": 1080,
        "headless": True,
        "stealth": "basic",
        "timeout": 30,
        "max_idle_seconds": 300,
    }


@pytest.fixture
def sample_proxy_config() -> dict:
    """Sample proxy configuration."""
    return {
        "enabled": True,
        "host": "proxy.example.com",
        "port": 8080,
        "username": "user",
        "password": "pass",
        "protocol": "http",
    }
