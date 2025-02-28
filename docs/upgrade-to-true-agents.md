# 진짜 Agent로 업그레이드하기 (선택사항)

현재 RAG Agent와 Context7 Agent를 LLM 기반 지능형 Agent로 업그레이드하는 방법입니다.

## 비용 vs 효과

| 구분 | 현재 (함수형) | 업그레이드 (LLM) | 비용 증가 |
|------|--------------|-----------------|----------|
| RAG Agent | 검색만 | 전략 결정 + 검색 | +$0.001/req |
| Context7 Agent | MCP 호출 | 쿼리 최적화 + 호출 | +$0.001/req |
| **총합** | $0.01-0.05 | $0.015-0.07 | **+50%** |

## Option 1: RAG Agent에 LLM 추가

### 현재 (함수형)

```python
class RAGAgent:
    async def execute(self, state):
        query = state["query"]
        retriever = get_retriever(query)
        docs = retriever.invoke(query, k=8)  # 항상 8개
        return {**state, "rag_docs": docs}
```

### 업그레이드 (LLM 기반)

```python
class SmartRAGAgent:
    def __init__(self):
        self.llm = ChatOpenAI(model="gpt-3.5-turbo")  # 저렴한 모델
    
    async def execute(self, state):
        query = state["query"]
        
        # 1. LLM이 쿼리 분석
        analysis = await self.llm.ainvoke(f"""
        쿼리를 분석하여 검색 전략을 JSON으로 반환:
        - k: 검색할 문서 수 (5-15)
        - frameworks: 관련 프레임워크 ["bootstrap"|"react"|"tailwind"]
        - complexity: 복잡도 ["simple"|"complex"]
        
        쿼리: {query}
        JSON:
        """)
        
        strategy = json.loads(analysis.content)
        
        # 2. 전략 기반 검색
        docs = []
        for fw in strategy["frameworks"]:
            retriever = get_retriever(query, doc_version=fw)
            docs.extend(retriever.invoke(query, k=strategy["k"]))
        
        # 3. LLM이 결과 평가
        quality = await self._evaluate_quality(docs, query)
        
        # 4. 품질 낮으면 재검색
        if quality < 0.7 and not state.get("retry"):
            state["retry"] = True
            refined_query = await self._refine_query(query, docs)
            return await self.execute({**state, "query": refined_query})
        
        return {**state, "rag_docs": docs}
```

**효과:**
- ✅ 동적 검색 개수 조정
- ✅ 멀티 프레임워크 자동 선택
- ✅ 품질 낮으면 자동 재검색

**비용:**
- +$0.001 per request (gpt-3.5-turbo)

## Option 2: Context7 Agent에 LLM 추가

### 현재 (함수형)

```python
class Context7Agent:
    async def execute(self, state):
        query = state["query"]
        # 쿼리 그대로 전달
        result = await self._call_context7_mcp(query)
        return {**state, "codebase_context": result}
```

### 업그레이드 (LLM 기반)

```python
class SmartContext7Agent:
    def __init__(self):
        self.llm = ChatOpenAI(model="gpt-3.5-turbo")
    
    async def execute(self, state):
        query = state["query"]
        rag_docs = state.get("rag_docs", [])
        
        # 1. LLM이 RAG 결과 분석
        doc_summary = "\n".join([d.metadata.get("slug", "") for d in rag_docs[:3]])
        
        # 2. 코드베이스 검색 쿼리 최적화
        optimized = await self.llm.ainvoke(f"""
        사용자 요청: {query}
        RAG 결과: {doc_summary}
        
        코드베이스에서 찾아야 할 것:
        - 기존 컴포넌트 패턴
        - 스타일 가이드
        - 유사 코드
        
        최적화된 검색 쿼리 (영어):
        """)
        
        # 3. Context7 호출
        result = await self._call_context7_mcp(optimized.content)
        
        # 4. 결과 필터링
        if result.get("matches"):
            filtered = await self._filter_results(result, query)
            result["matches"] = filtered
        
        return {**state, "codebase_context": result}
    
    async def _filter_results(self, result, query):
        """LLM이 관련 없는 결과 제거"""
        matches = result.get("matches", [])
        
        prompt = f"""
        사용자 요청: {query}
        코드 매칭: {len(matches)}개
        
        각 코드의 관련성을 0-10으로 평가하고 5 이상만 유지.
        JSON 배열로 인덱스 반환: [0, 2, 4, ...]
        """
        
        relevant = await self.llm.ainvoke(prompt)
        indices = json.loads(relevant.content)
        
        return [matches[i] for i in indices if i < len(matches)]
```

**효과:**
- ✅ RAG 결과 기반 쿼리 최적화
- ✅ 관련 없는 코드 자동 필터링
- ✅ 더 정확한 매칭

**비용:**
- +$0.001-0.002 per request

## 권장 사항

### 지금은 그대로 두세요! (함수형)

**이유:**

1. **비용 효율**: 검색은 고정 로직으로 충분
2. **성능**: LLM 없어서 더 빠름 (200ms vs 2000ms)
3. **안정성**: LLM 오류 가능성 없음
4. **단순성**: 디버깅 쉬움

### 나중에 필요하면 업그레이드

다음 상황에서만 업그레이드:

- ❌ 검색 품질 낮음 (현재는 충분)
- ❌ 사용자 불만 (아직 없음)
- ❌ 복잡한 쿼리 증가 (아직 아님)

**현재 우선순위:**
1. ✅ Context7 MCP Client 실제 구현
2. ✅ 프론트엔드 UI 개선
3. ✅ 성능 측정 및 최적화
4. ⏸️ Agent LLM 업그레이드 (나중에)

## 하이브리드 접근 (중간안)

필요한 부분만 LLM 추가:

```python
class HybridRAGAgent:
    def __init__(self):
        self.llm = None  # 기본은 없음
        self.use_llm_for_complex_queries = True
    
    async def execute(self, state):
        query = state["query"]
        
        # 간단한 쿼리는 고정 로직
        if len(query.split()) < 5:
            return await self._simple_search(query)
        
        # 복잡한 쿼리만 LLM 사용
        if self.use_llm_for_complex_queries:
            return await self._smart_search(query)
        
        return await self._simple_search(query)
```

**효과:**
- 90% 요청: 빠른 고정 검색
- 10% 요청: LLM 기반 스마트 검색
- 평균 비용: +$0.0002/req

## 결론

**현재 구현이 실용적입니다:**

- RAG/Context7: 함수형 유지 ✅
- Code Generator: LLM 유지 ✅
- Supervisor: LLM 유지 ✅

**"Agent"라는 용어:**
- 학술적으로는 부정확하지만
- 업계 관례상 허용됨
- 아키텍처 패턴으로서 의미 있음

**업그레이드는 선택사항:**
- 필요성 확인 후 결정
- 단계적으로 추가 가능
- 비용 대비 효과 고려
