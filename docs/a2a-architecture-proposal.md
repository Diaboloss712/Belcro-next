# A2A 아키텍처 제안

## 개요

Belcro RAG 프로젝트를 Agent-to-Agent(A2A) 시스템으로 전환하여 여러 Agent들이 협업하는 구조를 구축합니다.

## 현재 구조

- **FastMCP 기반 MCP 서버**: `/mcp` 엔드포인트에서 RAG 도구 제공
- **LangGraph 파이프라인**: summarize → retrieve → synthesize
- **Multi-Framework RAG**: Bootstrap, React, Tailwind 문서 지원
- **Pinecone 벡터스토어**: Upstage 임베딩 사용

## A2A 구현 옵션 비교

| 옵션 | 장점 | 단점 | 복잡도 |
|------|------|------|--------|
| MCP 서버 노출 | 표준 프로토콜, 기존 구조 활용 | Context7 내부 호출 시 A2A 아님 | 낮음 |
| LangGraph Multi-Agent | 상태 관리 용이, 워크플로우 제어 | 단일 프로세스, 진정한 분산 아님 | 중간 |
| REST API 통신 | 완전 독립, 언어 무관 | 네트워크 오버헤드, 에러 처리 | 중간 |
| AutoGen/CrewAI | 전문 프레임워크, 풍부한 기능 | 기존 코드 대폭 수정 필요 | 높음 |
| 하이브리드 | 유연성, 단계적 전환 가능 | 복잡도 증가 | 중간-높음 |

## 추천 아키텍처: 하이브리드 LangGraph Multi-Agent

### Phase 1: 내부 Multi-Agent 구조

```
User Query
    ↓
[Supervisor Agent] ← 요청 분석 및 라우팅
    ↓
    ├─→ [RAG Agent] ← Bootstrap/React/Tailwind 문서 검색
    ├─→ [Context7 Agent] ← 코드베이스 검색 (외부 MCP 호출)
    ├─→ [Code Generator Agent] ← 코드 생성 및 최적화
    └─→ [Validator Agent] ← 결과 검증
    ↓
[Synthesizer] ← 결과 통합
    ↓
Response
```

### Phase 2: 외부 A2A 연동

다른 독립 Agent들과 REST API로 통신:

```
[Belcro Agent] ←HTTP→ [Context7 Agent]
      ↕                      ↕
   [Design Agent]  ←→  [Test Agent]
```

## 구현 계획

### 1. Agent 정의

```python
# backend/services/agents/base.py
from abc import ABC, abstractmethod
from typing import Dict, Any

class BaseAgent(ABC):
    """모든 Agent의 기본 클래스"""
    
    @abstractmethod
    async def execute(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """Agent 실행 로직"""
        pass
    
    @property
    @abstractmethod
    def name(self) -> str:
        """Agent 이름"""
        pass

# backend/services/agents/rag_agent.py
class RAGAgent(BaseAgent):
    """문서 검색 전문 Agent"""
    name = "rag_specialist"
    
    async def execute(self, state):
        query = state["query"]
        doc_version = state.get("doc_version", "bootstrap5.3")
        retriever = get_retriever(query, doc_version)
        docs = retriever.invoke(query, k=8)
        return {**state, "rag_docs": docs}

# backend/services/agents/context7_agent.py
class Context7Agent(BaseAgent):
    """Context7 MCP를 호출하는 Agent"""
    name = "context7_specialist"
    
    async def execute(self, state):
        # Context7 MCP 서버 호출 (외부 프로세스)
        result = await self._call_context7_mcp(state["query"])
        return {**state, "codebase_context": result}
    
    async def _call_context7_mcp(self, query: str):
        # MCP 클라이언트로 Context7 호출
        from mcp.client.stdio import stdio_client
        # ... MCP 호출 로직
        pass

# backend/services/agents/code_agent.py
class CodeGeneratorAgent(BaseAgent):
    """코드 생성 전문 Agent"""
    name = "code_generator"
    
    async def execute(self, state):
        rag_docs = state.get("rag_docs", [])
        codebase = state.get("codebase_context", {})
        
        # LLM으로 코드 생성
        code = await self._generate_code(
            query=state["query"],
            docs=rag_docs,
            codebase=codebase
        )
        return {**state, "generated_code": code}
```

