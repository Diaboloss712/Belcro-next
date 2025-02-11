"""
Supervisor Agent - 멀티 에이전트 조율

사용자 요청을 분석하고 적절한 Agent들에게 작업을 분배합니다.
"""

from typing import Dict, Any, Literal
from .base import BaseAgent, AgentState
from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser

from backend.core import config as CFG


class SupervisorAgent(BaseAgent):
    """
    멀티 에이전트 조율자
    
    Responsibilities:
    - 사용자 쿼리 분석
    - 필요한 Agent 결정
    - 작업 순서 결정
    - 완료 조건 판단
    
    Dependencies:
    - OpenAI GPT-4 (의사결정용)
    
    Notes:
    - 이 Agent는 직접 작업을 수행하지 않고 다른 Agent를 조율만 합니다.
    - LangGraph의 conditional edges와 함께 사용됩니다.
    """
    
    @property
    def name(self) -> str:
        return "supervisor"
    
    @property
    def description(self) -> str:
        return "요청을 분석하고 적절한 Agent들을 조율합니다."
    
    def __init__(self, model: str = "gpt-4"):
        """
        Args:
            model: 의사결정에 사용할 LLM 모델
        """
        self.llm = ChatOpenAI(
            api_key=CFG.OPENAI_API_KEY,
            model=model,
            temperature=0
        )
        self.parser = StrOutputParser()
    
    async def execute(self, state: AgentState) -> AgentState:
        """
        다음 Agent 결정
        
        Args:
            state: 현재 상태
            
        Returns:
            next_agent 필드가 업데이트된 상태
        """
        next_agent = await self.route(state)
        
        messages = state.get("messages", [])
        messages.append({
            "agent": self.name,
            "action": "routing",
            "content": f"Routing to: {next_agent}"
        })
        
        return {
            **state,
            "next_agent": next_agent,
            "messages": messages
        }
    
    async def route(self, state: AgentState) -> Literal["rag", "context7", "code", "end"]:
        """
        다음에 실행할 Agent 결정
        
        Args:
            state: 현재 상태
            
        Returns:
            다음 Agent 이름 ("rag", "context7", "code", "end")
        """
        query = state.get("query", "")
        rag_docs = state.get("rag_docs")
        codebase_context = state.get("codebase_context")
        generated_code = state.get("generated_code")
        
        # 이미 코드가 생성되었으면 종료
        if generated_code:
            return "end"
        
        # 코드를 생성할 준비가 되었으면 code agent 호출
        if rag_docs is not None:
            return "code"
        
        # 아직 문서 검색을 안했으면 RAG agent 호출
        if rag_docs is None:
            return "rag"
        
        # Context7은 선택적 (에러가 있어도 계속 진행)
        if codebase_context is None:
            return "context7"
        
        # 기본값: 코드 생성
        return "code"
    
    async def advanced_route(self, state: AgentState) -> str:
        """
        LLM을 사용한 고급 라우팅 (선택적)
        
        현재 상태를 LLM이 분석하여 다음 단계를 결정합니다.
        더 복잡한 워크플로우가 필요할 때 사용합니다.
        """
        query = state.get("query", "")
        messages = state.get("messages", [])
        
        prompt = ChatPromptTemplate.from_messages([
            ("system", """
당신은 멀티 에이전트 시스템의 조율자입니다.
사용자 요청과 현재 진행 상황을 분석하여 다음 단계를 결정하세요.

사용 가능한 Agent:
- rag: Bootstrap/React/Tailwind 문서 검색
- context7: 사용자 코드베이스 검색 (선택적)
- code: 최종 코드 생성
- end: 작업 완료

규칙:
1. 문서 검색이 없으면 RAG 먼저 호출
2. 코드 생성 전에 충분한 컨텍스트 수집
3. 이미 작업이 완료되었으면 end 반환

반드시 하나의 단어만 반환: rag, context7, code, end
""".strip()),
            ("user", f"""
사용자 요청: {query}

현재 상태:
- RAG 문서: {'있음' if state.get('rag_docs') else '없음'}
- 코드베이스 컨텍스트: {'있음' if state.get('codebase_context') else '없음'}
- 생성된 코드: {'있음' if state.get('generated_code') else '없음'}

진행 기록:
{self._format_messages(messages)}

다음 단계: (rag|context7|code|end)
""".strip())
        ])
        
        response = await self.llm.ainvoke(prompt.format_messages())
        next_agent = response.content.strip().lower()
        
        # 유효성 검증
        valid_agents = {"rag", "context7", "code", "end"}
        if next_agent not in valid_agents:
            # LLM이 잘못된 값을 반환하면 기본 로직 사용
            return await self.route(state)
        
        return next_agent
    
    def _format_messages(self, messages: list) -> str:
        """메시지 히스토리 포맷팅"""
        if not messages:
            return "없음"
        
        formatted = []
        for msg in messages[-5:]:  # 최근 5개만
            agent = msg.get("agent", "unknown")
            action = msg.get("action", "unknown")
            formatted.append(f"- {agent}: {action}")
        
        return "\n".join(formatted)
