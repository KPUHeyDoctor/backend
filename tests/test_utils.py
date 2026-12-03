"""Unit tests for `app.core.utils` case converters and `CamelSchema` JSON aliasing."""

from app.core.utils import (
    CaseConverter,
    camel_to_snake,
    convert_keys_to_camel,
    convert_keys_to_snake,
    snake_to_camel,
)
from app.schemas.auth import MemberJoinRequest, MemberLoginResponse
from app.schemas.reservation import DoctorResponse


def test_snake_to_camel_conversions() -> None:
    assert snake_to_camel("user_name") == "userName"
    assert snake_to_camel("history_boolean") == "historyBoolean"
    assert snake_to_camel("is_confirmed") == "isConfirmed"
    assert snake_to_camel("doctor_medical") == "doctorMedical"
    assert snake_to_camel("token") == "token"
    assert snake_to_camel("_private_key") == "_privateKey"
    assert snake_to_camel("a__b_c") == "aBC"
    assert snake_to_camel("") == ""
    assert CaseConverter.snake_to_camel("enterprise_id") == "enterpriseId"


def test_camel_to_snake_conversions() -> None:
    assert camel_to_snake("userName") == "user_name"
    assert camel_to_snake("historyTime") == "history_time"
    assert camel_to_snake("isConfirmed") == "is_confirmed"
    assert camel_to_snake("HTTPSConnection") == "https_connection"
    assert camel_to_snake("userID") == "user_id"
    assert camel_to_snake("getHTTPResponseCode") == "get_http_response_code"
    assert camel_to_snake("already_snake") == "already_snake"
    assert camel_to_snake("_privateKey") == "_private_key"
    assert camel_to_snake("") == ""
    assert CaseConverter.camel_to_snake("enterpriseName") == "enterprise_name"


def test_recursive_dict_key_conversions() -> None:
    snake_payload = {
        "user_name": "홍길동",
        "reservation_list": [
            {"doctor_name": "이다연", "is_confirmed": True},
        ],
        "meta_info": {"total_count": 1},
    }
    camel_payload = convert_keys_to_camel(snake_payload)
    assert camel_payload == {
        "userName": "홍길동",
        "reservationList": [
            {"doctorName": "이다연", "isConfirmed": True},
        ],
        "metaInfo": {"totalCount": 1},
    }
    assert convert_keys_to_snake(camel_payload) == snake_payload


def test_camel_schema_uses_snake_case_in_python_and_camel_case_in_json() -> None:
    # Accepts camelCase from frontend AND snake_case from Python callers
    from_camel = MemberJoinRequest.model_validate(
        {"userName": "홍길동", "phoneNum": "01012345678", "rrNum": "9501011234567"}
    )
    assert from_camel.user_name == "홍길동"
    assert from_camel.phone_num == "01012345678"
    assert from_camel.rr_num == "9501011234567"

    from_snake = MemberJoinRequest(
        user_name="홍길동",
        phone_num="01012345678",
        rr_num="9501011234567",
    )
    assert from_snake == from_camel

    # Serializes by alias to camelCase for frontend responses
    login_resp = MemberLoginResponse(user_name="홍길동", token="jwt-token")
    assert login_resp.model_dump(by_alias=True) == {"userName": "홍길동", "token": "jwt-token"}

    doctor = DoctorResponse(
        doctor_id=1,
        doctor_name="이다연",
        doctor_medical="내과",
        doctor_field="호흡기",
        doctor_time="일요일",
    )
    assert doctor.model_dump(by_alias=True) == {
        "doctorId": 1,
        "doctorName": "이다연",
        "doctorMedical": "내과",
        "doctorField": "호흡기",
        "doctorTime": "일요일",
    }
