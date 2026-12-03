"""Declarative ModelAdmin definitions for all 3NF normalized HeyDoctor tables."""

from typing import Any, Dict, List, Sequence, Tuple

from sqlalchemy.orm import Session, joinedload, selectinload

from app.admin.base import AdminAction, FieldSpec, FilterSpec, ModelAdmin, TabularInline
from app.core.security import SecurityService
from app.models.entities import (
    Department,
    Doctor,
    Enterprise,
    Hospital,
    HospitalDepartment,
    Region,
    Reservation,
    User,
)


def _bulk_mark_reservations(
    session: Session,
    objects: List[Reservation],
    *,
    confirmed: bool,
) -> Tuple[int, str]:
    """Update confirmation status for selected reservations atomically."""
    for item in objects:
        item.is_confirmed = confirmed
    session.flush()
    label = "확인 완료" if confirmed else "미확인(대기)"
    return len(objects), f"{len(objects)}건의 예약 내역을 '{label}' 상태로 변경했습니다."


class RegionAdmin(ModelAdmin):
    """Admin configuration for the normalized `regions` master table."""

    model = Region
    slug = "region"
    app_label = "Hospital Directory"
    verbose_name = "지역"
    verbose_name_plural = "지역 마스터"

    list_display = (("id", "ID"), ("name", "시군명"))
    list_display_links = ("id", "name")
    sortable_fields = {"id": Region.id, "name": Region.name}
    search_fields = (Region.name,)
    default_ordering = "id"

    form_fields = (FieldSpec("name", "시군명", required=True),)


class DepartmentAdmin(ModelAdmin):
    """Admin configuration for the normalized `departments` master table."""

    model = Department
    slug = "department"
    app_label = "Hospital Directory"
    verbose_name = "진료과"
    verbose_name_plural = "진료과 마스터"

    list_display = (("id", "ID"), ("name", "진료과명"))
    list_display_links = ("id", "name")
    sortable_fields = {"id": Department.id, "name": Department.name}
    search_fields = (Department.name,)
    default_ordering = "name"

    form_fields = (FieldSpec("name", "진료과명", required=True),)


class HospitalAdmin(ModelAdmin):
    """Admin configuration for the normalized `hospitals` table with M:N department inline."""

    model = Hospital
    slug = "hospital"
    app_label = "Hospital Directory"
    verbose_name = "병원"
    verbose_name_plural = "병원 목록"

    list_display = (
        ("id", "ID"),
        ("name", "병원명"),
        ("region_name", "지역"),
        ("departments_summary", "진료과"),
        ("operating_hours_display", "영업시간"),
        ("phone_number", "전화번호"),
    )
    list_display_links = ("id", "name")
    sortable_fields = {
        "id": Hospital.id,
        "name": Hospital.name,
        "region_name": Hospital.region_id,
        "operating_hours_display": Hospital.open_time,
    }
    search_fields = (
        Hospital.name,
        Hospital.road_address,
        Hospital.phone_number,
        Region.name,
    )
    list_filter = (
        FilterSpec("region_id", "지역", related_model=Region, related_label_attr="name"),
        FilterSpec("open_time", "오픈 시간"),
        FilterSpec("close_time", "마감 시간"),
    )
    default_ordering = "id"

    form_fields = (
        FieldSpec("name", "병원명", required=True),
        FieldSpec("region_id", "지역 (Region)", input_type="select", related_model=Region, required=True),
        FieldSpec("road_address", "도로명 주소"),
        FieldSpec("phone_number", "전화번호"),
        FieldSpec("open_time", "오픈 시간", help_text="HH:MM 형식 (예: 09:00)"),
        FieldSpec("close_time", "마감 시간", help_text="HH:MM 형식 (예: 18:00)"),
        FieldSpec("latitude", "위도 (DECIMAL)", input_type="decimal"),
        FieldSpec("longitude", "경도 (DECIMAL)", input_type="decimal"),
    )
    inlines = (
        TabularInline(
            model=HospitalDepartment,
            target_slug=None,
            fk_field="hospital_id",
            row_pk_attr="department_id",
            verbose_name="진료과 매핑",
            verbose_name_plural="운영 진료과 (M:N 매핑)",
            fields=(
                FieldSpec("department_id", "진료과", input_type="select", related_model=Department, required=True),
            ),
        ),
    )

    def get_load_options(self) -> Sequence[Any]:
        """Eagerly load `region` and M:N `department_links -> department` without N+1 queries."""
        return (
            joinedload(Hospital.region),
            selectinload(Hospital.department_links).joinedload(HospitalDepartment.department),
        )

    def display_region_name(self, obj: Hospital) -> str:
        """Display eagerly loaded region name."""
        return obj.region.name if obj.region else "-"

    def display_operating_hours_display(self, obj: Hospital) -> str:
        """Display combined `open_time~close_time` hours."""
        return obj.operating_hours or "-"

    def display_departments_summary(self, obj: Hospital) -> str:
        """Display concise summary of eagerly loaded M:N departments."""
        names = [link.department.name for link in obj.department_links if link.department is not None]
        if len(names) <= 3:
            return ", ".join(names) or "-"
        return f"{', '.join(names[:3])} 외 {len(names) - 3}개"


