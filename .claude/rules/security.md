# Backend Security Rules

- **SQL 인젝션 금지**: 문자열 조합 SQL을 금지하고 SQLAlchemy 2.0 파라미터화 쿼리만 사용합니다.
- **시크릿 보호**: `SECRET_KEY`, `ENCRYPTION_KEY`, `DATABASE_URL`, `ADMIN_PASSWORD`를 하드코딩하지 않고 환경변수(`Settings`)로 주입합니다.
- **PII & 비밀번호 보호**:
  - 주민등록번호는 랜덤 Nonce 기반 `AES-256-GCM` + `HMAC-SHA256` 블라인드 인덱스로 암호화합니다(`pycrypto`/제로 IV 금지).
  - 비밀번호는 솔트 기반 `PBKDF2-HMAC-SHA256`으로 해싱하고 `hmac.compare_digest`로 검증합니다.
- **Admin 보안**: `/admin` 및 `/api/admin/*` 접근 시 서명 쿠키 세션 인증, POST CSRF 검증, Open Redirect 차단을 유지합니다.
- **운영 하드닝**: `APP_DEBUG=false`, 명시적 `CORS_ALLOWED_ORIGINS` 화이트리스트, 비루트 Docker 실행(`appuser`)을 유지합니다.
