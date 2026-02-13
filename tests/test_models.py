"""Tests for models and data validation."""

import pytest
from pydantic import ValidationError

from app.models import (
    BrowserConfigModel,
    ProxyConfigModel,
    RecordingConfigModel,
    StealthLevel,
    ProxyProtocol,
    RecordingFormat,
)


class TestProxyConfigModel:
    """Tests for proxy configuration model."""

    def test_valid_proxy(self):
        """Test valid proxy configuration."""
        config = ProxyConfigModel(
            enabled=True,
            host="proxy.example.com",
            port=8080,
            protocol=ProxyProtocol.HTTP,
        )
        assert config.enabled is True
        assert config.host == "proxy.example.com"
        assert config.port == 8080

    def test_invalid_port(self):
        """Test invalid port raises error."""
        with pytest.raises(ValidationError):
            ProxyConfigModel(enabled=True, host="proxy.example.com", port=70000)

    def test_proxy_without_host(self):
        """Test proxy without host."""
        config = ProxyConfigModel(enabled=False)
        assert config.enabled is False

    def test_proxy_with_auth(self):
        """Test proxy with authentication."""
        config = ProxyConfigModel(
            enabled=True,
            host="proxy.example.com",
            port=8080,
            username="user",
            password="pass",
        )
        assert config.username == "user"
        assert config.password == "pass"


class TestRecordingConfigModel:
    """Tests for recording configuration model."""

    def test_valid_recording(self):
        """Test valid recording configuration."""
        config = RecordingConfigModel(
            enabled=True,
            format=RecordingFormat.MP4,
            fps=30,
        )
        assert config.enabled is True
        assert config.fps == 30

    def test_invalid_fps(self):
        """Test invalid FPS raises error."""
        with pytest.raises(ValidationError):
            RecordingConfigModel(enabled=True, fps=100)

    def test_default_fps(self):
        """Test default FPS."""
        config = RecordingConfigModel()
        assert config.fps == 30


class TestBrowserConfigModel:
    """Tests for browser configuration model."""

    def test_default_config(self):
        """Test default browser configuration."""
        config = BrowserConfigModel()
        assert config.viewport_width == 1920
        assert config.viewport_height == 1080
        assert config.headless is True
        assert config.stealth == StealthLevel.BASIC

    def test_custom_viewport(self):
        """Test custom viewport."""
        config = BrowserConfigModel(viewport_width=1280, viewport_height=720)
        assert config.viewport_width == 1280
        assert config.viewport_height == 720

    def test_invalid_viewport(self):
        """Test invalid viewport raises error."""
        with pytest.raises(ValidationError):
            BrowserConfigModel(viewport_width=50)

    def test_with_proxy(self):
        """Test browser with proxy."""
        config = BrowserConfigModel(
            proxy=ProxyConfigModel(
                enabled=True,
                host="proxy.example.com",
                port=8080,
            )
        )
        assert config.proxy is not None
        assert config.proxy.enabled is True

    def test_with_recording(self):
        """Test browser with recording."""
        config = BrowserConfigModel(
            recording=RecordingConfigModel(enabled=True, fps=60)
        )
        assert config.recording is not None
        assert config.recording.fps == 60

    def test_locale(self):
        """Test locale setting."""
        config = BrowserConfigModel(locale="en-GB")
        assert config.locale == "en-GB"

    def test_timezone(self):
        """Test timezone setting."""
        config = BrowserConfigModel(timezone="Europe/London", timezone_offset=0)
        assert config.timezone == "Europe/London"
        assert config.timezone_offset == 0


class TestEnums:
    """Tests for enum values."""

    def test_stealth_levels(self):
        """Test stealth level enum."""
        assert StealthLevel.OFF.value == "off"
        assert StealthLevel.BASIC.value == "basic"
        assert StealthLevel.ADVANCED.value == "advanced"

    def test_proxy_protocols(self):
        """Test proxy protocol enum."""
        assert ProxyProtocol.HTTP.value == "http"
        assert ProxyProtocol.HTTPS.value == "https"
        assert ProxyProtocol.SOCKS5.value == "socks5"

    def test_recording_formats(self):
        """Test recording format enum."""
        assert RecordingFormat.MP4.value == "mp4"
        assert RecordingFormat.WEBM.value == "webm"


class TestValidation:
    """Tests for validation rules."""

    def test_timeout_validation(self):
        """Test timeout validation."""
        with pytest.raises(ValidationError):
            BrowserConfigModel(timeout=0)

    def test_idle_timeout_validation(self):
        """Test idle timeout validation."""
        with pytest.raises(ValidationError):
            BrowserConfigModel(max_idle_seconds=10)

    def test_timezone_offset(self):
        """Test timezone offset validation."""
        with pytest.raises(ValidationError):
            BrowserConfigModel(timezone_offset=20)
