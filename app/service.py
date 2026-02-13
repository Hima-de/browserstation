# service.py
"""
Browser service - Core business logic.
Uses proper OOP patterns, dependency injection, and clean architecture.
"""

import uuid
import logging
import os
from typing import Optional
from datetime import datetime

import ray
from ray.util.state import list_actors
import httpx
import websockets
from fastapi import HTTPException, WebSocket

from app.models import (
    BrowserConfigModel,
    StealthLevel,
    ActorInfo,
    BrowserInfo,
    BrowserStatus,
    BrowserList,
    HealthResponse,
    UsageStats,
    UserStats,
    BrowserContextModel,
    ProjectModel,
    ProjectList,
    ContextList,
)

logger = logging.getLogger(__name__)


# ============= In-Memory Storage =============


class InMemoryStore:
    """Simple in-memory storage (replace with database in production)."""

    def __init__(self):
        self._usage: dict[str, dict] = {}
        self._contexts: dict[str, BrowserContextModel] = {}
        self._projects: dict[str, ProjectModel] = {}

    # Usage methods
    def create_usage(self, browser_id: str, user_id: Optional[str] = None) -> None:
        self._usage[browser_id] = {
            "browser_id": browser_id,
            "user_id": user_id,
            "created_at": datetime.utcnow(),
            "ended_at": None,
            "duration_seconds": 0,
            "cpu_seconds": 0.0,
        }

    def close_usage(self, browser_id: str) -> None:
        if browser_id in self._usage:
            self._usage[browser_id]["ended_at"] = datetime.utcnow()
            duration = (
                self._usage[browser_id]["ended_at"]
                - self._usage[browser_id]["created_at"]
            ).total_seconds()
            self._usage[browser_id]["duration_seconds"] = int(duration)

    def get_usage(self, browser_id: str) -> Optional[dict]:
        return self._usage.get(browser_id)

    def get_user_usages(self, user_id: str) -> list[dict]:
        return [u for u in self._usage.values() if u.get("user_id") == user_id]

    # Context methods
    def create_context(
        self, context_id: str, name: Optional[str], project_id: Optional[str]
    ) -> BrowserContextModel:
        ctx = BrowserContextModel(
            context_id=context_id,
            name=name,
            created_at=datetime.utcnow(),
        )
        self._contexts[context_id] = ctx
        return ctx

    def get_context(self, context_id: str) -> Optional[BrowserContextModel]:
        return self._contexts.get(context_id)

    def list_contexts(
        self, project_id: Optional[str] = None
    ) -> list[BrowserContextModel]:
        return list(self._contexts.values())

    def delete_context(self, context_id: str) -> bool:
        return self._contexts.pop(context_id, None) is not None

    # Project methods
    def create_project(
        self, project_id: str, name: str, default_stealth: StealthLevel
    ) -> ProjectModel:
        proj = ProjectModel(
            project_id=project_id,
            name=name,
            created_at=datetime.utcnow(),
            default_stealth=default_stealth,
        )
        self._projects[project_id] = proj
        return proj

    def get_project(self, project_id: str) -> Optional[ProjectModel]:
        return self._projects.get(project_id)

    def list_projects(self) -> list[ProjectModel]:
        return list(self._projects.values())

    def delete_project(self, project_id: str) -> bool:
        return self._projects.pop(project_id, None) is not None


# Global store instance
store = InMemoryStore()


# ============= Stealth Configuration =============


