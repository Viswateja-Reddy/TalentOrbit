"""Pydantic response schemas for database health checks."""

from typing import Literal

from pydantic import BaseModel


class DatabaseHealthResponse(BaseModel):
    """Response returned when database connectivity succeeds."""

    status: Literal["healthy"] = "healthy"
    database: Literal["connected"] = "connected"
    database_type: str


class DatabaseUnhealthyResponse(BaseModel):
    """Response returned when database connectivity fails."""

    status: Literal["unhealthy"] = "unhealthy"
    database: Literal["disconnected"] = "disconnected"
