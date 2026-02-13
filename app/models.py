"""
Data models for BrowserStation.
Uses OOP principles: inheritance, dataclasses, validators, and proper encapsulation.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Optional, Any

from pydantic import BaseModel, Field, field_validator, computed_field


# ============= Enums =============


class StealthLevel(str, Enum):
    """Stealth mode levels for browser anti-detection."""

    OFF = "off"
    BASIC = "basic"
    ADVANCED = "advanced"


class BrowserState(str, Enum):
    """Browser instance states."""

    PENDING = "PENDING"
    ALIVE = "ALIVE"
    DEAD = "DEAD"


class ProxyProtocol(str, Enum):
    """Supported proxy protocols."""

    HTTP = "http"
    HTTPS = "https"
    SOCKS5 = "socks5"


class RecordingFormat(str, Enum):
    """Video recording formats."""

    MP4 = "mp4"
    WEBM = "webm"


# ============= Pydantic Models (for API) =============


class ProxyConfigModel(BaseModel):
    """Pydantic model for proxy configuration."""

    enabled: bool = False
    host: Optional[str] = None
    port: Optional[int] = Field(None, ge=1, le=65535)
    username: Optional[str] = None
    password: Optional[str] = None
    protocol: ProxyProtocol = ProxyProtocol.HTTP


class ExtensionConfigModel(BaseModel):
    """Pydantic model for extension configuration."""

    enabled: bool = False
    crx_url: Optional[str] = None
    extension_id: Optional[str] = None


class RecordingConfigModel(BaseModel):
    """Pydantic model for recording configuration."""

    enabled: bool = False
    format: RecordingFormat = RecordingFormat.MP4
    fps: int = Field(30, ge=1, le=60)


class BrowserConfigModel(BaseModel):
    """Pydantic model for browser configuration."""

    viewport_width: int = Field(1920, ge=100, le=7680)
    viewport_height: int = Field(1080, ge=100, le=4320)
    user_agent: Optional[str] = None
    headless: bool = True
    timeout: int = Field(30, ge=1, le=300)
    max_idle_seconds: int = Field(300, ge=30, le=3600)

    stealth: StealthLevel = StealthLevel.BASIC
    proxy: Optional[ProxyConfigModel] = None
    extension: Optional[ExtensionConfigModel] = None
    recording: Optional[RecordingConfigModel] = None

    context_id: Optional[str] = None
    project_id: Optional[str] = None

    locale: str = "en-US"
    timezone: str = "America/New_York"
    timezone_offset: int = Field(-12, ge=-12, le=14)

    vendor: str = "Google Inc."
    platform: str = "Win32"
    hardware_concurrency: int = Field(8, ge=1, le=64)
    device_memory: int = Field(8, ge=1, le=128)

    disable_web_security: bool = False
    ignore_https_errors: bool = True
    default_navigation_timeout: int = Field(30000, ge=1000, le=300000)


# ============= Data Transfer Objects =============


class ActorInfo(BaseModel):
    """Response when creating a browser."""

    browser_id: str
    proxy_url: str
    context_id: Optional[str] = None
    project_id: Optional[str] = None


class BrowserInfo(BaseModel):
    """Browser information response."""

    browser_id: str
    pod_ip: str
    websocket_url: Optional[str] = None
    chrome_ready: bool
    created_at: Optional[datetime] = None
    project_id: Optional[str] = None
    recording_url: Optional[str] = None
    context_id: Optional[str] = None


class BrowserStatus(BaseModel):
    """Browser status response."""

    browser_id: str
    status: str


class BrowserList(BaseModel):
    """Paginated browser list."""

    browsers: list[dict]
    total: int
    page: int = 1
    page_size: int = 20


class UsageStats(BaseModel):
    """Usage statistics."""

    browser_id: str
    user_id: Optional[str] = None
    created_at: datetime
    ended_at: Optional[datetime] = None
    duration_seconds: int = 0
    cpu_seconds: float = 0.0


class UserStats(BaseModel):
    """User aggregated statistics."""

    user_id: str
    total_browsers: int
    active_browsers: int
    total_usage_seconds: int
    total_cpu_seconds: float


class ProjectModel(BaseModel):
    """Project model."""

    project_id: str
    name: str
    created_at: datetime
    default_stealth: StealthLevel = StealthLevel.BASIC
    default_context: Optional[str] = None


class ProjectList(BaseModel):
    """Project list response."""

    projects: list[dict]
    total: int


class BrowserContextModel(BaseModel):
    """Browser context model."""

    context_id: str
    name: Optional[str] = None
    created_at: datetime
    storage_state: Optional[dict] = None
    cookies: Optional[list[dict]] = None
    origin: Optional[str] = None


class ContextList(BaseModel):
    """Context list response."""

    contexts: list[dict]
    total: int


# ============= Base Response Classes =============


class BaseResponse(BaseModel):
    """Base response with common fields."""

    success: bool = True
    message: Optional[str] = None


class HealthResponse(BaseModel):
    """Health check response."""

    status: str
    ray_status: bool
    browsers: dict
    cluster: dict
    available: dict


class ErrorResponse(BaseModel):
    """Error response."""

    error: str
    detail: Optional[str] = None
    code: Optional[str] = None


# ============= Builder Pattern =============


class BrowserConfigBuilder:
    """
    Fluent builder for browser configuration.
    Provides a clean API for constructing complex configs.
    """

    def __init__(self):
        self._config = BrowserConfigModel()

    def viewport(self, width: int, height: int) -> BrowserConfigBuilder:
        """Set viewport dimensions."""
        self._config.viewport_width = width
        self._config.viewport_height = height
        return self

    def user_agent(self, ua: str) -> BrowserConfigBuilder:
        """Set custom user agent."""
        self._config.user_agent = ua
        return self

    def headless(self, enabled: bool = True) -> BrowserConfigBuilder:
        """Set headless mode."""
        self._config.headless = enabled
        return self

    def stealth(self, level: StealthLevel) -> BrowserConfigBuilder:
        """Set stealth level."""
        self._config.stealth = level
        return self

    def proxy(
        self,
        host: str,
        port: int,
        username: Optional[str] = None,
        password: Optional[str] = None,
        protocol: ProxyProtocol = ProxyProtocol.HTTP,
    ) -> BrowserConfigBuilder:
        """Configure proxy."""
        self._config.proxy = ProxyConfigModel(
            enabled=True,
            host=host,
            port=port,
            username=username,
            password=password,
            protocol=protocol,
        )
        return self

    def recording(self, fps: int = 30) -> BrowserConfigBuilder:
        """Enable recording."""
        self._config.recording = RecordingConfigModel(enabled=True, fps=fps)
        return self

    def context(self, context_id: str) -> BrowserConfigBuilder:
        """Set context for session persistence."""
        self._config.context_id = context_id
        return self

    def project(self, project_id: str) -> BrowserConfigBuilder:
        """Set project."""
        self._config.project_id = project_id
        return self

    def locale(self, locale: str) -> BrowserConfigBuilder:
        """Set locale."""
        self._config.locale = locale
        return self

    def timezone(self, timezone: str, offset: int) -> BrowserConfigBuilder:
        """Set timezone."""
        self._config.timezone = timezone
        self._config.timezone_offset = offset
        return self

    def build(self) -> BrowserConfigModel:
        """Build the configuration."""
        return self._config.model_copy()
