"""
Base Agent 클래스

모든 Agent가 상속해야 하는 기본 인터페이스를 정의합니다.
"""

from abc import ABC, abstractmethod
from typing import Dict, Any, TypedDict


class AgentState(TypedDict, total=False):
    """Agent 간 공유되는 상태"""
    query: str
    messages: list
    rag_docs: list | None
    codebase_context: dict | None
    generated_code: str | None
    next_agent: str | None
    error: str | None


class BaseAgent(ABC):
    """
    모든 Agent의 기본 클래스
    
    각 Agent는:
    - 독립적으로 실행 가능해야 함
    - 입력으로 AgentState를 받음
    - 출력으로 업데이트된 AgentState를 반환
    - 에러 처리를 내부에서 수행
    """
    
    @property
    @abstractmethod
    def name(self) -> str:
        """Agent 고유 이름"""
        pass
    
    @property
    @abstractmethod
    def description(self) -> str:
        """Agent의 역할 설명"""
        pass
    
    @abstractmethod
    async def execute(self, state: AgentState) -> AgentState:
        """
        Agent 실행 로직
        
        Args:
            state: 현재 Agent 상태
            
        Returns:
            업데이트된 Agent 상태
        """
        pass
    
    async def __call__(self, state: AgentState) -> AgentState:
        """Agent 호출 시 자동으로 execute 실행"""
        try:
            return await self.execute(state)
        except Exception as e:
            return {
                **state,
                "error": f"[{self.name}] {str(e)}"
            }
    
    def __repr__(self) -> str:
        return f"{self.__class__.__name__}(name='{self.name}')"
