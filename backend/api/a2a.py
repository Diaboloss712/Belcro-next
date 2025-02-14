"""
A2A (Agent-to-Agent) API 엔드포인트

Multi-Agent 시스템을 외부에 노출하는 REST API를 정의합니다.
"""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from typing import List, Dict, Any

from backend.services.multi_agent_graph import run_multi_agent


router = APIRouter(prefix="/a2a", tags=["A2A"])


class A2ARequest(BaseModel):
    """A2A 요청 모델"""
    query: str = Field(..., description="사용자 쿼리", min_length=1)
    doc_version: str = Field(
        default="bootstrap5.3",
        description="검색할 문서 버전"
    )
    enable_context7: bool = Field(
        default=False,
        description="Context7 코드베이스 검색 활성화"
    )
    repo_path: str | None = Field(
        default=None,
        description="Context7에서 검색할 코드베이스 경로"
    )


class AgentMessage(BaseModel):
    """Agent 메시지 모델"""
    agent: str
    action: str
    content: str


class A2AResponse(BaseModel):
    """A2A 응답 모델"""
    generated_code: str = Field(..., description="생성된 코드")
    messages: List[AgentMessage] = Field(
        default_factory=list,
        description="Agent 실행 히스토리"
    )
    rag_docs_count: int = Field(
        default=0,
        description="검색된 문서 수"
    )
    codebase_matches_count: int = Field(
        default=0,
        description="코드베이스 매칭 수"
    )
    error: str | None = Field(
        default=None,
        description="에러 메시지 (있는 경우)"
    )


@router.post("/ask", response_model=A2AResponse)
async def ask_multi_agent(request: A2ARequest) -> A2AResponse:
    """
    Multi-Agent 시스템을 통한 질의
    
    여러 Agent들이 협업하여 최적의 답변을 생성합니다:
    1. RAG Agent: Bootstrap/React/Tailwind 문서 검색
    2. Context7 Agent (선택적): 사용자 코드베이스 검색
    3. Code Generator Agent: 통합 결과로 코드 생성
    
    ## 예시
    
    ```json
    {
        "query": "부트스트랩으로 반응형 네비게이션 바 만들어줘",
        "doc_version": "bootstrap5.3",
        "enable_context7": false
    }
    ```
    
    ## 응답
    
    ```json
    {
        "generated_code": "<nav class=\"navbar\">...</nav>",
        "messages": [
            {"agent": "supervisor", "action": "routing", "content": "..."},
            {"agent": "rag_specialist", "action": "document_search", "content": "..."}
        ],
        "rag_docs_count": 5,
        "codebase_matches_count": 0
    }
    ```
    """
    try:
        # Multi-Agent 시스템 실행
        result = await run_multi_agent(
            query=request.query,
            doc_version=request.doc_version,
            enable_context7=request.enable_context7,
            repo_path=request.repo_path
        )
        
        # 응답 구성
        return A2AResponse(
            generated_code=result.get("generated_code", ""),
            messages=[
                AgentMessage(**msg)
                for msg in result.get("messages", [])
            ],
            rag_docs_count=len(result.get("rag_docs") or []),
            codebase_matches_count=len(
                result.get("codebase_context", {}).get("matches", [])
            ),
            error=result.get("error")
        )
    
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Multi-Agent 실행 중 오류 발생: {str(e)}"
        )


@router.get("/health")
async def health_check():
    """A2A 시스템 상태 확인"""
    return {
        "status": "ok",
        "agents": [
            "supervisor",
            "rag_specialist",
            "context7_specialist",
            "code_generator"
        ]
    }


@router.get("/agents")
async def list_agents():
    """사용 가능한 Agent 목록"""
    from backend.services.agents import (
        RAGAgent,
        Context7Agent,
        CodeGeneratorAgent,
        SupervisorAgent
    )
    
    agents = [
        {
            "name": RAGAgent().name,
            "description": RAGAgent().description
        },
        {
            "name": Context7Agent().name,
            "description": Context7Agent().description
        },
        {
            "name": CodeGeneratorAgent().name,
            "description": CodeGeneratorAgent().description
        },
        {
            "name": SupervisorAgent().name,
            "description": SupervisorAgent().description
        }
    ]
    
    return {"agents": agents}
