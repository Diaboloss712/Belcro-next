from pydantic import BaseModel
from typing import List


class Source(BaseModel):
    """답변의 출처 정보를 담는 Pydantic 모델입니다."""
    url: str
    title: str
    snippet: str


class QueryResponse(BaseModel):
    """API 응답의 형식을 정의하는 Pydantic 모델입니다."""
    answer: str
    sources: List[Source]
    selected_components: List[str] = []
