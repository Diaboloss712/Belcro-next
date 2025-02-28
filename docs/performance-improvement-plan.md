# Belcro RAG 시스템 성능 개선 계획

## 현재 상태 (Baseline)

### 시스템 구성
- **RAG 방식**: Hybrid RAG (BM25 + Vector + MMR)
- **Reranking**: ❌ 없음
- **Self-RAG**: ❌ 없음
- **LoRA**: ❌ 없음
- **Chunking**: Fixed size (1800 chars) + Overlap (300 chars)
- **Embedding**: OpenAI `text-embedding-3-small` (1536 dim)
- **LLM**: OpenAI GPT-4 / GPT-3.5-turbo

### 예상 성능
- **검색 정확도**: 70-80%
- **응답 시간**: 500-800ms (RAG) + 2-5초 (코드 생성)
- **Framework 감지 정확도**: 85-95%

## 개선 계획

### Phase 1: Reranking 추가 (우선순위: 높음)

#### 목표
- Precision +15-20% 향상
- 낮은 품질 문서 필터링

#### 구현
```python
# backend/services/reranker.py (신규 생성)

from langchain.retrievers import ContextualCompressionRetriever
from langchain.retrievers.document_compressors import CohereRerank

class BelcroReranker:
    def __init__(self, model="rerank-english-v2.0"):
        self.compressor = CohereRerank(model=model, top_n=4)
    
    def rerank(self, base_retriever):
        return ContextualCompressionRetriever(
            base_compressor=self.compressor,
            base_retriever=base_retriever
        )
```

#### 통합
```python
# backend/services/llm.py 수정

def get_retriever_with_reranking(prompt: str, doc_version: str):
    base_retriever = get_retriever(prompt, doc_version)
    reranker = BelcroReranker()
    return reranker.rerank(base_retriever)
```

#### 예상 결과
- **Precision**: 70% → 85-90%
- **응답 시간**: +200-300ms (Cohere API 호출)
- **비용**: +$0.001/req

---

### Phase 2: Self-RAG (우선순위: 중간)

#### 목표
- 검색 결과 품질 평가
- 낮은 relevance 시 재검색

#### 구현
```python
# backend/services/self_rag.py (신규 생성)

from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate

class SelfRAGEvaluator:
    def __init__(self):
        self.llm = ChatOpenAI(model="gpt-3.5-turbo", temperature=0)
        self.eval_prompt = ChatPromptTemplate.from_messages([
            ("system", "Rate the relevance of these documents to the query. "
                      "Return JSON: {\"score\": 0-10, \"reason\": \"...\"}"),
            ("user", "Query: {query}\n\nDocuments:\n{docs}")
        ])
    
    async def evaluate(self, query: str, docs: list) -> dict:
        docs_text = "\n\n".join([d.page_content[:200] for d in docs])
        result = await self.llm.ainvoke(
            self.eval_prompt.format(query=query, docs=docs_text)
        )
        return json.loads(result.content)
    
    async def retrieve_with_self_rag(self, query: str, retriever):
        docs = retriever.invoke(query)
        eval_result = await self.evaluate(query, docs)
        
        if eval_result["score"] < 7:
            # 재검색 (다른 전략)
            docs = retriever.invoke(query, search_kwargs={"k": 12})
        
        return docs, eval_result
```

#### 예상 결과
- **Accuracy**: +10-15%
- **응답 시간**: +500ms (평가 LLM 호출)
- **비용**: +$0.0002/req

---

### Phase 3: Semantic Chunking (우선순위: 중간)

#### 목표
- 의미 단위로 청킹
- 컨텍스트 보존

#### 구현
```python
# backend/services/embed.py 수정

from langchain_experimental.text_splitter import SemanticChunker
from langchain_openai import OpenAIEmbeddings

def _semantic_chunk_document(doc: Document) -> List[Document]:
    """Semantic chunking"""
    embeddings = OpenAIEmbeddings(model=CFG.OPENAI_EMBED_MODEL)
    chunker = SemanticChunker(embeddings)
    
    return chunker.split_documents([doc])
```

