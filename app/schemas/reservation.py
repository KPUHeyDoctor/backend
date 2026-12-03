"""Pydantic DTOs for RESTful `/api/v1/doctors` and `/api/v1/reservations` endpoints."""

from typing import Optional

from pydantic import Field

from app.models.entities import Doctor
from app.schemas.base import CamelSchema


class DoctorResponse(CamelSchema):
    """Doctor DTO using `snake_case` attributes serialized as frontend-compatible `camelCase`."""

    doctor_id: int
    doctor_name: Optional[str] = None
    doctor_medical: Optional[str] = None
    doctor_field: Optional[str] = None
    doctor_time: Optional[str] = None

    @classmethod
    def from_entity(cls, entity: Doctor) -> "DoctorResponse":
        """Map a normalized `Doctor` ORM entity to its public API DTO."""
        return cls(
            doctor_id=entity.id,
            doctor_name=entity.name,
            doctor_medical=entity.department.name if entity.department else None,
            doctor_field=entity.specialty,
            doctor_time=entity.off_schedule,
        )


class ReservationCreateRequest(CamelSchema):
    """Payload for creating a doctor appointment reservation (`POST /api/v1/reservations`)."""

    doctor_name: str = Field(..., min_length=1, max_length=100, alias="doctorname")
    user_name: str = Field(..., min_length=1, max_length=100, alias="username")
    history_time: str = Field(..., min_length=1, max_length=64)


class ReservationCountResponse(CamelSchema):
    """Reservation slot occupancy count DTO."""

    count: int


class ReservationConfirmationPatchRequest(CamelSchema):
    """Payload for toggling confirmation state by reservation ID (`PATCH /api/v1/reservations/{id}`)."""

    is_confirmed: bool = True
