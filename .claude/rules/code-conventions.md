# Backend Code Conventions

- **PEP 8 & 타입 힌트**: 4칸 들여쓰기, LF 개행, `snake_case`(함수·변수·모듈), `PascalCase`(클래스), `UPPER_SNAKE_CASE`(상수), 모든 클래스·공개 메서드에 docstring과 타입 힌트 작성.
- **FastAPI OOP 계층 구조**: `Router → Service → Repository → ORM Entity` 계층과 `Depends` 의존성 주입을 유지하며 라우터에 DB 로직을 직접 넣지 않습니다.
- **N+1 및 성능 관리**: FK 연관 객체 조회 시 반드시 명시적 `JOIN` 또는 `joinedload()`를 사용하고, 집계·페이징은 `func.count()`와 `LIMIT/OFFSET`으로 SQL에서 처리합니다.
- **API 계약 및 검증**: Pydantic v2 스키마로 입출력을 검증하고, 자격증명/상태 변경 API는 `POST`만 허용하며 내부 예외를 클라이언트에 노출하지 않습니다.
- **로깅**: `print()` 대신 표준 `logging` 모듈을 사용합니다.
