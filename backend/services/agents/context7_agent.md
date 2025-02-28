# context7_agent.py

## Purpose
Context7 MCP 서버를 외부 프로세스로 호출하여 사용자의 코드베이스를 검색하는 Agent입니다.
**진정한 A2A(Agent-to-Agent) 통신을 구현**합니다.

**지능형 Agent**: LLM을 사용하여 Tool 선택, 쿼리 최적화, 결과 필터링을 수행합니다.

## Responsibilities

### 가져야 할 책임
- Context7 MCP 서버를 외부 프로세스로 실행 및 통신
- **LLM을 사용하여 적절한 Tool 선택** (search_code vs find_patterns)
- **RAG 결과를 분석하여 쿼리 최적화** (영어 키워드로)
- 사용자 코드베이스에서 관련 코드 패턴 검색
- **검색 결과를 LLM으로 필터링** (관련 없는 코드 제거)
- 검색 결과를 다른 Agent가 사용할 수 있도록 변환
- Context7 연동 실패 시 graceful fallback

### 가져서는 안 되는 책임
- 문서 검색 (RAGAgent의 책임)
- 코드 생성 (CodeGeneratorAgent의 책임)
- Context7 MCP 서버 구현 (외부 패키지)
- 코드베이스 인덱싱 (Context7의 책임)

## Usage

### 지능형 Agent (기본, 권장)

```python
from backend.services.agents import Context7Agent

# LLM을 사용하는 지능형 Agent
agent = Context7Agent(
    repo_path="/path/to/your/codebase",
    enabled=True,
    use_llm=True,  # 기본값
    model="gpt-3.5-turbo"  # 저렴한 모델
)

# 실행
state = {
    "query": "기존 버튼 컴포넌트 찾기",
    "rag_docs": [...],  # RAG 결과 (분석용)
    "messages": []
}

result = await agent.execute(state)
if result['codebase_context']:
    matches = result['codebase_context']['matches']
    print(f"찾은 코드: {len(matches)}개")
    print(f"사용한 Tool: {result['codebase_context']['tool']}")
```

### 단순형 Agent (LLM 없음)

```python
# LLM 없이 고정 로직만 사용
agent = Context7Agent(
    repo_path="/path/to/your/codebase",
    use_llm=False  # LLM 비활성화
)

# 항상 search_code tool만 사용
result = await agent.execute(state)
```

### Context7 비활성화

```python
# Context7이 없거나 불필요한 경우
agent = Context7Agent(enabled=False)

# 실행 시 자동으로 스킵됨
result = await agent.execute(state)
# result['codebase_context'] == None
```

## Dependencies

### 내부 의존성
- `backend.services.agents.base.BaseAgent`: 기본 Agent 클래스
- `backend.config`: OpenAI API Key

### LLM 의존성 (지능형 Agent)
- `langchain_openai.ChatOpenAI`: Tool 선택, 쿼리 최적화, 결과 필터링
- `langchain_core.output_parsers.StrOutputParser`: 출력 파싱

### 외부 의존성 (TODO: 구현 필요)
- **Context7 MCP Server**: `npx -y @context7/mcp-server`
- **MCP Client**: `mcp.client.stdio`
- **MCP Protocol**: `mcp`

## A2A 통신 구조

### 지능형 Multi-Agent 플로우

```
사용자 쿼리: "부트스트랩 버튼 컴포넌트 만들기"
    ↓
RAG Agent: Bootstrap 문서 검색
    ↓
Supervisor Agent: 라우팅 결정
    ↓
Context7Agent (지능형)
    ├─ LLM: RAG 결과 분석
    ├─ LLM: Tool 선택 (search_code vs find_patterns)
    ├─ LLM: 쿼리 최적화 ("button component pattern" → 영어)
    ↓
MCP Client (stdio)
    ↓
Context7 MCP Server (외부 프로세스) ← A2A!
    ↓
코드베이스 검색
    ↓
Context7Agent
    ├─ LLM: 결과 필터링 (관련성 평가)
    └─ 최종 결과 반환
    ↓
Code Generator Agent: 코드 생성
```

이 구조는 **진정한 지능형 Multi-Agent A2A**입니다:
- **지능형 Agent**: LLM이 의사결정 (Tool 선택, 최적화)
- **외부 통신**: 별도 프로세스 (Context7 MCP Server)
- **표준 프로토콜**: MCP 사용
- **협업**: Agent 간 상태 공유 및 조율

## Configuration

```python
# 환경 변수 (선택적)
CONTEXT7_ENABLED=true
CONTEXT7_REPO_PATH=/path/to/repo

# Python 코드
agent = Context7Agent(
    repo_path=os.getenv("CONTEXT7_REPO_PATH"),
    enabled=os.getenv("CONTEXT7_ENABLED", "false") == "true"
)
```

