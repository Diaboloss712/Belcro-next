# API v1 (`/api/v1`)

이 디렉터리는 API 버전 1의 엔드포인트 라우터를 정의합니다.

---

### `chat.py` (예정)

- **역할**: `/api/v1/chat` 엔드포인트를 제공하는 API 라우터.
- **라이브러리**: `fastapi`.
- **작동 방식**:
    - `APIRouter`로 `/chat` 경로를 정의합니다.
    - `POST /` 엔드포인트에서 사용자의 `QueryRequest`를 받습니다.
    - FastAPI의 `Depends`를 통해 `services.llm`의 RAG 파이프라인 서비스를 주입받아 실행합니다.
    - 실행 결과를 `QueryResponse` 모델에 맞춰 가공한 후 JSON으로 응답합니다.
- **규칙**: HTTP 요청을 서비스 계층으로 전달하고, 결과를 HTTP 응답으로 변환하는 역할만 수행합니다. 비즈니스 로직을 절대 포함하지 않습니다.
