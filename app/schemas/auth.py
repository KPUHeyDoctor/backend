"""Pydantic DTOs for member and enterprise authentication & registration."""

import re
from typing import Optional

from pydantic import Field, field_validator

from app.schemas.base import CamelSchema

_PHONE_DIGITS_RE = re.compile(r"^\d{9,15}$")
_RRN_DIGITS_RE = re.compile(r"^\d{13}$")


class MemberJoinRequest(CamelSchema):
    """Payload for patient member registration with format validation."""

    user_name: str = Field(..., min_length=1, max_length=100)
    phone_num: str = Field(..., min_length=9, max_length=32)
    rr_num: str = Field(..., min_length=13, max_length=64)

    @field_validator("phone_num")
    @classmethod
    def validate_phone_digits(cls, value: str) -> str:
        digits = value.replace("-", "").strip()
        if not _PHONE_DIGITS_RE.match(digits):
            raise ValueError("Invalid phone number format.")
        return value

    @field_validator("rr_num")
    @classmethod
    def validate_rrn_digits(cls, value: str) -> str:
        digits = value.replace("-", "").strip()
        if not _RRN_DIGITS_RE.match(digits):
            raise ValueError("Invalid resident registration number format.")
        return value


class EnterpriseJoinRequest(CamelSchema):
    """Payload for hospital enterprise registration with minimum password policy."""

    enterprise_name: str = Field(..., min_length=1, max_length=200)
    enterprise_id: str = Field(..., min_length=3, max_length=100)
    enterprise_pw: str = Field(..., min_length=8, max_length=200)


class MemberLoginRequest(CamelSchema):
    """Payload for patient member login."""

    phone_num: str = Field(..., min_length=1, max_length=32)
    rr_num: str = Field(..., min_length=1, max_length=64)


class EnterpriseLoginRequest(CamelSchema):
    """Payload for hospital enterprise login."""

    enterprise_id: str = Field(..., min_length=1, max_length=100)
    enterprise_pw: str = Field(..., min_length=1, max_length=200)


class MemberLogoutRequest(CamelSchema):
    """Payload for patient member logout."""

    phone_num: Optional[str] = None


class EnterpriseLogoutRequest(CamelSchema):
    """Payload for hospital enterprise logout."""

    enterprise_id: Optional[str] = None


class MemberLoginResponse(CamelSchema):
    """Authenticated member login response with signed JWT access token."""

    user_name: str
    token: str


class EnterpriseLoginResponse(CamelSchema):
    """Authenticated enterprise login response with signed JWT access token."""

    enterprise_name: str
    token: str


class MessageResponse(CamelSchema):
    """Generic status message response."""

    message: str


class ErrorResponse(CamelSchema):
    """Error message response."""

    error: str