### 2. Supervisor Agent

```python
# backend/services/agents/supervisor.py
from langgraph.graph import StateGraph, START, END
from langchain_openai import ChatOpenAI
from typing import Literal

class SupervisorAgent:
    """요청을 분석하고 적절한 Agent로 라우팅"""
    
    def __init__(self):
        self.llm = ChatOpenAI(model="gpt-4")
        
    async def route(self, state: Dict[str, Any]) -> Literal["rag", "context7", "code", "end"]:
        """다음에 실행할 Agent 결정"""
        query = state["query"]
        
        # LLM이 쿼리를 분석하여 라우팅 결정
        prompt = f"""
        사용자 쿼리를 분석하여 어떤 Agent가 필요한지 판단하세요:
        - rag: Bootstrap/React/Tailwind 문서 검색 필요
        - context7: 기존 코드베이스 검색 필요
        - code: 코드 생성 필요
        - end: 작업 완료
        
        쿼리: {query}
        현재 상태: {state.keys()}
        
        다음 Agent: (rag|context7|code|end)
        """
        
        response = await self.llm.ainvoke(prompt)
        return response.content.strip().lower()
```

### 3. Multi-Agent Graph 구성

```python
# backend/services/graph_multi_agent.py
from langgraph.graph import StateGraph, START, END
from typing import TypedDict, Annotated
from langgraph.graph.message import add_messages

class MultiAgentState(TypedDict):
    query: str
    messages: Annotated[list, add_messages]
    rag_docs: list | None
    codebase_context: dict | None
    generated_code: str | None
    next_agent: str | None

def build_multi_agent_graph():
    """Multi-Agent 협업 그래프 구성"""
    
    # Agent 인스턴스 생성
    rag_agent = RAGAgent()
    context7_agent = Context7Agent()
    code_agent = CodeGeneratorAgent()
    supervisor = SupervisorAgent()
    
    # 그래프 정의
    graph = StateGraph(MultiAgentState)
    
    # Node 추가
    graph.add_node("supervisor", lambda s: supervisor.route(s))
    graph.add_node("rag_agent", rag_agent.execute)
    graph.add_node("context7_agent", context7_agent.execute)
    graph.add_node("code_agent", code_agent.execute)
    
    # 조건부 엣지: Supervisor가 다음 Agent 결정
    def route_based_on_supervisor(state):
        return state.get("next_agent", "end")
    
    graph.add_edge(START, "supervisor")
    graph.add_conditional_edges(
        "supervisor",
        route_based_on_supervisor,
        {
            "rag": "rag_agent",
            "context7": "context7_agent",
            "code": "code_agent",
            "end": END
        }
    )
    
    # 각 Agent 실행 후 다시 Supervisor로
    graph.add_edge("rag_agent", "supervisor")
    graph.add_edge("context7_agent", "supervisor")
    graph.add_edge("code_agent", "supervisor")
    
    return graph.compile()
```

### 4. API 엔드포인트

```python
# backend/app.py에 추가
from backend.services.graph_multi_agent import build_multi_agent_graph

@app.post("/a2a/ask")
async def a2a_ask(req: QueryRequest):
    """Multi-Agent 협업을 통한 답변 생성"""
    
    graph = build_multi_agent_graph()
    
    result = await graph.ainvoke({
        "query": req.query,
        "messages": [],
        "rag_docs": None,
        "codebase_context": None,
        "generated_code": None,
        "next_agent": None
    })
    
    return {
        "answer": result.get("generated_code", ""),
        "sources": result.get("rag_docs", []),
        "codebase_context": result.get("codebase_context"),
        "agent_trace": [m["content"] for m in result.get("messages", [])]
    }
```

