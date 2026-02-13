# routes.py
"""
API routes for BrowserStation.
Uses proper OOP patterns, dependency injection, and validation.
"""

from __future__ import annotations

import os
from typing import Optional, Annotated

from fastapi import (
    APIRouter,
    WebSocket,
    HTTPException,
    Depends,
    Query,
    Request,
    status as http_status,
)
from fastapi.security import APIKeyHeader
from slowapi import Limiter
from slowapi.util import get_remote_address

from .service import BrowserService
from .models import (
    HealthResponse,
    BrowserConfigModel,
    StealthLevel,
    # Response models
    BaseResponse,
    ErrorResponse,
)

# Initialize router and dependencies
router = APIRouter()
limiter = Limiter(key_func=get_remote_address)
service = BrowserService()

# Security
API_KEY = os.getenv("BROWSERSTATION_API_KEY")
api_key_header = APIKeyHeader(name="X-API-Key", auto_error=False)


async def verify_api_key(api_key: Annotated[str, Depends(api_key_header)]) -> str:
    """
    Verify API key from X-API-Key header.
    Raises 401 if key is required but invalid.
    """
    if API_KEY:
        if not api_key:
            raise HTTPException(
                status_code=http_status.HTTP_401_UNAUTHORIZED,
                detail="API key required",
            )
        if api_key != API_KEY:
            raise HTTPException(
                status_code=http_status.HTTP_401_UNAUTHORIZED,
                detail="Invalid API key",
            )
    return api_key or "anonymous"


def get_user_id(api_key: Annotated[str, Depends(verify_api_key)]) -> str:
    """Extract user ID from API key."""
    return api_key


# Type aliases for cleaner annotations
ApiKeyDep = Annotated[str, Depends(verify_api_key)]
PageParams = Annotated[int, Query(ge=1, le=100, description="Page number")]
PageSizeParams = Annotated[int, Query(ge=1, le=100, description="Items per page")]


# ============= Health Endpoints =============


@router.get(
    "/",
    response_model=HealthResponse,
    summary="Health Check",
    description="Check if the service is running and healthy",
    tags=["Health"],
)
@limiter.limit("30/minute", key_func=get_remote_address)
async def health_check(request: Request) -> HealthResponse:
    """Health check endpoint."""
    return await service.health()


# ============= Browser Session Endpoints =============


@router.post(
    "/browsers",
    response_model=BaseResponse,
    summary="Create Browser",
    description="Create a new browser instance with optional configuration",
    tags=["Browsers"],
    responses={
        200: {"description": "Browser created successfully"},
        401: {"model": ErrorResponse},
    },
)
@limiter.limit("10/minute", key_func=get_remote_address)
async def create_browser(
    request: Request,
    config: Optional[BrowserConfigModel] = None,
    _: str = Depends(verify_api_key),
) -> BaseResponse:
    """Create a new browser instance."""
    result = await service.create_browser(config)
    return BaseResponse(
        success=True,
        message=f"Browser created: {result.browser_id}",
    )


@router.get(
    "/browsers",
    response_model=BaseResponse,
    summary="List Browsers",
    description="List all browser instances with pagination",
    tags=["Browsers"],
)
@limiter.limit("60/minute", key_func=get_remote_address)
async def list_browsers(
    request: Request,
    page: PageParams = Query(1, description="Page number"),
    page_size: PageSizeParams = Query(20, description="Items per page"),
    state: Annotated[
        Optional[str], Query(description="Filter by state (ALIVE, PENDING, DEAD)")
    ] = None,
    _: ApiKeyDep = None,
) -> BaseResponse:
    """List all browser instances."""
    result = await service.list_browsers(page, page_size, state)
    return BaseResponse(
        success=True,
        message=f"Found {result.total} browsers",
    )


@router.get(
    "/browsers/{browser_id}",
    response_model=BaseResponse,
    summary="Get Browser",
    description="Get information about a specific browser",
    tags=["Browsers"],
    responses={404: {"model": ErrorResponse}},
)
async def get_browser(browser_id: str, _: ApiKeyDep = None) -> BaseResponse:
    """Get browser details."""
    result = await service.get_browser(browser_id)
    return BaseResponse(success=True, message=str(result))


@router.delete(
    "/browsers/{browser_id}",
    response_model=BaseResponse,
    summary="Delete Browser",
    description="Close and delete a browser instance",
    tags=["Browsers"],
    responses={
        200: {"description": "Browser deleted"},
        404: {"model": ErrorResponse},
    },
)
async def delete_browser(browser_id: str, _: ApiKeyDep = None) -> BaseResponse:
    """Delete a browser."""
    await service.delete_browser(browser_id)
    return BaseResponse(success=True, message=f"Browser {browser_id} deleted")


@router.post(
    "/browsers/{browser_id}/extend",
    response_model=BaseResponse,
    summary="Extend Timeout",
    description="Extend browser idle timeout",
    tags=["Browsers"],
)
async def extend_timeout(
    browser_id: str,
    seconds: Annotated[int, Query(ge=60, le=3600, description="Seconds to add")] = 300,
    _: ApiKeyDep = None,
) -> BaseResponse:
    """Extend browser timeout."""
    await service.extend_timeout(browser_id, seconds)
    return BaseResponse(success=True, message=f"Extended by {seconds} seconds")


# ============= Recording Endpoints =============


@router.post(
    "/browsers/{browser_id}/recordings/start",
    response_model=BaseResponse,
    summary="Start Recording",
    description="Start recording a browser session",
    tags=["Recording"],
)
async def start_recording(browser_id: str, _: ApiKeyDep = None) -> BaseResponse:
    """Start recording."""
    await service.start_recording(browser_id)
    return BaseResponse(success=True, message="Recording started")


