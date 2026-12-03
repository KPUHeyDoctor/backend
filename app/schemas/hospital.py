"""Pydantic DTOs for hospital search and category endpoints."""

from typing import Optional

from pydantic import BaseModel, ConfigDict

from app.models.entities import Hospital


class HospitalResponse(BaseModel):
    """Hospital DTO using Python `snake_case` attributes with legacy uppercase JSON aliases."""

    model_config = ConfigDict(
        alias_generator=str.upper,
        populate_by_name=True,
        from_attributes=True,
    )

    hos_id: int
    sigun_nm: Optional[str] = None
    bizplc_nm: Optional[str] = None
    refine_roadnm_addr: Optional[str] = None
    refine_wgs84_lat: Optional[str] = None
    refine_wgs84_logt: Optional[str] = None
    treat_sbject_cont_info: Optional[str] = None
    locplc_faclt_telno_dtls: Optional[str] = None
    hos_time: Optional[str] = None

    @classmethod
    def from_entity(cls, entity: Hospital) -> "HospitalResponse":
        """Map a normalized `Hospital` ORM entity (with eager region & departments) to DTO."""
        return cls(
            hos_id=entity.id,
            sigun_nm=entity.region.name if entity.region else None,
            bizplc_nm=entity.name,
            refine_roadnm_addr=entity.road_address,
            refine_wgs84_lat=str(entity.latitude) if entity.latitude is not None else None,
            refine_wgs84_logt=str(entity.longitude) if entity.longitude is not None else None,
            treat_sbject_cont_info=entity.department_names_csv,
            locplc_faclt_telno_dtls=entity.phone_number,
            hos_time=entity.operating_hours,
        )
