"""RESTful `/api/v1/members`, `/api/v1/enterprises`, and `/api/v1/auth/*/sessions` router."""

from typing import Optional, Union

from fastapi import APIRouter, Body, Depends, Request, Response, status
from fastapi.responses import JSONResponse

from app.api.dependencies import (
    extract_access_token,
    get_app_settings,
    get_auth_service,
    get_security_service,
)
from app.core.config import Settings
from app.core.security import SecurityService
from app.schemas.auth import (
    EnterpriseJoinRequest,
    EnterpriseLoginRequest,
    EnterpriseLoginResponse,
    EnterpriseLogoutRequest,
    ErrorResponse,
    MemberJoinRequest,
    MemberLoginRequest,
    MemberLoginResponse,
    MemberLogoutRequest,
    MessageResponse,
)
from app.services.auth_service import AuthService


class AuthRouter:
    """OOP router exposing RESTful account creation and session authentication endpoints."""

    def __init__(self) -> None:
        """Initialize the router under `/api/v1`."""
        self.router = APIRouter(prefix="/api/v1", tags=["Accounts & Auth"])
        self._register_routes()

    @staticmethod
    def _set_auth_cookie(response: Response, *, token: str, settings: Settings) -> None:
        """Attach signed JWT in an HttpOnly SameSite=Lax session cookie."""
        response.set_cookie(
            key=settings.AUTH_COOKIE_NAME,
            value=token,
            max_age=settings.JWT_EXPIRE_MINUTES * 60,
            httponly=True,
            samesite="lax",
            secure=settings.AUTH_COOKIE_SECURE,
            path="/api/v1",
        )

    @staticmethod
    def _clear_auth_cookie(response: Response, *, settings: Settings) -> None:
        """Clear the HttpOnly JWT session cookie."""
        response.delete_cookie(
            key=settings.AUTH_COOKIE_NAME,
            path="/api/v1",
            httponly=True,
            samesite="lax",
            secure=settings.AUTH_COOKIE_SECURE,
        )

    def _register_routes(self) -> None:
        """Register plural resource creation (201/409) and session lifecycle (POST/DELETE)."""

        @self.router.post(
            "/members",
            status_code=status.HTTP_201_CREATED,
            response_model=MessageResponse,
            responses={409: {"model": ErrorResponse}},
        )
        def create_member(
            payload: MemberJoinRequest,
            service: AuthService = Depends(get_auth_service),
        ) -> Union[MessageResponse, JSONResponse]:
            """Create a new patient member resource."""
            result = service.register_member(
                user_name=payload.user_name,
                phone_number=payload.phone_num,
                rr_number=payload.rr_num,
            )
            if not result.success:
                return JSONResponse(
                    status_code=status.HTTP_409_CONFLICT,
                    content={"error": result.error_message or "Registration conflict."},
                )
            return MessageResponse(message="ok")

        @self.router.post(
            "/enterprises",
            status_code=status.HTTP_201_CREATED,
            response_model=MessageResponse,
            responses={409: {"model": ErrorResponse}},
        )
        def create_enterprise(
            payload: EnterpriseJoinRequest,
            service: AuthService = Depends(get_auth_service),
        ) -> Union[MessageResponse, JSONResponse]:
            """Create a new hospital enterprise resource."""
            result = service.register_enterprise(
                enterprise_name=payload.enterprise_name,
                login_id=payload.enterprise_id,
                raw_password=payload.enterprise_pw,
            )
            if not result.success:
                return JSONResponse(
                    status_code=status.HTTP_409_CONFLICT,
                    content={"error": result.error_message or "Registration conflict."},
                )
            return MessageResponse(message="ok")

        @self.router.post(
            "/auth/members/sessions",
            response_model=MemberLoginResponse,
            responses={401: {"model": MessageResponse}},
        )
        def create_member_session(
            payload: MemberLoginRequest,
            response: Response,
            service: AuthService = Depends(get_auth_service),
            settings: Settings = Depends(get_app_settings),
        ) -> Union[MemberLoginResponse, JSONResponse]:
            """Authenticate a patient member and issue a signed JWT token + HttpOnly cookie."""
            result = service.authenticate_member(
                phone_number=payload.phone_num,
                rr_number=payload.rr_num,
            )
            if not result.success:
                return JSONResponse(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    content={"message": "Invalid credentials!"},
                )
            token = result.token or ""
            self._set_auth_cookie(response, token=token, settings=settings)
            return MemberLoginResponse(user_name=result.display_name or "", token=token)

        @self.router.delete("/auth/members/sessions", response_model=MessageResponse)
        def delete_member_session(
            request: Request,
            response: Response,
            _payload: Optional[MemberLogoutRequest] = Body(default=None),
            security_service: SecurityService = Depends(get_security_service),
            settings: Settings = Depends(get_app_settings),
        ) -> MessageResponse:
            """Revoke active patient member JWT (`jti`) and clear HttpOnly session cookie."""
            token = extract_access_token(request)
            if token:
                security_service.revoke_access_token(token)
            self._clear_auth_cookie(response, settings=settings)
            return MessageResponse(message="Logout successful!")

        @self.router.post(
            "/auth/enterprises/sessions",
            response_model=EnterpriseLoginResponse,
            responses={401: {"model": MessageResponse}},
        )
        def create_enterprise_session(
            payload: EnterpriseLoginRequest,
            response: Response,
            service: AuthService = Depends(get_auth_service),
            settings: Settings = Depends(get_app_settings),
        ) -> Union[EnterpriseLoginResponse, JSONResponse]:
            """Authenticate a hospital enterprise and issue a signed JWT token + HttpOnly cookie."""
            result = service.authenticate_enterprise(
                login_id=payload.enterprise_id,
                raw_password=payload.enterprise_pw,
            )
            if not result.success:
                return JSONResponse(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    content={"message": "Invalid credentials!"},
                )
            token = result.token or ""
            self._set_auth_cookie(response, token=token, settings=settings)
            return EnterpriseLoginResponse(
                enterprise_name=result.display_name or "",
                token=token,
            )

        @self.router.delete("/auth/enterprises/sessions", response_model=MessageResponse)
        def delete_enterprise_session(
            request: Request,
            response: Response,
            _payload: Optional[EnterpriseLogoutRequest] = Body(default=None),
            security_service: SecurityService = Depends(get_security_service),
            settings: Settings = Depends(get_app_settings),
        ) -> MessageResponse:
            """Revoke active enterprise JWT (`jti`) and clear HttpOnly session cookie."""
            token = extract_access_token(request)
            if token:
                security_service.revoke_access_token(token)
            self._clear_auth_cookie(response, settings=settings)
            return MessageResponse(message="Logout successful!")


auth_router = AuthRouter().router
