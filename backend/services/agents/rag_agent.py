"""
RAG Agent - 문서 검색 전문 Agent

Bootstrap, React, Tailwind 문서를 검색하여 관련 정보를 제공합니다.

지능형 Agent: LLM이 쿼리를 분석하여 어떤 프레임워크를 검색할지 결정합니다.
"""

import json
from typing import Dict, Any, List
from .base import BaseAgent, AgentState
from backend.services.llm import get_retriever
from langchain_openai import ChatOpenAI
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate

from backend.core import config as CFG
from ..llm import get_retriever, ensure_vectorstore_ready


class RAGAgent(BaseAgent):
    """
    문서 검색 전문 Agent (지능형)
    
    Responsibilities:
    - 사용자 쿼리를 분석하여 적절한 프레임워크 결정 (Bootstrap/React/Tailwind)
    - 사용자 쿼리를 기반으로 벡터 검색 수행
    - Bootstrap, React, Tailwind 문서에서 관련 정보 추출
    - 검색 결과를 상태에 저장
    
    Dependencies:
    - Pinecone 벡터스토어
    - Upstage 임베딩
    - BM25 + 벡터 하이브리드 검색
    - ChatOpenAI (프레임워크 선택용)
    """
    
    @property
    def name(self) -> str:
        return "rag_specialist"
    
    @property
    def description(self) -> str:
        return "Bootstrap/React/Tailwind 문서를 검색하여 관련 컴포넌트와 사용법을 찾습니다."
    
    def __init__(
        self,
        doc_version: str = "bootstrap5.3",
        k: int = 8,
        use_llm: bool = True,
        model: str = "gpt-3.5-turbo"
    ):
        """
        Args:
            doc_version: 기본 문서 버전 (LLM이 없을 때 사용)
            k: 검색할 문서 개수
            use_llm: LLM으로 프레임워크를 자동 선택할지 여부
            model: LLM 모델 (프레임워크 선택용)
        """
        self.doc_version = doc_version
        self.k = k
        self.use_llm = use_llm
        
        if use_llm:
            self.llm = ChatOpenAI(
                api_key=CFG.OPENAI_API_KEY,
                model=model,
                temperature=0
            )
            self.parser = StrOutputParser()
    
    async def _detect_framework(self, query: str) -> str:
        """
        LLM으로 쿼리를 분석하여 적절한 프레임워크 결정
        
        Returns:
            "bootstrap5.3" | "react-current" | "tailwind-latest"
        """
        prompt = ChatPromptTemplate.from_messages([
            ("system", """You are a framework detection expert.
Analyze the user query and determine which frontend framework they want to use.

Available frameworks:
- bootstrap5.3: Bootstrap CSS framework (buttons, navbar, cards, etc.)
- react-current: React library (components, hooks, useState, etc.)
- tailwind-latest: Tailwind CSS (utility classes, bg-blue-500, flex, etc.)

Rules:
1. If query mentions "tailwind", "tw", "utility class" → tailwind-latest
2. If query mentions "react", "component", "useState", "hook" → react-current
3. If query mentions "bootstrap", "btn", "navbar" → bootstrap5.3
4. If unclear or no framework mentioned → bootstrap5.3 (default)

Return ONLY the framework key in JSON format:
{{"framework": "bootstrap5.3"}}"""),
            ("user", "{query}")
        ])
        
        try:
            chain = prompt | self.llm | self.parser
            result = await chain.ainvoke({"query": query})
            
            # JSON 파싱
            data = json.loads(result.strip())
            framework = data.get("framework", "bootstrap5.3")
            
            # 유효성 검증
            valid_frameworks = ["bootstrap5.3", "react-current", "tailwind-latest"]
            if framework not in valid_frameworks:
                print(f"[RAG] Invalid framework: {framework}, using default")
                return "bootstrap5.3"
            
            return framework
        
        except Exception as e:
            print(f"[RAG] Framework detection failed: {e}, using default")
            return "bootstrap5.3"
    
    async def _search_multi_framework(self, query: str) -> tuple[List, str]:
        """
        여러 프레임워크를 동시에 검색 (fallback)
        
        Returns:
            (docs, detected_framework)
        """
        # 모든 namespace에서 검색
        all_docs = []
        for ns in ["bootstrap5.3", "react-current", "tailwind-latest"]:
            try:
                retriever = get_retriever(query, ns)
                docs = retriever.invoke(query, k=3)  # 각 프레임워크에서 3개씩
                all_docs.extend(docs)
            except Exception as e:
                print(f"[RAG] Search failed for {ns}: {e}")
        
        # 상위 k개만 반환
        return all_docs[:self.k], "multi"
    
    async def execute(self, state: AgentState) -> AgentState:
        """
        문서 검색 실행 (지능형)
        
        Args:
            state: 현재 상태 (query 필수)
            
        Returns:
            rag_docs가 추가된 상태
        """
        query = state.get("query", "")
        if not query:
            return {
                **state,
                "error": f"[{self.name}] Query is required"
            }
        
        messages = state.get("messages", [])
        
        # 프레임워크 자동 감지 (LLM 사용)
        if self.use_llm:
            try:
                detected_framework = await self._detect_framework(query)
                print(f"[RAG] Detected framework: {detected_framework}")
                
                messages.append({
                    "agent": self.name,
                    "action": "framework_detection",
                    "content": f"Detected: {detected_framework}",
                    "mode": "intelligent"
                })
                
                # VectorStore 초기화
                ensure_vectorstore_ready(detected_framework)
                
                # 해당 프레임워크 문서 검색
                retriever = get_retriever(query, detected_framework)
                docs = retriever.invoke(query, k=self.k)
                
                messages.append({
                    "agent": self.name,
                    "action": "document_search",
                    "content": f"Found {len(docs)} {detected_framework} documents",
                    "mode": "intelligent"
                })
                
                return {
                    **state,
                    "rag_docs": docs,
                    "detected_framework": detected_framework,
                    "messages": messages
                }
            
            except Exception as e:
                print(f"[RAG] Intelligent search failed: {e}, falling back to default")
        
        # Fallback: 기본 프레임워크 또는 멀티 검색
        ensure_vectorstore_ready(self.doc_version)
        retriever = get_retriever(query, self.doc_version)
        docs = retriever.invoke(query, k=self.k)
        
        messages.append({
            "agent": self.name,
            "action": "document_search",
            "content": f"Found {len(docs)} documents (default: {self.doc_version})",
            "mode": "simple"
        })
        
        return {
            **state,
            "rag_docs": docs,
            "detected_framework": self.doc_version,
            "messages": messages
        }
