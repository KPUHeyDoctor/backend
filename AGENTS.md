# HeyDoctor Backend - AI Agent & Engineering Guide

이 문서는 `backend` 레포지토리의 **단일 진실 공급원(Single Source of Truth)** 개발 규칙입니다. 모든 AI 코딩 에이전트(Claude Code, Codex, Gemini/Antigravity)와 개발자는 코드 작성·수정·리뷰 시 본 규칙을 준수해야 합니다.

---

## 1. 프로젝트 개요 및 기술 스택

- **Language**: Python 3.12+
- **Framework**: FastAPI (ASGI / `uvicorn`), Pydantic v2 (`pydantic-settings`), Jinja2 (Django-style Admin)
- **Database**: MySQL 5.7/8.0 (`SQLAlchemy 2.0` + `PyMySQL`, 테스트용 SQLite 지원)
- **Security / Crypto**: `cryptography` (AES-256-GCM + HMAC-SHA256 블라인드 인덱스), PBKDF2-HMAC-SHA256 비밀번호 해싱, `PyJWT`, `itsdangerous` (Admin 서명 쿠키 + CSRF)

### 디렉토리 구조
- `app/main.py`: `HeyDoctorApplication` FastAPI 팩토리, CORS, 예외 핸들러, 라우터·Admin 마운트
- `app/core/`: `config.py`(`Settings`), `database.py`(`DatabaseManager` 커넥션 풀), `security.py`(`SecurityService`)
- `app/models/entities.py`: 3NF 정규화 SQLAlchemy 2.0 ORM 엔티티 (`Region`, `Department`, `Hospital`, `HospitalDepartment`, `User`, `Enterprise`, `Doctor`, `Reservation`)
- `app/schemas/`: Pydantic v2 요청/응답 DTO
- `app/repositories/`: `BaseRepository` 및 도메인별 파라미터화 ORM 리포지토리
- `app/services/`: 도메인 비즈니스 로직 서비스 (`HospitalService`, `AuthService`, `ReservationService`, `HistoryService`)
- `app/api/`: DI 프로바이더(`dependencies.py`) 및 OOP 라우터(`routers/`)
- `app/admin/`: Django Admin 스타일 웹 관리 인터페이스 (`/admin`, `ModelAdmin`, `TabularInline`, `AdminSite`, CSS/Jinja2 템플릿)
- `tests/`: API 호환성·보안·N+1·Admin 통합 테스트 (`pytest`)

### 주요 명령어
```bash
pytest -v                                            # 전체 테스트 실행
python -m compileall app tests                       # 문법 검사
uvicorn app.main:app --host 0.0.0.0 --port 28419      # ASGI 서버 실행
```

---

## 2. 코드 컨벤션 (Coding Conventions)

### 2.1 Python & OOP 설계
- PEP 8(4칸 들여쓰기, LF 개행, `snake_case` 함수/변수/모듈, `PascalCase` 클래스, `UPPER_SNAKE_CASE` 상수)과 완전한 타입 힌트를 준수합니다.
- **계층 분리(Layered OOP)**: `Router → Service → Repository → ORM Model` 책임을 엄격히 분리합니다. 라우터나 서비스에서 직접 SQL을 실행하지 않습니다.
- **Docstring 필수**: 모든 클래스와 공개 메서드에 역할·인자·반환값을 명확히 설명하는 docstring을 작성합니다.

### 2.2 FastAPI, Pydantic, SQLAlchemy 성능 규칙
- **의존성 주입(`Depends`)**: 세션과 서비스는 `app/api/dependencies.py`의 프로바이더로 주입합니다.
- **N+1 쿼리 방지**: 연관 모델(`Doctor.enterprise`, `UserHistory.user`, `UserHistory.doctor`)을 조회·표시할 때는 반드시 명시적 `JOIN` 또는 `joinedload()` / `selectinload()`를 사용합니다.
- **SQL 집계 & 페이징**: 카운트와 페이지네이션은 Python 메모리 적재 대신 `func.count()`, `OFFSET/LIMIT`으로 DB에서 직접 처리합니다.
- **단일 트랜잭션**: 요청당 커넥션 풀 세션을 하나만 열고 예외 시 롤백, 종료 시 반드시 반환합니다.
- **로깅**: `print()` 대신 표준 `logging` 모듈을 사용합니다.

---

## 3. 보안 및 안전 코딩 규칙 (Security & Safety Rules)

HeyDoctor 백엔드는 환자 주민등록번호(`rrNum`), 전화번호, 병원 계정 비밀번호, 관리자 대시보드를 처리합니다. 아래 규칙은 **예외 없이 필수**입니다.

### 3.1 SQL 인젝션 원천 차단
- 문자열 조합 SQL(f-string, `%`, `.format()`, `+`)은 **절대 금지**합니다. 모든 쿼리는 SQLAlchemy 2.0 파라미터화 표현식으로만 작성합니다.

### 3.2 시크릿 및 환경변수
- DB 비밀번호, `SECRET_KEY`, `ENCRYPTION_KEY`, `ADMIN_PASSWORD`를 코드에 하드코딩하지 않습니다. `.env`(gitignored)와 환경변수로만 주입하며, 프로덕션 기동 시 기본값이 남아있으면 `Settings`가 즉시 실패(fail-fast)합니다.

### 3.3 암호화 및 비밀번호 보안
- **주민등록번호(PII)**: 매 암호화마다 CSPRNG 12바이트 랜덤 Nonce를 사용하는 `AES-256-GCM` + 키 기반 `HMAC-SHA256` 블라인드 인덱스(`v2:`)로 저장합니다. 고정/제로 IV 및 취약한 `pycrypto` 사용을 금지합니다.
- **비밀번호**: 평문 저장 금지. 솔트가 포함된 `PBKDF2-HMAC-SHA256` (600,000 iterations) 이상으로 해싱하고 `hmac.compare_digest()`로 검증합니다.
- **로그/응답 마스킹**: 주민등록번호, 비밀번호, 토큰을 로그·에러 응답·Admin 테이블 평문에 노출하지 않습니다.

### 3.4 인증, Admin, CORS, 운영 하드닝
- 자격증명/상태 변경 엔드포인트(`/api/v1/members`, `/api/v1/enterprises`, `/api/v1/auth/*/sessions`, `/api/v1/reservations`)는 리소스 중심 REST v1 규칙(복수형 명사, URI 내 동사 금지, `GET`/`POST`/`PATCH`/`DELETE` 및 `201`/`401`/`404`/`409` 표준 상태 코드)을 준수합니다.
- `/admin` 및 `/api/v1/admin/*`은 서명된 `HttpOnly` / `SameSite=Lax` 세션 쿠키와 CSRF 토큰 검증, Open Redirect 방지(`sanitize_next_url`)를 필수로 적용합니다.
- 프로덕션에서 `APP_DEBUG=false`, 명시적 `CORS_ALLOWED_ORIGINS` 화이트리스트, 비루트 컨테이너(`appuser`) 실행을 유지합니다.

---

## 4. 작업 전후 체크리스트

1. 모든 쿼리가 파라미터화되어 있고 N+1 위험이 없는가?
2. 하드코딩된 시크릿·평문 비밀번호·약한 암호화가 없는가?
3. 모든 신규/수정 클래스와 메서드에 타입 힌트와 docstring이 작성되었는가?
4. `pytest -v` 및 `python -m compileall app tests`가 모두 통과하는가?
5. 에러 응답이 스택 트레이스나 내부 SQL 정보를 노출하지 않는가?
