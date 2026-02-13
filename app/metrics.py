"""
Prometheus metrics for monitoring.
"""

from __future__ import annotations

from typing import Optional

from prometheus_client import (
    Counter,
    Histogram,
    Gauge,
    CollectorRegistry,
    generate_latest,
)
from starlette.responses import Response

from app.config import settings


class Metrics:
    """Prometheus metrics for BrowserStation."""

    def __init__(self):
        self.registry = CollectorRegistry()

        # Request metrics
        self.requests_total = Counter(
            "browserstation_requests_total",
            "Total number of requests",
            ["method", "endpoint", "status"],
            registry=self.registry,
        )

        self.request_duration = Histogram(
            "browserstation_request_duration_seconds",
            "Request duration in seconds",
            ["method", "endpoint"],
            buckets=[0.01, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0, 10.0],
            registry=self.registry,
        )

        # Browser metrics
        self.browsers_created = Counter(
            "browserstation_browsers_created_total",
            "Total number of browsers created",
            ["stealth", "project_id"],
            registry=self.registry,
        )

        self.browsers_active = Gauge(
            "browserstation_browsers_active",
            "Number of currently active browsers",
            registry=self.registry,
        )

        self.browsers_total_duration = Histogram(
            "browserstation_browsers_duration_seconds",
            "Browser session duration in seconds",
            ["stealth"],
            buckets=[10, 30, 60, 300, 600, 1800, 3600, 7200],
            registry=self.registry,
        )

        # Context metrics
        self.contexts_created = Counter(
            "browserstation_contexts_created_total",
            "Total number of contexts created",
            registry=self.registry,
        )

        # Project metrics
        self.projects_created = Counter(
            "browserstation_projects_created_total",
            "Total number of projects created",
            registry=self.registry,
        )

        # Recording metrics
        self.recordings_started = Counter(
            "browserstation_recordings_started_total",
            "Total number of recordings started",
            registry=self.registry,
        )

        self.recordings_duration = Histogram(
            "browserstation_recordings_duration_seconds",
            "Recording duration in seconds",
            buckets=[10, 30, 60, 300, 600, 1800, 3600],
            registry=self.registry,
        )

        # Proxy metrics
        self.proxy_requests = Counter(
            "browserstation_proxy_requests_total",
            "Total number of proxy requests",
            ["status"],
            registry=self.registry,
        )

        # WebSocket metrics
        self.websocket_connections = Gauge(
            "browserstation_websocket_connections",
            "Number of active WebSocket connections",
            registry=self.registry,
        )

        # Ray metrics
        self.ray_cpu_available = Gauge(
            "browserstation_ray_cpu_available",
            "Number of available CPUs in Ray cluster",
            registry=self.registry,
        )

        self.ray_memory_available = Gauge(
            "browserstation_ray_memory_available_bytes",
            "Available memory in Ray cluster (bytes)",
            registry=self.registry,
        )

    def record_request(self, method: str, endpoint: str, status: int, duration: float):
        """Record a request."""
        self.requests_total.labels(
            method=method, endpoint=endpoint, status=status
        ).inc()
        self.request_duration.labels(method=method, endpoint=endpoint).observe(duration)

    def record_browser_created(self, stealth: str, project_id: Optional[str] = None):
        """Record browser creation."""
        self.browsers_created.labels(
            stealth=stealth, project_id=project_id or "none"
        ).inc()
        self.browsers_active.inc()

    def record_browser_closed(self, duration: float, stealth: str):
        """Record browser closure."""
        self.browsers_active.dec()
        self.browsers_total_duration.labels(stealth=stealth).observe(duration)

    def record_context_created(self):
        """Record context creation."""
        self.contexts_created.inc()

    def record_project_created(self):
        """Record project creation."""
        self.projects_created.inc()

    def record_recording_started(self):
        """Record recording start."""
        self.recordings_started.inc()

    def record_recording_duration(self, duration: float):
        """Record recording duration."""
        self.recordings_duration.observe(duration)

    def update_ray_metrics(self, cpu_available: float, memory_available: float):
        """Update Ray cluster metrics."""
        self.ray_cpu_available.set(cpu_available)
        self.ray_memory_available.set(memory_available)

    def get_metrics(self) -> bytes:
        """Get Prometheus metrics in text format."""
        return generate_latest(self.registry)


# Global metrics instance
metrics = Metrics()


async def metrics_endpoint():
    """FastAPI endpoint for Prometheus to scrape."""
    return Response(media_type="text/plain", content=metrics.get_metrics())