## Output Schema

### 지능형 Agent 출력

```python
{
    "codebase_context": {
        "matches": [
            {
                "file": "src/components/Button.tsx",
                "code": "export const Button = () => { ... }",
                "line": 10,
                "score": 0.95
            },
            ...
        ],
        "total": 5,
        "query": "button component pattern",  # 최적화된 쿼리
        "tool": "search_code",  # LLM이 선택한 Tool
        "optimized": True
    },
    "messages": [
        {
            "agent": "context7_specialist",
            "action": "codebase_search",
            "content": "Found 5 code matches",
            "mode": "intelligent"  # LLM 사용
        }
    ]
}
```

Context7이 비활성화되거나 에러 발생 시:
```python
{
    "codebase_context": None,
    "messages": [
        {
            "agent": "context7_specialist",
            "action": "skip",
            "content": "Context7 disabled"
        }
    ]
}
```

## Implementation Notes

### 지능형 검색 플로우

```python
async def _intelligent_search(self, query: str, state: AgentState):
    # 1. RAG 결과 분석
    rag_docs = state.get("rag_docs", [])
    rag_summary = self._summarize_rag_results(rag_docs)
    
    # 2. LLM이 Tool 선택 및 쿼리 최적화
    analysis = await self._analyze_query(query, rag_summary)
    # analysis = {
    #     "tool": "search_code",
    #     "optimized_query": "button component tsx",
    #     "reasoning": "User wants to find button code",
    #     "params": {"max_results": 10}
    # }
    
    # 3. MCP 호출
    result = await self._call_context7_mcp(
        tool_name=analysis["tool"],
        query=analysis["optimized_query"],
        params=analysis["params"]
    )
    
    # 4. LLM이 결과 필터링
    if result.get("matches"):
        filtered = await self._filter_results(result["matches"], query)
        result["matches"] = filtered
    
    return result
```

### 현재 상태 (MCP 통신 Placeholder)

```python
async def _call_context7_mcp(self, tool_name: str, query: str, params: dict):
    # TODO: 실제 MCP 통신 구현 필요
    return {
        "matches": [],
        "total": 0,
        "query": query,
        "tool": tool_name,
        "optimized": True
    }
```

### 실제 구현 (예정)

```python
async def _call_context7_mcp(self, tool_name: str, query: str, params: dict):
    from mcp.client.stdio import stdio_client
    from mcp import ClientSession, StdioServerParameters
    
    server_params = StdioServerParameters(
        command="npx",
        args=["-y", "@context7/mcp-server"],
        env={"REPO_PATH": self.repo_path or "."}
    )
    
    async with stdio_client(server_params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            
            # LLM이 선택한 Tool 호출
            result = await session.call_tool(tool_name, {
                "query": query,
                "max_results": params.get("max_results", 10)
            })
            
            return result.content
```

## Error Handling

Context7 연동 실패는 시스템 전체를 멈추지 않습니다:
- Context7이 없으면 `codebase_context=None`으로 계속 진행
- 다른 Agent(RAG, Code Generator)는 정상 동작
- 에러 메시지는 `messages`에 기록

## Performance

### 지능형 Agent (use_llm=True)

- **LLM 호출**: 
  - Tool 선택: ~500ms, $0.0003
  - 결과 필터링: ~500ms, $0.0003
  - **총 LLM 비용**: ~$0.0006 per request
- **MCP 통신**: 100-300ms
- **검색 시간**: Context7 성능에 의존
- **총 시간**: 1-3초
- **권장 타임아웃**: 10초

### 단순형 Agent (use_llm=False)

- **LLM 호출**: 없음
- **MCP 통신**: 100-300ms
- **검색 시간**: Context7 성능에 의존
- **총 시간**: 100-500ms
- **권장 타임아웃**: 5초

### 비교

| 측면 | 지능형 | 단순형 |
|------|--------|--------|
| 속도 | 느림 (1-3초) | 빠름 (100-500ms) |
| 비용 | $0.0006/req | 무료 |
| 정확도 | 높음 (LLM 최적화) | 중간 |
| Tool 선택 | 동적 | 고정 (search_code) |
| 결과 품질 | 높음 (필터링) | 중간 |

**권장**: 
- 프로덕션: 지능형 (정확도 중시)
- 개발/테스트: 단순형 (속도 중시)

## Future Enhancements

1. **HTTP 기반 통신**: MCP stdio 대신 HTTP API 지원
2. **캐싱**: 동일 쿼리 반복 검색 방지
3. **병렬 검색**: 여러 코드베이스 동시 검색
4. **파일 필터링**: 파일 타입, 경로 등으로 필터링
5. **재검색 로직**: 결과가 부족하면 자동 재검색
6. **Tool 조합**: search_code + find_patterns 동시 사용
