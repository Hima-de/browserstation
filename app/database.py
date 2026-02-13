"""
Database models and session management.
Uses SQLAlchemy with async support.
"""

from __future__ import annotations

import os
from datetime import datetime
from typing import Optional

from sqlalchemy import (
    String,
    Integer,
    Boolean,
    DateTime,
    ForeignKey,
    Text,
    JSON,
    Enum as SQLEnum,
    Index,
)
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship
from sqlalchemy.pool import NullPool

from app.models import StealthLevel, ProxyProtocol


# ============= Database Setup =============

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite+aiosqlite:///./browserstation.db")

engine = create_async_engine(
    DATABASE_URL,
    echo=os.getenv("SQL_ECHO", "false").lower() == "true",
    poolclass=NullPool if "sqlite" in DATABASE_URL else None,
)

async_session = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False,
)


async def get_db() -> AsyncSession:
    """Dependency for getting database session."""
    async with async_session() as session:
        yield session


class Base(DeclarativeBase):
    """Base class for all models."""

    pass


# ============= Models =============


class ProjectDB(Base):
    """Project database model."""

    __tablename__ = "projects"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    project_id: Mapped[str] = mapped_column(String(50), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    default_stealth: Mapped[str] = mapped_column(
        SQLEnum(StealthLevel),
        default=StealthLevel.BASIC,
    )
    default_context_id: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow
    )

    browsers: Mapped[list["BrowserDB"]] = relationship(back_populates="project")
    contexts: Mapped[list["ContextDB"]] = relationship(back_populates="project")


class ContextDB(Base):
    """Browser context database model."""

    __tablename__ = "contexts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    context_id: Mapped[str] = mapped_column(String(50), unique=True, index=True)
    name: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    storage_state: Mapped[Optional[JSON]] = mapped_column(JSON, default=dict)
    cookies: Mapped[Optional[JSON]] = mapped_column(JSON, default=list)
    origin: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    project_id: Mapped[Optional[int]] = mapped_column(
        Integer, ForeignKey("projects.id"), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow
    )

    project: Mapped[Optional["ProjectDB"]] = relationship(back_populates="contexts")
    browsers: Mapped[list["BrowserDB"]] = relationship(back_populates="context")


class BrowserDB(Base):
    """Browser instance database model."""

    __tablename__ = "browsers"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    browser_id: Mapped[str] = mapped_column(String(50), unique=True, index=True)
    project_id: Mapped[Optional[int]] = mapped_column(
        Integer, ForeignKey("projects.id"), nullable=True
    )
    context_id: Mapped[Optional[int]] = mapped_column(
        Integer, ForeignKey("contexts.id"), nullable=True
    )
    pod_ip: Mapped[str] = mapped_column(String(50), nullable=False)
    websocket_url: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    chrome_ready: Mapped[bool] = mapped_column(Boolean, default=False)

    # Config stored as JSON
    viewport_width: Mapped[int] = mapped_column(Integer, default=1920)
    viewport_height: Mapped[int] = mapped_column(Integer, default=1080)
    stealth: Mapped[str] = mapped_column(
        SQLEnum(StealthLevel), default=StealthLevel.BASIC
    )
    headless: Mapped[bool] = mapped_column(Boolean, default=True)
    locale: Mapped[str] = mapped_column(String(10), default="en-US")
    timezone: Mapped[str] = mapped_column(String(50), default="America/New_York")

    # Proxy config
    proxy_enabled: Mapped[bool] = mapped_column(Boolean, default=False)
    proxy_host: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    proxy_port: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    proxy_username: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    proxy_password: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    proxy_protocol: Mapped[str] = mapped_column(
        SQLEnum(ProxyProtocol), default=ProxyProtocol.HTTP
    )

    # Recording
    recording_enabled: Mapped[bool] = mapped_column(Boolean, default=False)
    recording_url: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)

    # Usage tracking
    user_id: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    started_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    ended_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    duration_seconds: Mapped[int] = mapped_column(Integer, default=0)
    cpu_seconds: Mapped[float] = mapped_column(Integer, default=0.0)

    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow
    )

    project: Mapped[Optional["ProjectDB"]] = relationship(back_populates="browsers")
    context: Mapped[Optional["ContextDB"]] = relationship(back_populates="browsers")

    __table_args__ = (
        Index("idx_browser_project", "project_id"),
        Index("idx_browser_context", "context_id"),
        Index("idx_browser_user", "user_id"),
        Index("idx_browser_created", "created_at"),
    )


class ApiKeyDB(Base):
    """API key database model."""

    __tablename__ = "api_keys"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    key_hash: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    user_id: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    rate_limit: Mapped[int] = mapped_column(Integer, default=60)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    last_used: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    expires_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)


class UsageLogDB(Base):
    """Usage log for analytics."""

    __tablename__ = "usage_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    browser_id: Mapped[str] = mapped_column(String(50), index=True)
    user_id: Mapped[str] = mapped_column(String(100), index=True)
    action: Mapped[str] = mapped_column(String(50), nullable=False)
    duration_ms: Mapped[int] = mapped_column(Integer, default=0)
    metadata: Mapped[Optional[JSON]] = mapped_column(JSON, default=dict)
    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, index=True
    )


# ============= Database Functions =============


async def init_db():
    """Initialize database tables."""
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


async def drop_db():
    """Drop all database tables."""
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
