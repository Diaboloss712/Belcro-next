# rag_agent.py

## Purpose
Bootstrap, React, Tailwind 문서를 벡터 검색하여 관련 정보를 제공하는 Agent입니다.

**지능형 Agent**: LLM이 사용자 쿼리를 분석하여 어떤 프레임워크를 검색할지 자동으로 결정합니다.

## Responsibilities

### 가져야 할 책임
- **LLM으로 쿼리 분석**: Bootstrap/React/Tailwind 중 어떤 프레임워크인지 감지
- **자동 namespace 선택**: 감지된 프레임워크의 문서 검색
- 사용자 쿼리를 기반으로 벡터 검색 수행
- Pinecone 벡터스토어에서 관련 문서 추출
- BM25 + 벡터 하이브리드 검색 실행
- 검색 결과를 `AgentState`에 저장

### 가져서는 안 되는 책임
- 코드 생성 (CodeGeneratorAgent의 책임)
- 코드베이스 검색 (Context7Agent의 책임)
- 라우팅 결정 (SupervisorAgent의 책임)
- 문서 임베딩 (embvector의 책임)

## Usage

### 지능형 Agent (기본, 권장)

```python
from backend.services.agents import RAGAgent

# LLM이 프레임워크를 자동 감지
agent = RAGAgent(
    use_llm=True,  # 기본값
    k=8
)

# 실행 - Tailwind 쿼리
state = {
    "query": "Tailwind로 버튼 만들기",
    "messages": []
}

result = await agent.execute(state)
# 자동으로 tailwind-latest에서 검색됨!
print(f"프레임워크: {result['detected_framework']}")
print(f"문서 수: {len(result['rag_docs'])}")

# 실행 - React 쿼리
state = {
    "query": "React useState 훅 사용법",
    "messages": []
}
result = await agent.execute(state)
# 자동으로 react-current에서 검색됨!
```

### 단순형 Agent (LLM 없음)

```python
# 고정된 프레임워크만 검색
agent = RAGAgent(
    use_llm=False,
    doc_version="bootstrap5.3"  # 항상 Bootstrap만
)

result = await agent.execute(state)
# 모든 쿼리가 bootstrap5.3에서만 검색됨
```

### Multi-Agent Graph 내에서

```python
# graph 내에서 자동으로 호출됨
graph = build_multi_agent_graph(
    rag_use_llm=True  # 지능형 RAG
)
result = await graph.ainvoke({"query": "Tailwind flexbox 레이아웃"})
```

## Dependencies

### 내부 의존성
- `backend.services.llm.get_retriever`: 벡터 검색기 생성
- `backend.services.agents.base.BaseAgent`: 기본 Agent 클래스
- `backend.config`: OpenAI API Key

### LLM 의존성 (지능형 Agent)
- `langchain_openai.ChatOpenAI`: 프레임워크 감지
- `langchain_core.prompts.ChatPromptTemplate`: 프롬프트
- `langchain_core.output_parsers.StrOutputParser`: 출력 파싱

### 외부 의존성
- **Pinecone**: 벡터 데이터베이스
- **Upstage Embeddings**: 텍스트 임베딩
- **LangChain Retrievers**: 검색 인터페이스

## Configuration

```python
# config.py에서 설정
PINECONE_API_KEY = "..."
PINECONE_INDEX_NAME = "belcro-docs"
UPSTAGE_API_KEY = "..."
```

## Output Schema

### 지능형 Agent 출력

```python
{
    "rag_docs": [
        Document(
            page_content="...",
            metadata={
                "url": "...",
                "title": "...",
                "slug": "...",
                "section": "...",
                "structure": [...],
                "horizontal_groups": [...]
            }
        ),
        ...
    ],
    "detected_framework": "tailwind-latest",  # LLM이 감지한 프레임워크
    "messages": [
        {
            "agent": "rag_specialist",
            "action": "framework_detection",
            "content": "Detected: tailwind-latest",
            "mode": "intelligent"
        },
        {
            "agent": "rag_specialist",
            "action": "document_search",
            "content": "Found 8 tailwind-latest documents",
            "mode": "intelligent"
        }
    ]
}
```

### 단순형 Agent 출력

```python
{
    "rag_docs": [...],
    "detected_framework": "bootstrap5.3",  # 기본값
    "messages": [
        {
            "agent": "rag_specialist",
            "action": "document_search",
            "content": "Found 8 documents (default: bootstrap5.3)",
            "mode": "simple"
        }
    ]
}
```

## Performance

### 지능형 Agent (use_llm=True)

- **프레임워크 감지**: ~300ms, $0.0002
- **벡터 검색**: 200-500ms
- **총 시간**: 500-800ms
- **LLM 비용**: ~$0.0002/req

### 단순형 Agent (use_llm=False)

- **벡터 검색**: 200-500ms
- **LLM 비용**: $0

### 비교

| 측면 | 지능형 | 단순형 |
|------|--------|--------|
| 속도 | 500-800ms | 200-500ms |
| 비용 | ~$0.0002/req | $0 |
| 정확도 | 높음 (자동 프레임워크) | 중간 (고정) |
| 유연성 | 높음 | 낮음 |

**권장**:
- 프로덕션: 지능형 (정확도 중시)
- 개발/테스트: 단순형 (속도 중시)

## 프레임워크 감지 규칙

LLM이 다음 키워드로 프레임워크를 감지합니다:

| 키워드 | 프레임워크 | Namespace |
|--------|-----------|-----------|
| "tailwind", "tw", "utility class", "bg-blue" | Tailwind CSS | tailwind-latest |
| "react", "component", "useState", "hook", "jsx" | React | react-current |
| "bootstrap", "btn", "navbar", "card", "modal" | Bootstrap | bootstrap5.3 |
| (명시 없음) | Bootstrap (기본값) | bootstrap5.3 |

## Crawling 정보

서버 시작 시 자동으로 다음 문서를 크롤링합니다:

```python
# backend/app.py의 _verify_and_update()
await crawl_bootstrap()   # https://getbootstrap.com
await crawl_react()       # https://react.dev
await crawl_tailwind()    # https://tailwindcss.com
```

**크롤링된 데이터**:
- `data/docs_bootstrap5.3.parquet`
- `data/react_docs.parquet`
- `data/tailwind_docs.parquet`

**Pinecone Namespace**:
- `bootstrap5.3`
- `react-current`
- `tailwind-latest`

## Notes

- `doc_version`은 Pinecone namespace와 일치해야 합니다
- 검색 결과는 relevance score 기준으로 정렬됩니다
- 문서가 없으면 빈 리스트를 반환하고 에러를 발생시키지 않습니다
- **크롤링은 이미 구현되어 있으며**, 서버 시작 시 자동 실행됩니다
