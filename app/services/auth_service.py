"""Business service for normalized member & enterprise registration and authentication."""

from dataclasses import dataclass
from typing import Optional

from app.core.security import SecurityService
from app.models.entities import Enterprise, User
from app.repositories.auth_repository import EnterpriseRepository, UserRepository


@dataclass(frozen=True)
class AuthOperationResult:
    """Structured outcome returned by authentication and registration operations."""

    success: bool
    display_name: Optional[str] = None
    token: Optional[str] = None
    error_message: Optional[str] = None


class AuthService:
    """Coordinates member and enterprise registration, verification, and token issuance."""

    MEMBER_CONFLICT_MESSAGE = "An account with the provided information already exists."
    ENTERPRISE_CONFLICT_MESSAGE = "Unable to complete registration with the provided credentials."

    def __init__(
        self,
        *,
        user_repository: UserRepository,
        enterprise_repository: EnterpriseRepository,
        security_service: SecurityService,
    ) -> None:
        """Initialize the service with account repositories and cryptographic service."""
        self.user_repository = user_repository
        self.enterprise_repository = enterprise_repository
        self.security = security_service

    @staticmethod
    def _normalize_digits(value: str) -> str:
        """Strip hyphens and outer whitespace from phone/RRN inputs."""
        return value.replace("-", "").strip()

    def register_member(
        self,
        *,
        user_name: str,
        phone_number: str,
        rr_number: str,
    ) -> AuthOperationResult:
        """Register a new patient member with indexed `rr_blind_index` and AES-256-GCM.

        Returns a unified conflict error message to prevent phone/RRN enumeration.
        """
        clean_name = user_name.strip()
        clean_phone = self._normalize_digits(phone_number)
        clean_rr = self._normalize_digits(rr_number)

        blind_index = self.security.compute_pii_blind_index(clean_rr)
        legacy_cipher = (
            self.security.encrypt_legacy_aes_cbc(clean_rr)
            if self.security.allow_legacy_crypto
            else None
        )
        raw_rr = clean_rr if self.security.allow_legacy_crypto else None

        existing_matches = self.user_repository.find_duplicates(
            phone_number=clean_phone,
            rr_blind_index=blind_index,
            legacy_rr_cipher=legacy_cipher,
            raw_rr_number=raw_rr,
        )

        for existing in existing_matches:
            if existing.phone_number == clean_phone:
                return AuthOperationResult(
                    success=False,
                    error_message=self.MEMBER_CONFLICT_MESSAGE,
                )
            matched_rr, _ = self.security.verify_pii(
                clean_rr,
                existing.resident_registration_number or "",
            )
            if matched_rr or existing.rr_blind_index == blind_index:
                return AuthOperationResult(
                    success=False,
                    error_message=self.MEMBER_CONFLICT_MESSAGE,
                )

        encrypted_rr = self.security.encrypt_pii(clean_rr)
        new_user = User(
            name=clean_name,
            phone_number=clean_phone,
            resident_registration_number=encrypted_rr,
            rr_blind_index=blind_index,
        )
        self.user_repository.add(new_user)
        self.user_repository.session.commit()
        return AuthOperationResult(success=True, display_name=clean_name)

    def authenticate_member(
        self,
        *,
        phone_number: str,
        rr_number: str,
    ) -> AuthOperationResult:
        """Authenticate a patient member, upgrading legacy rows only when allowed."""
        clean_phone = self._normalize_digits(phone_number)
        clean_rr = self._normalize_digits(rr_number)

        user = self.user_repository.find_by_phone(clean_phone)
        if user is None:
            return AuthOperationResult(success=False, error_message="Invalid credentials!")

        is_valid, needs_upgrade = self.security.verify_pii(
            clean_rr,
            user.resident_registration_number or "",
        )
        if not is_valid:
            return AuthOperationResult(success=False, error_message="Invalid credentials!")

        blind_index = self.security.compute_pii_blind_index(clean_rr)
        if needs_upgrade or user.rr_blind_index != blind_index:
            user.resident_registration_number = self.security.encrypt_pii(clean_rr)
            user.rr_blind_index = blind_index
            self.user_repository.session.commit()

        token = self.security.create_access_token(
            subject=str(user.id),
            role="member",
            name=user.name,
        )
        return AuthOperationResult(success=True, display_name=user.name, token=token)

    def register_enterprise(
        self,
        *,
        enterprise_name: str,
        login_id: str,
        raw_password: str,
    ) -> AuthOperationResult:
        """Register a new hospital enterprise account and auto-link matching directory hospital."""
        clean_name = enterprise_name.strip()
        clean_login_id = login_id.strip()

        if self.enterprise_repository.find_by_login_id(clean_login_id) is not None:
            return AuthOperationResult(
                success=False,
                error_message=self.ENTERPRISE_CONFLICT_MESSAGE,
            )

        matched_hospital_id = self.enterprise_repository.find_matching_hospital_id(clean_name)
        hashed_password = self.security.hash_password(raw_password)
        new_enterprise = Enterprise(
            hospital_id=matched_hospital_id,
            name=clean_name,
            login_id=clean_login_id,
            password_hash=hashed_password,
        )
        self.enterprise_repository.add(new_enterprise)
        self.enterprise_repository.session.commit()
        return AuthOperationResult(success=True, display_name=clean_name)

    def authenticate_enterprise(
        self,
        *,
        login_id: str,
        raw_password: str,
    ) -> AuthOperationResult:
        """Authenticate a hospital enterprise, upgrading legacy seed passwords when allowed."""
        clean_login_id = login_id.strip()
        enterprise = self.enterprise_repository.find_by_login_id(clean_login_id)
        if enterprise is None:
            return AuthOperationResult(success=False, error_message="Invalid credentials!")

        is_valid, needs_rehash = self.security.verify_password(
            raw_password,
            enterprise.password_hash or "",
        )
        if not is_valid:
            return AuthOperationResult(success=False, error_message="Invalid credentials!")

        if needs_rehash:
            enterprise.password_hash = self.security.hash_password(raw_password)
            self.enterprise_repository.session.commit()

        token = self.security.create_access_token(
            subject=str(enterprise.id),
            role="enterprise",
            name=enterprise.name,
        )
        return AuthOperationResult(success=True, display_name=enterprise.name, token=token)
