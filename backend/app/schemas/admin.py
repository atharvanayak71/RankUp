"""Pydantic v2 response schemas for admin endpoints."""

from typing import Literal

from pydantic import BaseModel


class AdminPingResponse(BaseModel):
    status: Literal["ok"] = "ok"
    role: Literal["admin"] = "admin"
