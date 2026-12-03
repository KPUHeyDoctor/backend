"""Normalized 3NF SQLAlchemy 2.0 ORM entity models for HeyDoctor.

Normalization summary:
    * 1NF: Multi-valued comma-separated `TREAT_SBJECT_CONT_INFO` split into
      `departments` + `hospital_departments` M:N junction table; composite
      `HOS_TIME` split into atomic `open_time` and `close_time` columns.
    * 2NF: `hospital_departments` uses composite PK `(hospital_id, department_id)`
      with no partial dependencies.
    * 3NF: Repeated `SIGUN_NM` extracted into `regions`; `doctor.department_id`
      references `departments`; `enterprises.hospital_id` optionally links to
      `hospitals`; `users.rr_blind_index` provides an indexed unique lookup column
      separate from randomized AES-256-GCM ciphertext.
"""

from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal
from typing import List, Optional

from sqlalchemy import (
    Boolean,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    Text,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


def _utcnow() -> datetime:
    """Return timezone-aware UTC timestamp for ORM defaults."""
    return datetime.now(timezone.utc)


class Region(Base):
    """Master lookup table of administrative regions / cities (3NF)."""

    __tablename__ = "regions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False, unique=True, index=True)

    hospitals: Mapped[List["Hospital"]] = relationship(
        "Hospital",
        back_populates="region",
        lazy="select",
    )

    def __str__(self) -> str:
        """Return region name."""
        return self.name


class Department(Base):
    """Master lookup table of medical departments shared by hospitals and doctors (1NF/3NF)."""

    __tablename__ = "departments"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False, unique=True, index=True)

    hospital_links: Mapped[List["HospitalDepartment"]] = relationship(
        "HospitalDepartment",
        back_populates="department",
        cascade="all, delete-orphan",
        lazy="select",
    )
    doctors: Mapped[List["Doctor"]] = relationship(
        "Doctor",
        back_populates="department",
        lazy="select",
    )

    def __str__(self) -> str:
        """Return canonical medical department name."""
        return self.name