class UserAdmin(ModelAdmin):
    """Admin configuration for normalized `users` accounts with PII masking and blind index."""

    model = User
    slug = "user"
    app_label = "Accounts & Auth"
    verbose_name = "회원"
    verbose_name_plural = "회원 목록"

    list_display = (
        ("id", "ID"),
        ("name", "이름"),
        ("phone_number", "전화번호"),
        ("masked_rrn", "주민등록번호 (암호화)"),
    )
    list_display_links = ("id", "name")
    sortable_fields = {
        "id": User.id,
        "name": User.name,
        "phone_number": User.phone_number,
    }
    search_fields = (User.name, User.phone_number)
    default_ordering = "-id"

    form_fields = (
        FieldSpec("name", "이름", required=True),
        FieldSpec("phone_number", "전화번호", required=True, help_text="하이픈(-)은 자동 제거됩니다."),
        FieldSpec(
            "resident_registration_number",
            "주민등록번호",
            input_type="password",
            required=True,
            sensitive=True,
            help_text="저장 시 AES-256-GCM 암호화 및 HMAC 블라인드 인덱스가 자동 생성됩니다. 수정 시 비워두면 기존 값이 유지됩니다.",
        ),
    )
    inlines = (
        TabularInline(
            model=Reservation,
            target_slug="reservation",
            fk_field="user_id",
            verbose_name="예약 내역",
            verbose_name_plural="회원의 예약 내역",
            fields=(
                FieldSpec("doctor_id", "의사", input_type="select", related_model=Doctor, required=True),
                FieldSpec("reservation_time", "예약 시간", required=True),
                FieldSpec("is_confirmed", "확인 여부", input_type="checkbox"),
            ),
        ),
    )

    def display_masked_rrn(self, obj: User) -> str:
        """Mask encrypted resident registration number in changelist views."""
        return SecurityService.mask_sensitive(obj.resident_registration_number)

    def transform_field_value(
        self,
        field_name: str,
        value: str,
        security_service: SecurityService,
    ) -> str:
        """Normalize digits and encrypt RRN with AES-256-GCM before saving."""
        if field_name == "phone_number":
            return value.replace("-", "").strip()
        if field_name == "resident_registration_number":
            clean_rr = value.replace("-", "").strip()
            return security_service.encrypt_pii(clean_rr)
        return value

    def post_apply_form_data(
        self,
        *,
        instance: User,
        form_data: Dict[str, Any],
        security_service: SecurityService,
    ) -> None:
        """Keep `rr_blind_index` synchronized whenever RRN is provided in Admin."""
        raw_rr = form_data.get("resident_registration_number")
        if isinstance(raw_rr, str) and raw_rr.strip():
            clean_rr = raw_rr.replace("-", "").strip()
            instance.rr_blind_index = security_service.compute_pii_blind_index(clean_rr)


