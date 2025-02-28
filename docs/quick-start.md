# Belcro Multi-Agent A2A 시스템 빠른 시작

## 현재 구현 상태

✅ **완료된 것:**
- Multi-Agent 아키텍처 구축 (RAG, Context7, Code Generator, Supervisor)
- LangGraph 기반 워크플로우
- **지능형 Context7Agent** (LLM으로 Tool 선택, 쿼리 최적화, 결과 필터링)
- A2A API 엔드포인트
- FastAPI 서버 통합

⚠️ **TODO:**
- Context7 MCP Client 실제 구현 (현재 placeholder)

## 빠른 실행

### 1. 서버 실행

```bash
# 환경 변수 설정 (.env 파일)
OPENAI_API_KEY=your_openai_api_key
PINECONE_API_KEY=your_pinecone_api_key
PINECONE_ENV=your_pinecone_env

# 서버 실행
python -m uvicorn backend.app:app --reload --port 8000
```

### 2. API 테스트

```bash
# 간단한 쿼리 (Context7 없이)
curl -X POST http://localhost:8000/a2a/ask \
  -H "Content-Type: application/json" \
  -d '{
    "query": "부트스트랩으로 기본 버튼 만들어줘",
    "enable_context7": false
  }'
```

### 3. Python 스크립트 테스트

```bash
python test_agents.py
```

## 현재 플로우 (실행되는 순서)

```
사용자: "부트스트랩으로 버튼 만들기"
    ↓
┌─────────────────────────────────┐
│ 1. Supervisor Agent             │
│    - 라우팅 결정: RAG 먼저      │
└────────────┬────────────────────┘
             ↓
┌─────────────────────────────────┐
│ 2. RAG Agent                    │
│    - Pinecone 검색               │
│    - 8개 문서 반환              │
└────────────┬────────────────────┘
             ↓
┌─────────────────────────────────┐
│ 3. Supervisor Agent             │
│    - 라우팅 결정: Context7 or Code │
└────────────┬────────────────────┘
             ↓
┌─────────────────────────────────┐
│ 4. Context7 Agent (선택적)       │
│    ┌─────────────────────────┐  │
│    │ A. LLM: RAG 결과 분석   │  │
│    └─────────────────────────┘  │
│    ┌─────────────────────────┐  │
│    │ B. LLM: Tool 선택       │  │
│    │    search_code or       │  │
│    │    find_patterns        │  │
│    └─────────────────────────┘  │
│    ┌─────────────────────────┐  │
│    │ C. LLM: 쿼리 최적화     │  │
│    │    "button" → "button   │  │
│    │    component tsx"       │  │
│    └─────────────────────────┘  │
│    ┌─────────────────────────┐  │
│    │ D. MCP Client           │  │
│    │    → Context7 Server    │  │
│    │    (A2A 통신!)          │  │
│    └─────────────────────────┘  │
│    ┌─────────────────────────┐  │
│    │ E. LLM: 결과 필터링     │  │
│    │    (관련 없는 코드 제거)│  │
│    └─────────────────────────┘  │
└────────────┬────────────────────┘
             ↓
┌─────────────────────────────────┐
│ 5. Supervisor Agent             │
│    - 라우팅 결정: Code 생성      │
└────────────┬────────────────────┘
             ↓
┌─────────────────────────────────┐
│ 6. Code Generator Agent         │
│    - RAG + Context7 결과 통합   │
│    - GPT-4로 코드 생성           │
└────────────┬────────────────────┘
             ↓
        HTML/CSS 코드
```

## 지능형 Context7Agent 특징

### LLM 기반 의사결정

1. **Tool 선택** (search_code vs find_patterns)
   ```
   사용자: "버튼 컴포넌트 패턴"
   LLM 판단: find_patterns (패턴 찾기)
   
   사용자: "버튼 클릭 함수"
   LLM 판단: search_code (코드 검색)
   ```