class Hospital(Base):
    """Normalized hospital directory entity referencing `regions` and `departments`."""

    __tablename__ = "hospitals"
    __table_args__ = (
        Index("idx_hospitals_region_name", "region_id", "name"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    region_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("regions.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    name: Mapped[str] = mapped_column(String(200), nullable=False, index=True)
    road_address: Mapped[Optional[str]] = mapped_column(String(300), nullable=True)
    latitude: Mapped[Optional[Decimal]] = mapped_column(Numeric(10, 7), nullable=True)
    longitude: Mapped[Optional[Decimal]] = mapped_column(Numeric(10, 7), nullable=True)
    phone_number: Mapped[Optional[str]] = mapped_column(String(30), nullable=True)
    open_time: Mapped[Optional[str]] = mapped_column(String(5), nullable=True)
    close_time: Mapped[Optional[str]] = mapped_column(String(5), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=_utcnow,
        server_default=func.now(),
    )

    region: Mapped["Region"] = relationship(
        "Region",
        back_populates="hospitals",
        lazy="select",
    )
    department_links: Mapped[List["HospitalDepartment"]] = relationship(
        "HospitalDepartment",
        back_populates="hospital",
        cascade="all, delete-orphan",
        lazy="select",
    )
    enterprises: Mapped[List["Enterprise"]] = relationship(
        "Enterprise",
        back_populates="hospital",
        lazy="select",
    )

    @property
    def operating_hours(self) -> Optional[str]:
        """Reconstruct `HH:MM~HH:MM` operating hours string for API compatibility."""
        if self.open_time and self.close_time:
            return f"{self.open_time}~{self.close_time}"
        return self.open_time or self.close_time

    @property
    def department_names_csv(self) -> str:
        """Reconstruct comma-separated department names from eagerly loaded links."""
        names = [link.department.name for link in self.department_links if link.department is not None]
        return ", ".join(names)

    def __str__(self) -> str:
        """Return human-readable hospital label."""
        return self.name or f"Hospital #{self.id}"


class HospitalDepartment(Base):
    """M:N junction table associating hospitals with medical departments (1NF/2NF)."""

    __tablename__ = "hospital_departments"

    hospital_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("hospitals.id", ondelete="CASCADE"),
        primary_key=True,
    )
    department_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("departments.id", ondelete="CASCADE"),
        primary_key=True,
        index=True,
    )

    hospital: Mapped["Hospital"] = relationship(
        "Hospital",
        back_populates="department_links",
        lazy="select",
    )
    department: Mapped["Department"] = relationship(
        "Department",
        back_populates="hospital_links",
        lazy="select",
    )

    def __str__(self) -> str:
        """Return junction label."""
        h_name = self.hospital.name if self.hospital else f"#{self.hospital_id}"
        d_name = self.department.name if self.department else f"#{self.department_id}"
        return f"{h_name} - {d_name}"


class User(Base):
    """Normalized patient member account with unique phone and HMAC blind index."""

    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    phone_number: Mapped[str] = mapped_column(String(20), nullable=False, unique=True, index=True)
    resident_registration_number: Mapped[str] = mapped_column(
        "rr_number_encrypted",
        String(255),
        nullable=False,
    )
    rr_blind_index: Mapped[Optional[str]] = mapped_column(
        String(64),
        nullable=True,
        unique=True,
        index=True,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=_utcnow,
        server_default=func.now(),
    )

    reservations: Mapped[List["Reservation"]] = relationship(
        "Reservation",
        back_populates="user",
        cascade="all, delete-orphan",
        lazy="select",
    )

    def __str__(self) -> str:
        """Return member display label without exposing PII."""
        return f"{self.name} (#{self.id})"


class Enterprise(Base):
    """Normalized hospital enterprise account optionally linked to a directory hospital."""

    __tablename__ = "enterprises"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    hospital_id: Mapped[Optional[int]] = mapped_column(
        Integer,
        ForeignKey("hospitals.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    name: Mapped[str] = mapped_column(String(200), nullable=False, index=True)
    login_id: Mapped[str] = mapped_column(String(100), nullable=False, unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=_utcnow,
        server_default=func.now(),
    )

    hospital: Mapped[Optional["Hospital"]] = relationship(
        "Hospital",
        back_populates="enterprises",
        lazy="select",
    )
    doctors: Mapped[List["Doctor"]] = relationship(
        "Doctor",
        back_populates="enterprise",
        cascade="all, delete-orphan",
        lazy="select",
    )

    def __str__(self) -> str:
        """Return enterprise display name."""
        return self.name or f"Enterprise #{self.id}"


class Doctor(Base):
    """Normalized doctor entity referencing both `enterprises` and `departments` (3NF)."""

    __tablename__ = "doctors"
    __table_args__ = (
        Index("idx_doctors_enterprise_dept", "enterprise_id", "department_id"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    enterprise_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("enterprises.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    department_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("departments.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    name: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    specialty: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    off_schedule: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=_utcnow,
        server_default=func.now(),
    )

    enterprise: Mapped["Enterprise"] = relationship(
        "Enterprise",
        back_populates="doctors",
        lazy="select",
    )
    department: Mapped["Department"] = relationship(
        "Department",
        back_populates="doctors",
        lazy="select",
    )
    reservations: Mapped[List["Reservation"]] = relationship(
        "Reservation",
        back_populates="doctor",
        cascade="all, delete-orphan",
        lazy="select",
    )

    def __str__(self) -> str:
        """Return human-readable doctor label."""
        dept_label = f" ({self.department.name})" if self.department else ""
        return f"{self.name}{dept_label}"


class Reservation(Base):
    """Normalized appointment reservation table (replaces denormalized `userHistory`)."""

    __tablename__ = "reservations"
    __table_args__ = (
        Index("idx_reservations_doctor_time", "doctor_id", "reservation_time"),
        Index("idx_reservations_user_confirmed", "user_id", "is_confirmed"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    doctor_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("doctors.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    reservation_time: Mapped[str] = mapped_column(String(32), nullable=False)
    is_confirmed: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, index=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=_utcnow,
        server_default=func.now(),
    )

    user: Mapped["User"] = relationship(
        "User",
        back_populates="reservations",
        lazy="select",
    )
    doctor: Mapped["Doctor"] = relationship(
        "Doctor",
        back_populates="reservations",
        lazy="select",
    )

    def __str__(self) -> str:
        """Return concise reservation summary label."""
        status = "확인" if self.is_confirmed else "대기"
        return f"예약 #{self.id} ({self.reservation_time} / {status})"