class EnterpriseAdmin(ModelAdmin):
    """Admin configuration for normalized `enterprises` accounts with Doctor inline editing."""

    model = Enterprise
    slug = "enterprise"
    app_label = "Accounts & Auth"
    verbose_name = "기업(병원) 계정"
    verbose_name_plural = "기업(병원) 계정 목록"

    eager_load_attrs = (Enterprise.hospital,)
    list_display = (
        ("id", "ID"),
        ("name", "병원명"),
        ("login_id", "로그인 아이디"),
        ("linked_hospital", "연결된 디렉토리 병원"),
        ("masked_password", "비밀번호 (해시)"),
    )
    list_display_links = ("id", "name")
    sortable_fields = {
        "id": Enterprise.id,
        "name": Enterprise.name,
        "login_id": Enterprise.login_id,
    }
    search_fields = (Enterprise.name, Enterprise.login_id)
    default_ordering = "-id"

    form_fields = (
        FieldSpec("name", "병원명", required=True),
        FieldSpec("login_id", "로그인 아이디", required=True),
        FieldSpec(
            "hospital_id",
            "연결된 디렉토리 병원 (선택)",
            input_type="select",
            related_model=Hospital,
            required=False,
        ),
        FieldSpec(
            "password_hash",
            "비밀번호",
            input_type="password",
            required=True,
            sensitive=True,
            help_text="저장 시 PBKDF2-HMAC-SHA256으로 자동 해싱됩니다. 수정 시 비워두면 기존 비밀번호가 유지됩니다.",
        ),
    )
    inlines = (
        TabularInline(
            model=Doctor,
            target_slug="doctor",
            fk_field="enterprise_id",
            verbose_name="소속 의사",
            verbose_name_plural="소속 의사 목록",
            fields=(
                FieldSpec("name", "의사명", required=True),
                FieldSpec("department_id", "진료과", input_type="select", related_model=Department, required=True),
                FieldSpec("specialty", "전문분야"),
                FieldSpec("off_schedule", "휴진 일정"),
            ),
        ),
    )

    def display_linked_hospital(self, obj: Enterprise) -> str:
        """Display eagerly loaded directory hospital name if linked."""
        return obj.hospital.name if obj.hospital else "-"

    def display_masked_password(self, obj: Enterprise) -> str:
        """Mask enterprise password hash in changelist views."""
        return SecurityService.mask_sensitive(obj.password_hash)

    def transform_field_value(
        self,
        field_name: str,
        value: str,
        security_service: SecurityService,
    ) -> str:
        """Hash enterprise passwords automatically before saving."""
        if field_name == "password_hash":
            return security_service.hash_password(value)
        return value