## Context7 통합 방안

### 옵션 1: Context7을 외부 Agent로 호출 (추천)

Context7 MCP 서버를 별도 프로세스로 실행하고, MCP Client를 통해 호출합니다.

**장점:**
- 진정한 A2A (프로세스 간 통신)
- Context7의 모든 기능 활용 가능
- Belcro Agent와 독립적

**구현:**

```python
# backend/services/integrations/context7_client.py
from mcp.client.stdio import stdio_client
from mcp import ClientSession, StdioServerParameters

class Context7Client:
    """Context7 MCP 서버와 통신하는 클라이언트"""
    
    async def search_code(self, query: str, repo_path: str = None):
        """Context7을 통해 코드베이스 검색"""
        
        server_params = StdioServerParameters(
            command="npx",
            args=["-y", "@context7/mcp-server"],
            env={
                "REPO_PATH": repo_path or "/path/to/your/codebase"
            }
        )
        
        async with stdio_client(server_params) as (read, write):
            async with ClientSession(read, write) as session:
                await session.initialize()
                
                # Context7의 도구 호출
                result = await session.call_tool("search_code", {
                    "query": query,
                    "max_results": 10
                })
                
                return result
```

### 옵션 2: HTTP를 통한 Agent 간 통신

Context7을 별도의 HTTP 서버로 실행하고 REST API로 통신합니다.

```python
# context7-service/server.py
from fastapi import FastAPI
from context7 import Context7Engine

app = FastAPI()
engine = Context7Engine()

@app.post("/search")
async def search(query: str):
    return await engine.search(query)

# belcro backend에서 호출
async def call_context7_service(query: str):
    async with httpx.AsyncClient() as client:
        response = await client.post(
            "http://context7-service:8001/search",
            json={"query": query}
        )
        return response.json()
```

## 배포 구조

### Docker Compose로 Multi-Agent 배포

```yaml
# docker-compose.yml
version: '3.8'

services:
  belcro-agent:
    build: .
    ports:
      - "8000:8000"
    environment:
      - PINECONE_API_KEY=${PINECONE_API_KEY}
      - UPSTAGE_API_KEY=${UPSTAGE_API_KEY}
    depends_on:
      - context7-agent
  
  context7-agent:
    image: context7/mcp-server
    ports:
      - "8001:8001"
    volumes:
      - /path/to/codebase:/workspace
    environment:
      - REPO_PATH=/workspace
  
  # 추가 Agent들...
```

## 성능 고려사항

1. **Agent 간 통신 오버헤드**
   - 비동기 호출 사용
   - 병렬 처리 가능한 Agent는 동시 실행
   - 타임아웃 설정

2. **상태 관리**
   - LangGraph의 state를 활용하여 Agent 간 정보 공유
   - Redis 등 외부 상태 저장소 고려

3. **에러 처리**
   - 각 Agent의 실패를 다른 Agent가 보완
   - Fallback 전략 수립

## 다음 단계

1. **Phase 1**: 내부 Multi-Agent 구조 구현
   - [ ] BaseAgent 클래스 및 Agent 인터페이스 정의
   - [ ] RAGAgent, CodeGeneratorAgent 구현
   - [ ] SupervisorAgent 구현
   - [ ] Multi-Agent Graph 구성

2. **Phase 2**: Context7 외부 연동
   - [ ] Context7 MCP Client 구현
   - [ ] Context7Agent 구현
   - [ ] 통합 테스트

3. **Phase 3**: 추가 Agent 확장
   - [ ] ValidatorAgent: 생성된 코드 검증
   - [ ] OptimizerAgent: 코드 최적화
   - [ ] TestGeneratorAgent: 테스트 코드 생성

## 참고 자료

- [LangGraph Multi-Agent Patterns](https://langchain-ai.github.io/langgraph/tutorials/multi_agent/)
- [MCP Protocol Specification](https://modelcontextprotocol.io/)
- [AutoGen Framework](https://microsoft.github.io/autogen/)