2. **쿼리 최적화**
   ```
   입력: "부트스트랩 버튼 만들기"
   RAG 결과: Bootstrap Button docs
   최적화: "bootstrap button component pattern"
   ```

3. **결과 필터링**
   ```
   20개 매칭 → LLM이 관련성 평가 → 5개 고품질 결과
   ```

### 지능형 vs 단순형

```python
# 지능형 (기본, 권장)
Context7Agent(use_llm=True)
- 속도: 1-3초
- 비용: ~$0.0006/req
- 정확도: 높음

# 단순형 (빠름)
Context7Agent(use_llm=False)
- 속도: 100-500ms
- 비용: 무료
- 정확도: 중간
```

## API 예시

### 기본 쿼리

```bash
POST /a2a/ask
{
  "query": "부트스트랩으로 네비게이션 바 만들어줘",
  "doc_version": "bootstrap5.3",
  "enable_context7": false
}

# 응답
{
  "generated_code": "<nav class='navbar'>...</nav>",
  "rag_docs_count": 8,
  "codebase_matches_count": 0,
  "messages": [
    {
      "agent": "supervisor",
      "action": "route",
      "content": "Routing to: rag"
    },
    {
      "agent": "rag_specialist",
      "action": "document_search",
      "content": "Found 8 relevant documents"
    },
    {
      "agent": "code_generator",
      "action": "code_generation",
      "content": "Generated 245 chars of code"
    }
  ]
}
```

### Context7 포함

```bash
POST /a2a/ask
{
  "query": "기존 버튼 스타일로 새 카드 만들기",
  "enable_context7": true
}

# 응답
{
  "generated_code": "...",
  "rag_docs_count": 8,
  "codebase_matches_count": 5,
  "messages": [
    ...
    {
      "agent": "context7_specialist",
      "action": "codebase_search",
      "content": "Found 5 code matches",
      "mode": "intelligent"  # LLM 사용
    },
    ...
  ]
}
```

## 다음 단계

### 1. Context7 MCP Client 구현

```python
# backend/services/agents/context7_agent.py
# TODO 부분 활성화

from mcp.client.stdio import stdio_client
from mcp import ClientSession, StdioServerParameters

# _call_context7_mcp() 메서드 구현
```

### 2. 프론트엔드 연동

```javascript
// frontend/src/api.js
async function askAgent(query, enableContext7 = false) {
  const response = await fetch('/a2a/ask', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ query, enable_context7: enableContext7 })
  });
  
  return response.json();
}
```

### 3. Live Preview 구현

```javascript
// 생성된 코드를 iframe에 렌더링
function renderPreview(htmlCode) {
  const iframe = document.getElementById('preview');
  iframe.srcdoc = htmlCode;
}
```

## 성능 및 비용

| Agent | 시간 | 비용/req |
|-------|------|----------|
| Supervisor | <100ms | $0 (규칙 기반) |
| RAG Agent | 200-500ms | $0 |
| Context7 (지능형) | 1-3초 | $0.0006 |
| Code Generator | 2-5초 | $0.01-0.05 |
| **총합** | **3-9초** | **$0.01-0.05** |

## 문제 해결

### Q: "Context7 disabled" 메시지가 나옵니다

A: `enable_context7=true`로 설정하거나, Context7Agent가 비활성화된 것입니다.

### Q: Context7 에러가 발생합니다

A: Context7 MCP 서버가 설치되지 않았습니다. 현재는 placeholder로 동작하므로 정상입니다.

### Q: 응답이 너무 느립니다

A: 
- Context7을 비활성화하거나 `use_llm=False`로 설정
- Code Generator의 `temperature`를 조절

### Q: LangGraph 에러

A: `pip install langgraph` 실행 확인

## 참고 문서

- [A2A vs MCP 공식 정의](./a2a-vs-mcp-official-definition.md)
- [Agent 정의 명확화](./agent-definition-clarification.md)
- [Multi-Agent Graph 문서](../backend/services/multi_agent_graph.md)
- [Context7 Agent 문서](../backend/services/agents/context7_agent.md)
