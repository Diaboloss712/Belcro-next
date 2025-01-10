# Models (`/backend/models`)

이 디렉터리는 Pydantic 모델을 사용하여 API의 데이터 구조를 정의합니다.

## 원칙

- 각 파일은 특정 도메인의 모델만 포함합니다. (예: `request.py`, `response.py`)

---

### `request.py` (예정)

- **역할**: API 요청 본문의 형식을 정의합니다.
- **예시**: `QueryRequest` 모델
    ```python
    from pydantic import BaseModel

    class QueryRequest(BaseModel):
        query: str
        user_id: str | None = None
    ```

### `response.py` (예정)

- **역할**: API 응답의 형식을 정의합니다.
- **예시**: `QueryResponse` 모델
    ```python
    from pydantic import BaseModel, Field
    from typing import List

    class Source(BaseModel):
        url: str
        title: str
        snippet: str

    class QueryResponse(BaseModel):
        answer: str
        sources: List[Source]
    ```
