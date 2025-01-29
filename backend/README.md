# Backend

이 디렉터리는 Belcro-next 프로젝트의 FastAPI 백엔드 코드를 포함합니다.

## 주요 역할

- API 엔드포인트 제공
- RAG (Retrieval-Augmented Generation) 로직 처리
- 데이터 크롤링, 임베딩, 검색 수행

## 규칙

- 모든 비즈니스 로직은 `services` 디렉터리 내에 모듈화하여 작성합니다.
- API 엔드포인트는 `api` 디렉터리 하위에 버전별로 그룹화하여 추가합니다.
- 외부와 통신하는 데이터 모델은 `models` 디렉터리에 Pydantic 모델로 정의합니다.
- 자세한 규칙은 최상위 `docs/CONVENTIONS.md` 파일을 참고하세요.