class DoctorAdmin(ModelAdmin):
    """Admin configuration for normalized `doctors` with eager enterprise & department loads."""

    model = Doctor
    slug = "doctor"
    app_label = "Reservations"
    verbose_name = "의사"
    verbose_name_plural = "의사 목록"

    eager_load_attrs = (Doctor.enterprise, Doctor.department)
    list_display = (
        ("id", "ID"),
        ("name", "의사명"),
        ("department_name", "진료과"),
        ("enterprise_name", "소속 병원"),
        ("off_schedule", "휴진 일정"),
        ("specialty", "전문분야"),
    )
    list_display_links = ("id", "name")
    sortable_fields = {
        "id": Doctor.id,
        "name": Doctor.name,
        "department_name": Doctor.department_id,
        "enterprise_name": Doctor.enterprise_id,
    }
    search_fields = (Doctor.name, Doctor.specialty, Department.name, Enterprise.name)
    list_filter = (
        FilterSpec("department_id", "진료과", related_model=Department, related_label_attr="name"),
        FilterSpec("enterprise_id", "소속 병원", related_model=Enterprise, related_label_attr="name"),
    )
    default_ordering = "id"

    form_fields = (
        FieldSpec("name", "의사명", required=True),
        FieldSpec(
            "department_id",
            "진료과 (Department)",
            input_type="select",
            related_model=Department,
            required=True,
        ),
        FieldSpec(
            "enterprise_id",
            "소속 병원 (Enterprise)",
            input_type="select",
            related_model=Enterprise,
            required=True,
        ),
        FieldSpec("specialty", "전문분야 / 학력", input_type="textarea"),
        FieldSpec("off_schedule", "휴진 일정"),
    )
    inlines = (
        TabularInline(
            model=Reservation,
            target_slug="reservation",
            fk_field="doctor_id",
            verbose_name="예약 내역",
            verbose_name_plural="담당 예약 내역",
            fields=(
                FieldSpec("user_id", "환자", input_type="select", related_model=User, required=True),
                FieldSpec("reservation_time", "예약 시간", required=True),
                FieldSpec("is_confirmed", "확인 여부", input_type="checkbox"),
            ),
        ),
    )

    def display_enterprise_name(self, obj: Doctor) -> str:
        """Display eagerly loaded enterprise hospital name without N+1."""
        return obj.enterprise.name if obj.enterprise else "-"

    def display_department_name(self, obj: Doctor) -> str:
        """Display eagerly loaded normalized department name without N+1."""
        return obj.department.name if obj.department else "-"


class ReservationAdmin(ModelAdmin):
    """Admin configuration for normalized `reservations` with bulk confirmation actions."""

    model = Reservation
    slug = "reservation"
    app_label = "Reservations"
    verbose_name = "예약 내역"
    verbose_name_plural = "예약 내역 목록"

    eager_load_attrs = (Reservation.user, Reservation.doctor)
    list_display = (
        ("id", "ID"),
        ("user_name", "예약 환자"),
        ("doctor_name", "담당 의사"),
        ("reservation_time", "예약 시간"),
        ("is_confirmed", "확인 여부"),
    )
    list_display_links = ("id", "user_name")
    sortable_fields = {
        "id": Reservation.id,
        "reservation_time": Reservation.reservation_time,
        "is_confirmed": Reservation.is_confirmed,
    }
    search_fields = (Reservation.reservation_time, User.name, Doctor.name)
    list_filter = (
        FilterSpec("is_confirmed", "확인 여부", is_boolean=True),
        FilterSpec("reservation_time", "예약 시간"),
    )
    default_ordering = "-id"

    form_fields = (
        FieldSpec("user_id", "예약 환자", input_type="select", related_model=User, required=True),
        FieldSpec("doctor_id", "담당 의사", input_type="select", related_model=Doctor, required=True),
        FieldSpec("reservation_time", "예약 시간", required=True, help_text="예: 20:00"),
        FieldSpec("is_confirmed", "병원 확인 완료", input_type="checkbox"),
    )
    custom_actions = (
        AdminAction(
            name="mark_confirmed",
            label="선택한 예약 내역 확인 완료 처리",
            handler=lambda session, objs: _bulk_mark_reservations(session, objs, confirmed=True),
        ),
        AdminAction(
            name="mark_unconfirmed",
            label="선택한 예약 내역 미확인(대기) 처리",
            handler=lambda session, objs: _bulk_mark_reservations(session, objs, confirmed=False),
        ),
    )

    def display_user_name(self, obj: Reservation) -> str:
        """Display eagerly loaded patient name."""
        return obj.user.name if obj.user else "-"

    def display_doctor_name(self, obj: Reservation) -> str:
        """Display eagerly loaded doctor name."""
        return obj.doctor.name if obj.doctor else "-"


def get_default_model_admins() -> List[ModelAdmin]:
    """Instantiate and return all normalized HeyDoctor `ModelAdmin` registrations."""
    return [
        RegionAdmin(),
        DepartmentAdmin(),
        HospitalAdmin(),
        UserAdmin(),
        EnterpriseAdmin(),
        DoctorAdmin(),
        ReservationAdmin(),
    ]
