"""RESTful `/api/v1/hospitals` resource router."""

from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.api.dependencies import get_hospital_service
from app.schemas.hospital import HospitalResponse
from app.services.hospital_service import HospitalService


class HospitalRouter:
    """OOP router exposing RESTful plural-noun hospital directory endpoints."""

    def __init__(self) -> None:
        """Initialize the router under `/api/v1/hospitals`."""
        self.router = APIRouter(prefix="/api/v1/hospitals", tags=["Hospitals"])
        self._register_routes()

    def _register_routes(self) -> None:
        """Register collection query and single-resource lookup routes."""

        @self.router.get("", response_model=List[HospitalResponse])
        def list_hospitals(
            category: Optional[str] = Query(
                default=None,
                description="Department category filter (`all`, `nae`, `ebin`, `kids`, `bone`).",
            ),
            name: Optional[str] = Query(
                default=None,
                min_length=1,
                description="Exact hospital name filter.",
            ),
            service: HospitalService = Depends(get_hospital_service),
        ) -> List[HospitalResponse]:
            """Query hospitals by exact `name` or department `category` (default: `all`)."""
            if name is not None:
                return service.find_by_name(name)
            try:
                return service.list_by_category(category or "all")
            except ValueError as exc:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Unsupported hospital category.",
                ) from exc

        @self.router.get("/{hospital_id}", response_model=HospitalResponse)
        def get_hospital(
            hospital_id: int,
            service: HospitalService = Depends(get_hospital_service),
        ) -> HospitalResponse:
            """Retrieve a single hospital resource by primary key."""
            hospital = service.get_by_id(hospital_id)
            if hospital is None:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Hospital not found.",
                )
            return hospital


hospital_router = HospitalRouter().router
