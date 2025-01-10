from pydantic import BaseModel


class QueryRequest(BaseModel):
    """API 요청 본문의 형식을 정의하는 Pydantic 모델입니다."""
    query: str
    source: str = "bootstrap"  # bootstrap, react, tailwind
    user_id: str | None = None
