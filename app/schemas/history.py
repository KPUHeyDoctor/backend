"""Pydantic DTOs for member and enterprise reservation history endpoints."""

from typing import Optional

from pydantic import Field

from app.schemas.base import CamelSchema


class UserHistoryResponse(CamelSchema):
    """Member reservation history record DTO."""

    doctor_name: Optional[str] = Field(default=None, alias="doctorname")
    history_time: Optional[str] = None
    history_boolean: bool


class EnterpriseHistoryResponse(CamelSchema):
    """Enterprise reservation history record DTO."""

    doctor_name: Optional[str] = Field(default=None, alias="doctorname")
    user_name: Optional[str] = Field(default=None, alias="username")
    history_time: Optional[str] = None
    history_boolean: bool


class HistoryStatusChangeRequest(CamelSchema):
    """Payload for confirming a reservation record in enterprise history."""

    doctor_name: str = Field(..., min_length=1, max_length=100, alias="doctorname")
    user_name: str = Field(..., min_length=1, max_length=100, alias="username")
    history_time: str = Field(..., min_length=1, max_length=64)