@router.post(
    "/browsers/{browser_id}/recordings/stop",
    response_model=BaseResponse,
    summary="Stop Recording",
    description="Stop recording and get video URL",
    tags=["Recording"],
)
async def stop_recording(browser_id: str, _: ApiKeyDep = None) -> BaseResponse:
    """Stop recording."""
    result = await service.stop_recording(browser_id)
    return BaseResponse(
        success=True,
        message=f"Recording stopped: {result.get('recording_url')}",
    )


# ============= Context Endpoints =============


@router.post(
    "/contexts",
    response_model=BaseResponse,
    summary="Create Context",
    description="Create a new browser context for session persistence",
    tags=["Contexts"],
)
async def create_context(
    name: Annotated[Optional[str], Query(description="Context name")] = None,
    project_id: Annotated[Optional[str], Query(description="Project ID")] = None,
    _: ApiKeyDep = None,
) -> BaseResponse:
    """Create a new context."""
    result = await service.create_context(name, project_id)
    return BaseResponse(
        success=True,
        message=f"Context created: {result.context_id}",
    )


@router.get(
    "/contexts",
    response_model=BaseResponse,
    summary="List Contexts",
    description="List all browser contexts",
    tags=["Contexts"],
)
async def list_contexts(
    project_id: Annotated[Optional[str], Query(description="Filter by project")] = None,
    _: ApiKeyDep = None,
) -> BaseResponse:
    """List contexts."""
    result = await service.list_contexts(project_id)
    return BaseResponse(success=True, message=f"Found {result.total} contexts")


@router.get(
    "/contexts/{context_id}",
    response_model=BaseResponse,
    summary="Get Context",
    description="Get a context by ID",
    tags=["Contexts"],
)
async def get_context(context_id: str, _: ApiKeyDep = None) -> BaseResponse:
    """Get context."""
    result = await service.get_context(context_id)
    return BaseResponse(success=True, message=str(result))


@router.put(
    "/contexts/{context_id}",
    response_model=BaseResponse,
    summary="Update Context",
    description="Update context with browser session state",
    tags=["Contexts"],
)
async def update_context(
    context_id: str,
    browser_id: Annotated[str, Query(...)],
    _: ApiKeyDep = None,
) -> BaseResponse:
    """Update context."""
    await service.update_context(context_id, browser_id)
    return BaseResponse(success=True, message="Context updated")


@router.delete(
    "/contexts/{context_id}",
    response_model=BaseResponse,
    summary="Delete Context",
    description="Delete a context",
    tags=["Contexts"],
)
async def delete_context(context_id: str, _: ApiKeyDep = None) -> BaseResponse:
    """Delete context."""
    await service.delete_context(context_id)
    return BaseResponse(success=True, message="Context deleted")


# ============= Project Endpoints =============


@router.post(
    "/projects",
    response_model=BaseResponse,
    summary="Create Project",
    description="Create a new project",
    tags=["Projects"],
)
async def create_project(
    name: Annotated[str, Query(..., description="Project name")],
    default_stealth: Annotated[StealthLevel, Query()] = StealthLevel.BASIC,
    _: ApiKeyDep = None,
) -> BaseResponse:
    """Create a project."""
    result = await service.create_project(name, default_stealth)
    return BaseResponse(
        success=True,
        message=f"Project created: {result.project_id}",
    )


@router.get(
    "/projects",
    response_model=BaseResponse,
    summary="List Projects",
    description="List all projects",
    tags=["Projects"],
)
async def list_projects(_: ApiKeyDep = None) -> BaseResponse:
    """List projects."""
    result = await service.list_projects()
    return BaseResponse(success=True, message=f"Found {result.total} projects")


@router.get(
    "/projects/{project_id}",
    response_model=BaseResponse,
    summary="Get Project",
    description="Get a project by ID",
    tags=["Projects"],
)
async def get_project(project_id: str, _: ApiKeyDep = None) -> BaseResponse:
    """Get project."""
    result = await service.get_project(project_id)
    return BaseResponse(success=True, message=str(result))


@router.delete(
    "/projects/{project_id}",
    response_model=BaseResponse,
    summary="Delete Project",
    description="Delete a project",
    tags=["Projects"],
)
async def delete_project(project_id: str, _: ApiKeyDep = None) -> BaseResponse:
    """Delete project."""
    await service.delete_project(project_id)
    return BaseResponse(success=True, message="Project deleted")


# ============= Usage Endpoints =============


@router.get(
    "/usage/browsers/{browser_id}",
    response_model=BaseResponse,
    summary="Get Browser Usage",
    description="Get usage statistics for a browser",
    tags=["Usage"],
)
async def get_browser_usage(browser_id: str, _: ApiKeyDep = None) -> BaseResponse:
    """Get usage."""
    result = await service.get_usage(browser_id)
    return BaseResponse(success=True, message=str(result))


@router.get(
    "/usage/user",
    response_model=BaseResponse,
    summary="Get User Usage",
    description="Get usage statistics for current user",
    tags=["Usage"],
)
async def get_user_usage(user_id: Annotated[str, Depends(get_user_id)]) -> BaseResponse:
    """Get user usage."""
    result = await service.get_user_usage(user_id)
    return BaseResponse(success=True, message=str(result))


# ============= WebSocket =============


@router.websocket("/ws/browsers/{browser_id}/{path:path}")
async def websocket_proxy(
    websocket: WebSocket,
    browser_id: str,
    path: str,
) -> None:
    """WebSocket proxy to Chrome DevTools Protocol."""
    await service.websocket_proxy(websocket, browser_id, path)
