# multi_agent_graph.py

## Purpose
LangGraph를 사용하여 여러 Agent들이 협업하는 워크플로우를 정의하고 실행합니다.

## Responsibilities

### 가져야 할 책임
- Multi-Agent 그래프 구성 및 컴파일
- Agent 간 의존성 및 실행 순서 정의
- 초기 상태 설정 및 실행
- 그래프 시각화 지원

### 가져서는 안 되는 책임
- 개별 Agent 로직 구현 (각 Agent의 책임)
- 비즈니스 로직 (Agent들이 처리)
- 상태 저장 (LangGraph가 처리)

## Usage

### 기본 실행

```python
from backend.services.multi_agent_graph import run_multi_agent

result = await run_multi_agent(
    query="부트스트랩 네비게이션 바 만들기",
    doc_version="bootstrap5.3",
    enable_context7=False
)

print(result['generated_code'])
```

### 그래프 구성만

```python
from backend.services.multi_agent_graph import build_multi_agent_graph

graph = build_multi_agent_graph(
    doc_version="bootstrap5.3",
    enable_context7=True,
    repo_path="/path/to/repo"
)

# 수동 실행
result = await graph.ainvoke({"query": "..."})
```

## Dependencies

- `backend.services.agents`: 모든 Agent 클래스
- `langgraph.graph`: StateGraph, START, END

## Graph Structure

```
START
  ↓
Supervisor (라우팅)
  ↓
  ├─→ RAG Agent → Supervisor
  ├─→ Context7 Agent → Supervisor
  ├─→ Code Agent → Supervisor
  └─→ END
```

## Notes

- Supervisor가 각 단계에서 다음 Agent를 결정합니다
- Agent 실행 후 다시 Supervisor로 돌아가는 순환 구조
- `enable_context7=False`면 Context7 Agent는 자동 스킵됩니다