#### 예상 결과
- **Recall**: +5-10%
- **청킹 시간**: 기존 대비 +50% (임베딩 오버헤드)
- **비용**: +$0.0001/doc (청킹 시 임베딩)

---

### Phase 4: Query Expansion (우선순위: 낮음)

#### 목표
- 쿼리를 여러 변형으로 확장
- 더 넓은 검색

#### 구현
```python
# backend/services/query_expansion.py

class QueryExpander:
    def expand(self, query: str) -> List[str]:
        # LLM으로 유사 쿼리 생성
        expanded = [
            query,
            f"{query} 예제",
            f"{query} 사용법",
            f"how to {query}"
        ]
        return expanded
```

#### 예상 결과
- **Recall**: +3-5%
- **응답 시간**: +100ms
- **비용**: +$0.0001/req

---

## 성능 측정 계획

### 1. Baseline 측정 (현재)

```bash
python benchmark_baseline.py
```

**측정 항목**:
- ✅ 응답 시간 (평균, 최소, 최대)
- ✅ 성공률
- ✅ Framework 감지 정확도
- ✅ 문서 검색 개수
- ✅ 코드 생성 품질

**결과 저장**:
- `benchmark_results/baseline_latest.json`
- `benchmark_results/baseline_YYYYMMDD_HHMMSS.json`

---

### 2. Phase 1 개선 후 측정

**구현**:
1. Reranking 추가
2. 코드 통합

**측정**:
```bash
python benchmark_improved.py --phase 1
```

**비교**:
```bash
python compare_benchmarks.py baseline_latest.json improved_phase1.json
```

---

### 3. Phase 2 개선 후 측정

**구현**:
1. Self-RAG 추가
2. 코드 통합

**측정**:
```bash
python benchmark_improved.py --phase 2
```

---

### 4. 최종 비교

**측정**:
```bash
python compare_benchmarks.py --all
```

**출력**:
- 텍스트 리포트
- 시각화 차트 (PNG)
- CSV 데이터

---

## 예상 개선 효과

| 측면 | Baseline | Phase 1 (+Rerank) | Phase 2 (+Self-RAG) | Phase 3 (+Semantic) |
|------|----------|-------------------|---------------------|---------------------|
| **Precision** | 70% | 85-90% | 88-92% | 88-92% |
| **Recall** | 75% | 75% | 80-85% | 85-90% |
| **Accuracy** | 72% | 80-85% | 85-90% | 88-92% |
| **Response Time** | 500ms | 700-800ms | 1200-1300ms | 1300-1500ms |
| **비용/req** | $0.01 | $0.011 | $0.0112 | $0.0113 |

---

## 실행 순서

### 1단계: Baseline 측정 (지금!)

```bash
# 현재 시스템 성능 측정
python benchmark_baseline.py
```

### 2단계: 결과 확인

```bash
# 결과 확인
cat benchmark_results/baseline_latest.json

# 시각화 (선택)
python visualize_benchmark.py benchmark_results/baseline_latest.json
```

### 3단계: Phase 1 개선 작업

```bash
# 1. Reranking 구현
# 2. 코드 통합
# 3. 테스트
```

### 4단계: Phase 1 측정

```bash
python benchmark_improved.py --phase 1
```

### 5단계: 비교

```bash
python compare_benchmarks.py
```

---

## 주의사항

### API 비용
- Baseline 측정: 약 $0.15 (15개 쿼리 × $0.01)
- Phase 1 측정: 약 $0.17 (15개 쿼리 × $0.011)
- **총 예상 비용**: $0.50-1.00

### 시간
- Baseline 측정: 약 5-10분
- 각 Phase 측정: 약 5-10분
- **총 예상 시간**: 30-60분

### 데이터
- 각 측정마다 JSON 파일 생성
- 약 50-100KB per file
- Git에 커밋하여 히스토리 추적

---

## 다음 단계

1. ✅ **지금**: Baseline 측정 실행
2. ⏳ **다음**: Reranking 구현
3. ⏳ **그 다음**: Self-RAG 구현
4. ⏳ **마지막**: 최종 비교 및 문서화

**Let's go!** 🚀
