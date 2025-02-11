# Agents (`/backend/services/agents`)

Multi-Agent 시스템의 Agent들을 정의하는 디렉터리입니다.

## 개요

이 디렉터리는 Belcro의 Multi-Agent 시스템을 구성하는 Agent들을 포함합니다.
각 Agent는 독립적인 책임을 가지며, `BaseAgent`를 상속하여 구현됩니다.

## Agent 목록

### 핵심 Agent

- **`base.py`**: 모든 Agent의 기본 인터페이스
  - `BaseAgent` 추상 클래스
  - `AgentState` 타입 정의
  - 공통 에러 처리 로직

- **`rag_agent.py`**: 문서 검색 전문 Agent
  - Bootstrap/React/Tailwind 문서 검색
  - Pinecone 벡터 검색 + BM25 하이브리드
  - LLM 없음 (함수형 Agent)

- **`context7_agent.py`**: 코드베이스 검색 Agent (A2A)
  - Context7 MCP 서버를 외부 프로세스로 호출
  - 사용자 코드베이스에서 패턴 검색
  - LLM 없음 (함수형 Agent)
  - **진정한 A2A 통신** (MCP 프로토콜)

- **`code_agent.py`**: 코드 생성 전문 Agent
  - RAG + Context7 결과 통합
  - GPT-4로 코드 생성
  - LLM 있음 (지능형 Agent)

- **`supervisor.py`**: Multi-Agent 조율자
  - 워크플로우 라우팅 결정
  - 다음 실행할 Agent 선택
  - LLM 있음 (선택적 - 고급 라우팅)

## 아키텍처

### Agent 타입 분류

| Agent | LLM | 역할 | 타입 |
|-------|-----|------|------|
| RAG Agent | ❌ | 문서 검색 | 함수형 |
| Context7 Agent | ❌ | 코드베이스 검색 | 함수형 + A2A |
| Code Agent | ✅ GPT-4 | 코드 생성 | 지능형 |
| Supervisor | ✅ GPT-4 | 라우팅 조율 | 지능형 |

### 통신 패턴

```
사용자 쿼리
    ↓
┌─────────────────┐
│  Supervisor     │ ← LLM 기반 라우팅
└────────┬────────┘
         │
    ┌────┴────┐
    ↓         ↓
┌─────────┐ ┌──────────────┐
│   RAG   │ │  Context7    │ ← MCP로 외부 통신
│  Agent  │ │   Agent      │
└────┬────┘ └──────┬───────┘
     │             │
     └──────┬──────┘
            ↓
    ┌─────────────┐
    │    Code     │ ← LLM 기반 생성
    │   Agent     │
    └─────────────┘
```

### A2A vs MCP

**MCP (Model Context Protocol):**
- Context7 Agent → Context7 MCP Server
- Tool 접근 (search_code, find_patterns)

**A2A 패턴 (프로토콜은 미사용):**
- Supervisor → RAG/Context7/Code Agent
- LangGraph로 조율

## 사용법

### 개별 Agent 실행

```python
from backend.services.agents import RAGAgent

agent = RAGAgent(doc_version="bootstrap5.3")

state = {
    "query": "부트스트랩 네비게이션",
    "messages": []
}

result = await agent.execute(state)
print(result["rag_docs"])
```

### Multi-Agent 시스템 실행

```python
from backend.services.multi_agent_graph import run_multi_agent

result = await run_multi_agent(
    query="부트스트랩으로 카드 만들기",
    enable_context7=False
)

print(result["generated_code"])
```

## 새 Agent 추가하기

1. **Agent 클래스 생성**

```python
# backend/services/agents/my_agent.py
from .base import BaseAgent, AgentState

class MyAgent(BaseAgent):
    @property
    def name(self) -> str:
        return "my_agent"
    
    @property
    def description(self) -> str:
        return "My custom agent"
    
    async def execute(self, state: AgentState) -> AgentState:
        # 로직 구현
        result = await self.do_something(state["query"])
        
        messages = state.get("messages", [])
        messages.append({
            "agent": self.name,
            "action": "custom_action",
            "content": f"Processed: {result}"
        })
        
        return {
            **state,
            "my_result": result,
            "messages": messages
        }
```

2. **`__init__.py`에 추가**

```python
from .my_agent import MyAgent

__all__ = [
    "BaseAgent",
    "RAGAgent",
    "Context7Agent",
    "CodeGeneratorAgent",
    "SupervisorAgent",
    "MyAgent"  # 추가
]
```

3. **Graph에 통합**

```python
# backend/services/multi_agent_graph.py
my_agent = MyAgent()
graph.add_node("my_agent", my_agent)
```

4. **문서 생성**

```bash
# my_agent.md 생성 (필수!)
touch backend/services/agents/my_agent.md
```

## 개발 원칙

### 1. 단일 책임 원칙
- 각 Agent는 하나의 명확한 책임만 가짐
- 예: RAG Agent는 검색만, Code Agent는 생성만

### 2. 상태 기반 통신
- Agent 간 통신은 `AgentState`를 통해서만
- 직접적인 함수 호출 금지

### 3. 에러 복원력
- Agent 하나가 실패해도 시스템 전체가 멈추지 않음
- `BaseAgent`가 자동 에러 처리

### 4. LLM 사용 최소화
- 꼭 필요한 Agent만 LLM 사용
- 비용 효율성 고려

## 성능 고려사항

| Agent | 평균 실행 시간 | 비용 |
|-------|---------------|------|
| RAG Agent | 200-500ms | 무료 |
| Context7 Agent | 100-300ms | 무료 |
| Code Agent | 2-5초 | $0.01-0.05 |
| Supervisor | <100ms (규칙) / 500ms (LLM) | $0-0.001 |

**총 워크플로우:** 3-6초, $0.01-0.05 per request

## 문서

각 Agent의 상세 정보:
- [`base.md`](./base.md): BaseAgent 인터페이스
- [`rag_agent.md`](./rag_agent.md): 문서 검색 Agent
- [`context7_agent.md`](./context7_agent.md): 코드베이스 검색 Agent
- [`code_agent.md`](./code_agent.md): 코드 생성 Agent
- [`supervisor.md`](./supervisor.md): 조율 Agent

## 관련 문서

- [A2A vs MCP 공식 정의](../../../docs/a2a-vs-mcp-official-definition.md)
- [Agent 정의 명확화](../../../docs/agent-definition-clarification.md)
- [진짜 Agent로 업그레이드](../../../docs/upgrade-to-true-agents.md)
