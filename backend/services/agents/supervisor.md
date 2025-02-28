# supervisor.py

## Purpose
Multi-Agent 시스템의 조율자로서, 사용자 요청을 분석하고 적절한 Agent들에게 작업을 분배합니다.

## Responsibilities

### 가져야 할 책임
- 사용자 쿼리 분석 및 의도 파악
- 필요한 Agent 결정 (RAG, Context7, Code Generator)
- Agent 실행 순서 결정
- 작업 완료 조건 판단
- 워크플로우 최적화

### 가져서는 안 되는 책임
- 실제 문서 검색 (RAGAgent의 책임)
- 코드베이스 검색 (Context7Agent의 책임)
- 코드 생성 (CodeGeneratorAgent의 책임)
- 상태 저장 및 관리 (LangGraph의 책임)

## Usage

### 기본 사용 (단순 라우팅)

```python
from backend.services.agents import SupervisorAgent

supervisor = SupervisorAgent()

state = {
    "query": "부트스트랩 네비게이션",
    "rag_docs": None,
    "codebase_context": None,
    "generated_code": None
}

# 다음 Agent 결정
result = await supervisor.execute(state)
print(result['next_agent'])  # "rag"
```

### LangGraph 내에서 (자동)

```python
# Graph가 자동으로 Supervisor를 호출하여 라우팅
graph = build_multi_agent_graph()
result = await graph.ainvoke({"query": "..."})

# Supervisor가 내부적으로:
# 1. RAG Agent 호출 → 2. Code Agent 호출 → 3. END
```

## Dependencies

### 내부 의존성
- `backend.services.agents.base.BaseAgent`: 기본 Agent 클래스
- `backend.config`: 설정 (OpenAI API 키)

### 외부 의존성
- **LangChain**: 프롬프트 관리
- **OpenAI GPT-4**: 고급 라우팅 (선택적)
- **LangGraph**: Graph 통합

## Routing Logic

### 기본 라우팅 (규칙 기반)

```python
async def route(self, state: AgentState):
    # 1. 코드가 이미 생성되었으면 종료
    if state.get("generated_code"):
        return "end"
    
    # 2. RAG 결과가 있으면 코드 생성
    if state.get("rag_docs") is not None:
        return "code"
    
    # 3. RAG 결과가 없으면 문서 검색
    if state.get("rag_docs") is None:
        return "rag"
    
    # 4. Context7은 선택적
    if state.get("codebase_context") is None:
        return "context7"
    
    return "code"
```

### 고급 라우팅 (LLM 기반)

```python
async def advanced_route(self, state: AgentState):
    # LLM이 현재 상태를 분석하여 다음 단계 결정
    prompt = ChatPromptTemplate.from_messages([
        ("system", "당신은 멀티 에이전트 조율자입니다..."),
        ("user", f"쿼리: {query}\n현재 상태: ...")
    ])
    
    response = await self.llm.ainvoke(prompt)
    return response.content.strip()  # "rag" | "context7" | "code" | "end"
```

## Workflow Examples

### 예시 1: 단순 문서 검색 → 코드 생성

```
User Query: "부트스트랩 버튼"
    ↓
Supervisor → "rag"
    ↓
RAG Agent (문서 검색)
    ↓
Supervisor → "code"
    ↓
Code Agent (코드 생성)
    ↓
Supervisor → "end"
    ↓
END
```

### 예시 2: 문서 + 코드베이스 검색 → 코드 생성

```
User Query: "기존 스타일로 버튼 만들기"
    ↓
Supervisor → "rag"
    ↓
RAG Agent
    ↓
Supervisor → "context7"
    ↓
Context7 Agent
    ↓
Supervisor → "code"
    ↓
Code Agent
    ↓
Supervisor → "end"
```

## Output Schema

```python
{
    "next_agent": "rag",  # "rag" | "context7" | "code" | "end"
    "messages": [
        {
            "agent": "supervisor",
            "action": "routing",
            "content": "Routing to: rag"
        }
    ]
}
```

## Configuration

```python
# 기본 라우팅 사용 (규칙 기반)
supervisor = SupervisorAgent()

# LLM 기반 고급 라우팅 사용
supervisor = SupervisorAgent(model="gpt-4")
# advanced_route() 메서드 호출
```

## Decision Tree

```
START
  │
  ├─ generated_code 있음? → END
  │
  ├─ rag_docs 없음? → RAG Agent
  │
  ├─ rag_docs 있고, code 필요? → Code Agent
  │
  └─ context7 선택적 → Context7 Agent (skip 가능)
```

## Performance

- **기본 라우팅**: <10ms (규칙 기반)
- **고급 라우팅**: 200-500ms (LLM 호출)
- **평균 라우팅 횟수**: 2-4회 per request

## Best Practices

1. **단순한 경우 기본 라우팅 사용**
   - 대부분의 경우 규칙 기반으로 충분

2. **복잡한 워크플로우는 고급 라우팅**
   - 조건이 복잡하거나 동적인 경우

3. **Context7은 선택적**
   - 실패해도 계속 진행되도록 설계

4. **무한 루프 방지**
   - 최대 실행 횟수 제한 (LangGraph에서 관리)

## Error Handling

```python
# Supervisor 자체는 에러를 발생시키지 않음
# 대신 기본값("code")을 반환하여 워크플로우 계속 진행

if next_agent not in {"rag", "context7", "code", "end"}:
    return "code"  # 기본값
```

## Future Enhancements

1. **우선순위 큐**: 여러 Agent 병렬 실행
2. **조건부 분기**: if-else 로직 지원
3. **반복 실행**: 코드 품질이 낮으면 재생성
4. **사용자 피드백**: 사용자가 라우팅 수정 가능
5. **학습 기반 라우팅**: 과거 데이터로 최적 경로 학습
