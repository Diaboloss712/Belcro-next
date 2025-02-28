# base.py

## Purpose
모든 Agent의 기본 인터페이스를 정의하는 추상 클래스입니다.

## Responsibilities

### 가져야 할 책임
- Agent 간 통일된 인터페이스 제공 (`execute` 메서드)
- Agent 상태(state) 타입 정의 (`AgentState`)
- 기본 에러 처리 로직 제공
- Agent 메타데이터 (이름, 설명) 정의

### 가져서는 안 되는 책임
- 구체적인 비즈니스 로직 구현
- 외부 서비스 호출
- 상태 저장 로직
- LLM 호출

## Usage

### 새 Agent 구현하기

```python
from .base import BaseAgent, AgentState

class MyCustomAgent(BaseAgent):
    @property
    def name(self) -> str:
        return "my_custom_agent"
    
    @property
    def description(self) -> str:
        return "My custom agent description"
    
    async def execute(self, state: AgentState) -> AgentState:
        # 비즈니스 로직 구현
        query = state.get("query")
        result = await self._do_something(query)
        
        return {
            **state,
            "custom_result": result
        }
```

### Agent 호출하기

```python
agent = MyCustomAgent()

# 방법 1: execute 직접 호출
result = await agent.execute(state)

# 방법 2: callable로 호출 (에러 처리 자동)
result = await agent(state)
```

## Dependencies

- `typing`: 타입 힌팅
- `abc`: 추상 클래스 정의

## State Schema

`AgentState`는 모든 Agent가 공유하는 상태입니다:

```python
class AgentState(TypedDict):
    query: str                    # 사용자 쿼리 (필수)
    messages: list               # Agent 실행 히스토리
    rag_docs: list | None        # RAG 검색 결과
    codebase_context: dict | None  # 코드베이스 컨텍스트
    generated_code: str | None   # 생성된 코드
    next_agent: str | None       # 다음 실행할 Agent
    error: str | None            # 에러 메시지
```

## Notes

- 모든 Agent는 `BaseAgent`를 상속해야 합니다
- `execute` 메서드는 항상 업데이트된 `AgentState`를 반환해야 합니다
- 에러가 발생해도 시스템이 멈추지 않도록 에러 처리가 내장되어 있습니다
- Agent 간 통신은 `AgentState`를 통해서만 이루어집니다
