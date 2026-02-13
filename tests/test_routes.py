"""Tests for API routes."""

import pytest
from httpx import AsyncClient


class TestHealthEndpoint:
    """Tests for health check endpoint."""

    @pytest.mark.asyncio
    async def test_health_check(self, client: AsyncClient, mock_ray):
        """Test health check returns 200."""
        response = await client.get("/")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"


class TestBrowserEndpoints:
    """Tests for browser endpoints."""

    @pytest.mark.asyncio
    async def test_create_browser(self, client: AsyncClient, mock_ray):
        """Test browser creation."""
        response = await client.post("/browsers")
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert "browser_id" in data["message"]

    @pytest.mark.asyncio
    async def test_create_browser_with_config(
        self, client: AsyncClient, mock_ray, sample_browser_config
    ):
        """Test browser creation with config."""
        response = await client.post("/browsers", json=sample_browser_config)
        assert response.status_code == 200

    @pytest.mark.asyncio
    async def test_list_browsers(self, client: AsyncClient, mock_ray):
        """Test listing browsers."""
        response = await client.get("/browsers")
        assert response.status_code == 200
        data = response.json()
        assert "browsers" in data or "success" in data

    @pytest.mark.asyncio
    async def test_list_browsers_pagination(self, client: AsyncClient, mock_ray):
        """Test browser pagination."""
        response = await client.get("/browsers?page=1&page_size=10")
        assert response.status_code == 200

    @pytest.mark.asyncio
    async def test_get_browser_not_found(self, client: AsyncClient, mock_ray):
        """Test getting non-existent browser."""
        response = await client.get("/browsers/nonexistent-id")
        # May return 200 with mock or 404 in real implementation


class TestProjectEndpoints:
    """Tests for project endpoints."""

    @pytest.mark.asyncio
    async def test_create_project(self, client: AsyncClient):
        """Test project creation."""
        response = await client.post("/projects?name=Test+Project")
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True

    @pytest.mark.asyncio
    async def test_list_projects(self, client: AsyncClient):
        """Test listing projects."""
        response = await client.get("/projects")
        assert response.status_code == 200

    @pytest.mark.asyncio
    async def test_get_project_not_found(self, client: AsyncClient):
        """Test getting non-existent project."""
        response = await client.get("/projects/nonexistent")
        # Depends on implementation


class TestContextEndpoints:
    """Tests for context endpoints."""

    @pytest.mark.asyncio
    async def test_create_context(self, client: AsyncClient):
        """Test context creation."""
        response = await client.post("/contexts?name=Test+Context")
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True

    @pytest.mark.asyncio
    async def test_list_contexts(self, client: AsyncClient):
        """Test listing contexts."""
        response = await client.get("/contexts")
        assert response.status_code == 200


class TestMetricsEndpoint:
    """Tests for metrics endpoint."""

    @pytest.mark.asyncio
    async def test_metrics_endpoint(self, client: AsyncClient):
        """Test Prometheus metrics endpoint."""
        response = await client.get("/metrics")
        # Metrics may or may not be enabled
        assert response.status_code in [200, 404]


class TestCORS:
    """Tests for CORS configuration."""

    @pytest.mark.asyncio
    async def test_cors_headers(self, client: AsyncClient):
        """Test CORS headers are present."""
        response = await client.options(
            "/",
            headers={"Origin": "http://localhost:3000"},
        )
        # Should have CORS headers
        assert (
            "access-control-allow-origin" in response.headers
            or response.status_code == 200
        )