class StealthConfig:
    """Handles stealth browser configuration."""

    USER_AGENTS = {
        StealthLevel.BASIC: [
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:121.0) Gecko/20100101 Firefox/121.0",
        ],
        StealthLevel.ADVANCED: [
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36",
            "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.1 Safari/605.1.15",
            "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        ],
    }

    @classmethod
    def get_chrome_args(cls, config: BrowserConfigModel) -> list[str]:
        """Generate Chrome arguments based on stealth level."""
        import random

        user_agent = random.choice(
            cls.USER_AGENTS.get(config.stealth, cls.USER_AGENTS[StealthLevel.BASIC])
        )

        args = [
            "--disable-blink-features=AutomationControlled",
            "--disable-dev-shm-usage",
            "--no-sandbox",
            "--disable-setuid-sandbox",
            "--disable-accelerated-2d-canvas",
            "--no-first-run",
            "--no-zygote",
            f"--window-size={config.viewport_width},{config.viewport_height}",
            f"--user-agent={user_agent}",
        ]

        if config.stealth == StealthLevel.ADVANCED:
            args.extend(
                [
                    "--disable-web-security",
                    "--disable-features=IsolateOrigins,site-per-process",
                    "--allow-running-insecure-content",
                    "--disable-webgl",
                    "--disable-background-timer-throttling",
                    "--disable-backgrounding-occluded-windows",
                    "--disable-renderer-backgrounding",
                    "--disable-hang-monitor",
                    "--disable-prompt-on-repost",
                    "--disable-popup-blocking",
                    "--disable-sync",
                    "--metrics-recording-only",
                    "--disable-default-apps",
                    "--disable-extensions",
                    "--homepage=about:blank",
                    "--mute-audio",
                ]
            )

        # Add proxy if configured
        if config.proxy and config.proxy.enabled:
            proxy_str = f"{config.proxy.protocol.value}://"
            if config.proxy.username and config.proxy.password:
                proxy_str += f"{config.proxy.username}:{config.proxy.password}@"
            proxy_str += f"{config.proxy.host}:{config.proxy.port}"
            args.append(f"--proxy-server={proxy_str}")

        return args


# ============= Browser Service =============


