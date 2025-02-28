# code_agent.py

## Purpose
RAG 검색 결과와 코드베이스 컨텍스트를 통합하여 최적의 프론트엔드 코드를 생성하는 Agent입니다.

## Responsibilities

### 가져야 할 책임
- RAG Agent의 문서 검색 결과 활용
- Context7 Agent의 코드베이스 패턴 활용
- 사용자 요청에 맞는 HTML/CSS/JS 코드 생성
- 생성된 코드에 대한 한국어 설명 추가
- 컴포넌트와 클래스 정보 추출 및 활용

### 가져서는 안 되는 책임
- 문서 검색 (RAGAgent의 책임)
- 코드베이스 검색 (Context7Agent의 책임)
- 라우팅 결정 (SupervisorAgent의 책임)
- 코드 실행 및 검증

## Usage

### 기본 사용

```python
from backend.services.agents import CodeGeneratorAgent

# Agent 생성
agent = CodeGeneratorAgent(model="gpt-4")

# 실행 (RAG 및 Context7 결과 필요)
state = {
    "query": "부트스트랩으로 반응형 카드 만들기",
    "rag_docs": [...],  # RAGAgent의 출력
    "codebase_context": {...},  # Context7Agent의 출력
    "messages": []
}

result = await agent.execute(state)
print(result['generated_code'])
```

### Multi-Agent Graph 내에서

```python
# Supervisor가 자동으로 호출 순서 관리
graph = build_multi_agent_graph()
result = await graph.ainvoke({"query": "..."})

# 최종 결과
code = result['generated_code']
```

## Dependencies

### 내부 의존성
- `backend.services.agents.base.BaseAgent`: 기본 Agent 클래스
- `backend.services.llm.extract_html_from_llm_output`: HTML 추출 유틸
- `backend.config`: 설정 (API 키 등)

### 외부 의존성
- **LangChain**: 프롬프트 및 체인 관리
- **OpenAI GPT-4**: 코드 생성 LLM
- **RAGAgent**: 문서 검색 결과 제공
- **Context7Agent**: 코드베이스 컨텍스트 제공

## Code Generation Workflow

1. **정보 추출**
   - RAG 문서에서 컴포넌트 및 클래스 추출
   - Context7에서 코드 패턴 추출

2. **프롬프트 구성**
   - 시스템 메시지: 역할 및 규칙 정의
   - 사용자 메시지: 쿼리 + 컨텍스트

3. **LLM 호출**
   - OpenAI GPT-4로 코드 생성
   - Temperature 0.7로 창의성 확보

4. **후처리**
   - HTML 코드 추출
   - 메시지 히스토리에 기록

## Prompt Structure

### System Message

```
당신은 시니어 프론트엔드 엔지니어입니다.
Bootstrap, React, Tailwind를 활용한 최적의 코드를 생성합니다.

규칙:
1. <body> 태그 내부 HTML만 반환
2. 제공된 컴포넌트와 클래스만 사용
3. 사용자의 기존 코드 패턴을 참고하여 일관성 유지
4. 코드 하단에 '## 설명' 섹션을 한국어로 추가
5. 모던하고 반응형 디자인 적용
```

### User Message

```
사용자 요청: {query}

사용 가능한 컴포넌트: {components}
사용 가능한 클래스: {structures}

사용자의 기존 코드 패턴:
{codebase_patterns}

위 정보를 활용하여 최적의 코드를 생성하세요.
```

## Output Schema

```python
{
    "generated_code": """
        <nav class="navbar navbar-expand-lg navbar-light bg-light">
            <div class="container-fluid">
                <a class="navbar-brand" href="#">Navbar</a>
                ...
            </div>
        </nav>
        
        ## 설명
        부트스트랩 5.3의 navbar 컴포넌트를 사용하여...
    """,
    "messages": [
        {
            "agent": "code_generator",
            "action": "code_generation",
            "content": "Generated 1234 characters of code"
        }
    ]
}
```

## Configuration

```python
# config.py
OPENAI_API_KEY = "sk-..."
OPENAI_CHAT_MODEL = "gpt-4"  # 또는 "gpt-3.5-turbo"

# Agent 생성 시
agent = CodeGeneratorAgent(model="gpt-4")
```

## Performance

- **평균 생성 시간**: 2-5초 (GPT-4 기준)
- **토큰 사용량**: 500-2000 tokens
- **비용**: GPT-4 기준 $0.01-0.05 per request

## Quality Factors

코드 품질에 영향을 주는 요소들:

1. **RAG 문서 품질**
   - 관련성 높은 문서일수록 좋은 결과
   - 최소 3-5개 문서 권장

2. **코드베이스 패턴**
   - 사용자의 기존 스타일 반영
   - 일관성 있는 코드 생성

3. **쿼리 명확성**
   - 구체적인 요청일수록 정확한 코드
   - 예: "버튼" → "파란색 큰 버튼"

4. **LLM 모델**
   - GPT-4: 높은 품질, 느림
   - GPT-3.5-turbo: 빠름, 품질 약간 낮음

## Error Handling

```python
# 쿼리 누락
if not query:
    return {**state, "error": "[code_generator] Query is required"}

# LLM 호출 실패
try:
    code = await self.llm.ainvoke(...)
except Exception as e:
    # BaseAgent의 에러 처리가 자동으로 처리
    raise
```

## Future Enhancements

1. **코드 검증**: ESLint, Prettier 통합
2. **테스트 생성**: 생성된 코드의 테스트 자동 생성
3. **다국어 설명**: 영어, 일본어 등 지원
4. **스타일 가이드**: 사용자 정의 스타일 가이드 적용
5. **A/B 테스트**: 여러 버전 생성 및 비교
