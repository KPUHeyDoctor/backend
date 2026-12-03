# Codex Operational Checklist — HeyDoctor Backend (FastAPI)

상세 개발·보안 규칙은 루트의 `AGENTS.md`를 따릅니다.

- **일관성**: FastAPI + Pydantic v2 + SQLAlchemy 2.0 OOP 계층(`Router → Service → Repository → Entity`), 타입 힌트·docstring 필수, `joinedload`/JOIN으로 N+1 방지.
- **보안**: 파라미터화 SQL 필수, 시크릿 환경변수화(`Settings`), `PBKDF2-HMAC-SHA256` 비밀번호 해싱, `AES-256-GCM` PII 암호화, `/admin` 세션·CSRF·Open Redirect 방어.
- **검증**: 수정 후 `pytest -v` 및 `python -m compileall app tests`로 검증합니다.
