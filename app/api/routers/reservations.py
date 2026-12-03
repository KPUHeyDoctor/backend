"""RESTful `/api/v1/doctors` and `/api/v1/reservations` resource router with JWT & ownership guards."""

from typing import List, Optional, Union

from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.api.dependencies import (
    AuthenticatedPrincipal,
    get_current_principal,
    get_history_service,
    get_reservation_service,
    require_enterprise,
    require_member,
)
from app.schemas.auth import MessageResponse
from app.schemas.history import (
    EnterpriseHistoryResponse,
    HistoryStatusChangeRequest,
    UserHistoryResponse,
)
from app.schemas.reservation import (
    DoctorResponse,
    ReservationConfirmationPatchRequest,
    ReservationCountResponse,
    ReservationCreateRequest,
)
from app.services.history_service import HistoryService
from app.services.reservation_service import ReservationService


class ReservationRouter:
    """OOP router exposing public doctor directory and authenticated reservation endpoints."""

    def __init__(self) -> None:
        """Initialize the router under `/api/v1`."""
        self.router = APIRouter(prefix="/api/v1", tags=["Doctors & Reservations"])
        self._register_routes()

    def _register_routes(self) -> None:
        """Register `/doctors` (public) and `/reservations` (JWT + ownership enforced) routes."""

        @self.router.get("/doctors", response_model=List[DoctorResponse])
        def list_doctors(
            enterprise_name: str = Query(
                ...,
                min_length=1,
                max_length=200,
                description="Enterprise hospital name to filter doctors.",
            ),
            service: ReservationService = Depends(get_reservation_service),
        ) -> List[DoctorResponse]:
            """List doctors registered under the specified hospital enterprise."""
            return service.list_doctors_by_enterprise(enterprise_name)

        @self.router.get(
            "/reservations",
            response_model=Union[List[UserHistoryResponse], List[EnterpriseHistoryResponse]],
        )
        def list_reservations(
            user_name: Optional[str] = Query(
                default=None,
                min_length=1,
                max_length=100,
                description="Filter reservations by authenticated patient member name.",
            ),
            enterprise_name: Optional[str] = Query(
                default=None,
                min_length=1,
                max_length=200,
                description="Filter reservations by authenticated hospital enterprise name.",
            ),
            principal: AuthenticatedPrincipal = Depends(get_current_principal),
            service: HistoryService = Depends(get_history_service),
        ) -> Union[List[UserHistoryResponse], List[EnterpriseHistoryResponse]]:
            """List reservations owned by the authenticated member or enterprise."""
            if user_name:
                if principal.role != "member" or user_name.strip() != principal.name:
                    raise HTTPException(
                        status_code=status.HTTP_403_FORBIDDEN,
                        detail="Cannot access another member's reservations.",
                    )
                return service.list_user_histories(principal.name)

            if enterprise_name:
                if principal.role != "enterprise" or enterprise_name.strip() != principal.name:
                    raise HTTPException(
                        status_code=status.HTTP_403_FORBIDDEN,
                        detail="Cannot access another enterprise's reservations.",
                    )
                return service.list_enterprise_histories(principal.name)

            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Either 'user_name' or 'enterprise_name' query parameter is required.",
            )

        @self.router.post(
            "/reservations",
            status_code=status.HTTP_201_CREATED,
            response_model=List[ReservationCountResponse],
        )
        def create_reservation(
            payload: ReservationCreateRequest,
            principal: AuthenticatedPrincipal = Depends(require_member),
            service: ReservationService = Depends(get_reservation_service),
        ) -> List[ReservationCountResponse]:
            """Create a new appointment reservation for the authenticated patient member."""
            if payload.user_name.strip() != principal.name:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Cannot create a reservation on behalf of another member.",
                )
            return service.create_reservation_and_count(
                doctor_name=payload.doctor_name,
                user_name=principal.name,
                reservation_time=payload.history_time,
            )

        @self.router.patch("/reservations/confirmation", response_model=MessageResponse)
        def confirm_reservation_by_slot(
            payload: HistoryStatusChangeRequest,
            principal: AuthenticatedPrincipal = Depends(require_enterprise),
            service: HistoryService = Depends(get_history_service),
        ) -> MessageResponse:
            """Mark a matching reservation slot belonging to this enterprise as confirmed."""
            updated = service.confirm_enterprise_history(
                doctor_name=payload.doctor_name,
                user_name=payload.user_name,
                reservation_time=payload.history_time,
                enterprise_id=principal.account_id,
            )
            if updated == 0:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Matching reservation not found for this enterprise.",
                )
            return MessageResponse(message="ok")

        @self.router.patch("/reservations/{reservation_id}", response_model=MessageResponse)
        def patch_reservation(
            reservation_id: int,
            payload: ReservationConfirmationPatchRequest,
            principal: AuthenticatedPrincipal = Depends(require_enterprise),
            service: HistoryService = Depends(get_history_service),
        ) -> MessageResponse:
            """Update confirmation status for a reservation owned by the authenticated enterprise."""
            owner_enterprise_id = service.get_reservation_owner_enterprise_id(reservation_id)
            if owner_enterprise_id is None:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Reservation not found.",
                )
            if owner_enterprise_id != principal.account_id:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Cannot modify another enterprise's reservation.",
                )

            service.update_confirmation_by_id(
                reservation_id=reservation_id,
                is_confirmed=payload.is_confirmed,
                enterprise_id=principal.account_id,
            )
            return MessageResponse(message="ok")


reservation_router = ReservationRouter().router