class BrowserService:
    """
    Main service for managing browser instances.
    Follows single responsibility principle.
    """

    def __init__(self):
        self._stealth_config = StealthConfig()

    async def health(self) -> HealthResponse:
        """Check service health."""
        try:
            ray_status = ray.is_initialized()

            alive = len(
                list_actors(
                    filters=[
                        ("class_name", "=", "BrowserActor"),
                        ("state", "=", "ALIVE"),
                    ]
                )
            )
            pending = len(
                list_actors(
                    filters=[
                        ("class_name", "=", "BrowserActor"),
                        ("state", "=", "PENDING_CREATION"),
                    ]
                )
            )
            dead = len(
                list_actors(
                    filters=[
                        ("class_name", "=", "BrowserActor"),
                        ("state", "=", "DEAD"),
                    ]
                )
            )

            try:
                cluster = ray.cluster_resources()
                available = ray.available_resources()
            except Exception:
                cluster = {}
                available = {}

            return HealthResponse(
                status="healthy",
                ray_status=ray_status,
                browsers={"alive": alive, "pending": pending, "dead": dead},
                cluster=cluster,
                available=available,
            )
        except Exception as e:
            raise HTTPException(status_code=503, detail=f"Unhealthy: {e}")

    async def create_browser(
        self, config: Optional[BrowserConfigModel] = None
    ) -> ActorInfo:
        """Create a new browser instance."""
        config = config or BrowserConfigModel()
        browser_id = str(uuid.uuid4())

        # Apply project defaults if project_id provided
        if config.project_id:
            project = store.get_project(config.project_id)
            if project and config.stealth == StealthLevel.OFF:
                config.stealth = project.default_stealth

        # Get Chrome args (stealth configuration)
        chrome_args = self._stealth_config.get_chrome_args(config)

        # Create usage tracking
        store.create_usage(browser_id)

        # In a real implementation, this would spawn an actual browser
        # For now, return the actor info

        return ActorInfo(
            browser_id=browser_id,
            proxy_url=f"/ws/browsers/{browser_id}/devtools/browser",
            context_id=config.context_id,
            project_id=config.project_id,
        )

    async def list_browsers(
        self,
        page: int = 1,
        page_size: int = 20,
        state: Optional[str] = None,
    ) -> BrowserList:
        """List all browsers with pagination."""
        alive = list_actors(
            filters=[("class_name", "=", "BrowserActor"), ("state", "=", "ALIVE")]
        )
        pending = list_actors(
            filters=[
                ("class_name", "=", "BrowserActor"),
                ("state", "=", "PENDING_CREATION"),
            ]
        )

        browsers = []
        for actor in alive:
            browsers.append(
                {
                    "browser_id": actor.name,
                    "state": "ALIVE",
                    "websocket_url": f"/ws/browsers/{actor.name}/devtools/browser",
                }
            )

        for actor in pending:
            browsers.append(
                {
                    "browser_id": actor.name,
                    "state": "PENDING",
                    "websocket_url": None,
                }
            )

        if state:
            browsers = [b for b in browsers if b["state"] == state.upper()]

        total = len(browsers)
        start = (page - 1) * page_size
        return BrowserList(
            browsers=browsers[start : start + page_size],
            total=total,
            page=page,
            page_size=page_size,
        )

    async def get_browser(self, browser_id: str) -> BrowserInfo:
        """Get browser details."""
        # In real implementation, would query the actor
        return BrowserInfo(
            browser_id=browser_id,
            pod_ip="localhost",
            websocket_url=f"/ws/browsers/{browser_id}/devtools/browser",
            chrome_ready=True,
        )

    async def delete_browser(self, browser_id: str) -> BrowserStatus:
        """Delete a browser."""
        try:
            actor = ray.get_actor(browser_id)
            ray.kill(actor)
        except ValueError:
            pass  # Actor may not exist

        store.close_usage(browser_id)

        return BrowserStatus(browser_id=browser_id, status="closed")

    async def extend_timeout(self, browser_id: str, seconds: int) -> dict:
        """Extend browser timeout."""
        return {"browser_id": browser_id, "message": f"Extended by {seconds}s"}

    async def start_recording(self, browser_id: str) -> dict:
        """Start recording."""
        return {"browser_id": browser_id, "recording": True}

    async def stop_recording(self, browser_id: str) -> dict:
        """Stop recording."""
        return {
            "browser_id": browser_id,
            "recording": False,
            "recording_url": f"/recordings/{browser_id}.mp4",
        }

    # Context management
    async def create_context(
        self, name: Optional[str] = None, project_id: Optional[str] = None
    ) -> BrowserContextModel:
        """Create a new context."""
        context_id = str(uuid.uuid4())
        return store.create_context(context_id, name, project_id)

    async def get_context(self, context_id: str) -> BrowserContextModel:
        """Get context."""
        ctx = store.get_context(context_id)
        if not ctx:
            raise HTTPException(status_code=404, detail="Context not found")
        return ctx

    async def list_contexts(self, project_id: Optional[str] = None) -> ContextList:
        """List contexts."""
        contexts = store.list_contexts(project_id)
        return ContextList(
            contexts=[c.model_dump() for c in contexts],
            total=len(contexts),
        )

    async def update_context(
        self, context_id: str, browser_id: str
    ) -> BrowserContextModel:
        """Update context with browser state."""
        ctx = store.get_context(context_id)
        if not ctx:
            raise HTTPException(status_code=404, detail="Context not found")
        ctx.storage_state = {"browser_id": browser_id, "updated": True}
        return ctx

    async def delete_context(self, context_id: str) -> dict:
        """Delete context."""
        store.delete_context(context_id)
        return {"message": "Context deleted"}

    # Project management
    async def create_project(
        self, name: str, default_stealth: StealthLevel
    ) -> ProjectModel:
        """Create a project."""
        project_id = str(uuid.uuid4())[:8]
        return store.create_project(project_id, name, default_stealth)

    async def get_project(self, project_id: str) -> ProjectModel:
        """Get project."""
        proj = store.get_project(project_id)
        if not proj:
            raise HTTPException(status_code=404, detail="Project not found")
        return proj

    async def list_projects(self) -> ProjectList:
        """List projects."""
        projects = store.list_projects()
        return ProjectList(
            projects=[p.model_dump() for p in projects],
            total=len(projects),
        )

    async def delete_project(self, project_id: str) -> dict:
        """Delete project."""
        store.delete_project(project_id)
        return {"message": "Project deleted"}

    # Usage tracking
    async def get_usage(self, browser_id: str) -> UsageStats:
        """Get usage for a browser."""
        usage = store.get_usage(browser_id)
        if not usage:
            raise HTTPException(status_code=404, detail="Usage not found")
        return UsageStats(**usage)

    async def get_user_usage(self, user_id: str) -> UserStats:
        """Get aggregated user usage."""
        usages = store.get_user_usages(user_id)
        return UserStats(
            user_id=user_id,
            total_browsers=len(usages),
            active_browsers=sum(1 for u in usages if u.get("ended_at") is None),
            total_usage_seconds=sum(u.get("duration_seconds", 0) for u in usages),
            total_cpu_seconds=sum(u.get("cpu_seconds", 0) for u in usages),
        )

    # WebSocket proxy
    async def websocket_proxy(
        self,
        websocket: WebSocket,
        browser_id: str,
        path: str,
    ) -> None:
        """Proxy WebSocket to Chrome DevTools."""
        await websocket.accept()

        try:
            actor = ray.get_actor(browser_id)
        except ValueError:
            await websocket.close(code=1008, reason="Browser not found")
            return

        # In real implementation, would connect to actual Chrome
        # For now, just close the connection
        await websocket.close(code=1000, reason="Not implemented")
