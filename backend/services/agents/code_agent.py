"""
Code Generator Agent - 코드 생성 전문 Agent

RAG 검색 결과와 코드베이스 컨텍스트를 통합하여 최종 코드를 생성합니다.
"""

from typing import Dict, Any
from .base import BaseAgent, AgentState
from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser

from backend.core import config as CFG
from backend.services.llm import extract_html_from_llm_output


class CodeGeneratorAgent(BaseAgent):
    """
    코드 생성 전문 Agent
    
    Responsibilities:
    - RAG Agent가 찾은 문서 정보 활용
    - Context7 Agent가 찾은 코드베이스 컨텍스트 활용
    - 사용자 요청에 맞는 최적의 코드 생성
    - HTML/CSS/JS 코드와 설명 제공
    
    Dependencies:
    - OpenAI GPT-4 (또는 다른 LLM)
    - RAG Agent의 출력 (rag_docs)
    - Context7 Agent의 출력 (codebase_context)
    """
    
    @property
    def name(self) -> str:
        return "code_generator"
    
    @property
    def description(self) -> str:
        return "문서와 코드베이스 정보를 기반으로 최적의 프론트엔드 코드를 생성합니다."
    
    def __init__(self, model: str = "gpt-4"):
        """
        Args:
            model: 사용할 LLM 모델
        """
        self.llm = ChatOpenAI(
            api_key=CFG.OPENAI_API_KEY,
            model=model,
            temperature=0.7
        )
        self.parser = StrOutputParser()
    
    async def execute(self, state: AgentState) -> AgentState:
        """
        코드 생성 실행
        
        Args:
            state: 현재 상태 (query, rag_docs, codebase_context)
            
        Returns:
            generated_code가 추가된 상태
        """
        query = state.get("query", "")
        rag_docs = state.get("rag_docs", [])
        codebase_context = state.get("codebase_context", {})
        messages = state.get("messages", [])
        
        if not query:
            return {
                **state,
                "generated_code": "<!-- Error: No query provided -->",
                "error": f"[{self.name}] Query is required",
                "messages": messages
            }
        
        try:
            # 문서에서 컴포넌트 및 클래스 추출
            components, structures = self._extract_info_from_docs(rag_docs)
            
            # 코드베이스 패턴 추출
            codebase_patterns = self._extract_codebase_patterns(codebase_context)
            
            # 프롬프트 구성
            prompt = self._build_prompt(
                query=query,
                components=components,
                structures=structures,
                codebase_patterns=codebase_patterns
            )
            
            # 코드 생성
            raw_output = await self.llm.ainvoke(prompt.format_messages())
            code = extract_html_from_llm_output(raw_output.content)
            
            # 메시지 추가
            messages.append({
                "agent": self.name,
                "action": "code_generation",
                "content": f"Generated {len(code)} characters of code"
            })
            
            return {
                **state,
                "generated_code": code,
                "messages": messages
            }
        
        except Exception as e:
            # 에러 발생 시에도 generated_code 설정 (무한 루프 방지)
            error_msg = f"Code generation failed: {str(e)}"
            messages.append({
                "agent": self.name,
                "action": "code_generation_failed",
                "content": error_msg
            })
            
            return {
                **state,
                "generated_code": f"<!-- Error: {str(e)} -->",
                "error": error_msg,
                "messages": messages
            }
    
    def _extract_info_from_docs(self, docs: list) -> tuple[set[str], set[str]]:
        """문서에서 컴포넌트와 구조 정보 추출"""
        components = set()
        structures = set()
        
        for doc in docs:
            if hasattr(doc, 'metadata') and isinstance(doc.metadata, dict):
                md = doc.metadata
                
                # 컴포넌트 추출
                slug = md.get("slug")
                if slug and isinstance(slug, str):
                    components.add(slug)
                
                # 구조 정보 추출
                struct = md.get("structure", [])
                if isinstance(struct, list):
                    for item in struct:
                        if isinstance(item, str):
                            structures.add(item)
        
        return components, structures
    
    def _extract_codebase_patterns(self, context: dict | None) -> list[str]:
        """코드베이스 컨텍스트에서 패턴 추출"""
        if not context:
            return []
        
        patterns = []
        matches = context.get("matches", [])
        
        for match in matches:
            if isinstance(match, dict):
                code = match.get("code", "")
                if code:
                    patterns.append(code)
        
        return patterns[:3]  # 상위 3개만 사용
    
    def _build_prompt(
        self,
        query: str,
        components: set[str],
        structures: set[str],
        codebase_patterns: list[str]
    ) -> ChatPromptTemplate:
        """코드 생성 프롬프트 구성"""
        
        system_message = """
당신은 시니어 프론트엔드 엔지니어입니다.
Bootstrap, React, Tailwind를 활용한 최적의 코드를 생성합니다.

규칙:
1. <body> 태그 내부 HTML만 반환
2. 제공된 컴포넌트와 클래스만 사용
3. 사용자의 기존 코드 패턴을 참고하여 일관성 유지
4. 코드 하단에 '## 설명' 섹션을 한국어로 추가
5. 모던하고 반응형 디자인 적용
""".strip()
        
        user_message = f"""
사용자 요청: {query}

사용 가능한 컴포넌트: {', '.join(sorted(components)) if components else '없음'}
사용 가능한 클래스: {', '.join(sorted(structures)) if structures else '없음'}

사용자의 기존 코드 패턴:
{self._format_patterns(codebase_patterns)}

위 정보를 활용하여 최적의 코드를 생성하세요.
""".strip()
        
        return ChatPromptTemplate.from_messages([
            ("system", system_message),
            ("user", user_message)
        ])
    
    def _format_patterns(self, patterns: list[str]) -> str:
        """코드 패턴을 프롬프트에 맞게 포맷팅"""
        if not patterns:
            return "패턴 없음 (새로운 스타일로 생성)"
        
        formatted = []
        for i, pattern in enumerate(patterns, 1):
            formatted.append(f"패턴 {i}:\n```\n{pattern[:200]}...\n```")
        
        return "\n\n".join(formatted)
