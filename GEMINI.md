# GEMINI.md — HeyDoctor Backend

이 프로젝트의 핵심 개발 컨벤션 및 보안 규칙은 `AGENTS.md`에 정의되어 있습니다. 작업 전 반드시 `AGENTS.md` 및 `.gemini/rules/`의 규칙을 준수하세요.

@AGENTS.md

## Gemini / Antigravity 추가 지침
- `.gemini/rules/code-conventions.md`와 `.gemini/rules/security.md`의 세부 기준을 함께 준수합니다.
- SQL 인젝션(f-string SQL), 평문 비밀번호 저장, 하드코딩된 DB/암호화 키, 제로 IV AES, `debug=True` 등 치명적 보안 이슈가 수정 대상 코드에 존재하면 즉시 안전하게 수정하거나 사용자에게 명시적으로 경고합니다.
- 변경 완료 전 문법 검사(`python -m py_compile`) 및 관련 테스트로 검증합니다.
