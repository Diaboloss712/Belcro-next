# Belcro RAG 아키텍처 분석

## 현재 RAG 수준

### 1. Basic RAG vs Advanced RAG vs Modular RAG

#### 현재 시스템: **Hybrid RAG** (Basic → Intermediate 중간)

```
Basic RAG
├─ Simple Vector Search
└─ Single Retrieval Strategy

Hybrid RAG (← 현재 Belcro)
├─ BM25 (Keyword-based)
├─ Vector Search (Semantic)
├─ MMR (Maximal Marginal Relevance)
├─ Component Filtering
└─ Ensemble Retrieval (Weighted)

Advanced RAG
├─ Query Routing (Multi-Index)
├─ Reranking (Cross-Encoder)
├─ Self-RAG (자체 평가)
├─ HyDE (Hypothetical Document Embeddings)
├─ RAG-Fusion (Multiple Query Variants)
└─ Adaptive Retrieval

Modular RAG
├─ Retrieval Module (여러 retriever 조합)
├─ Generation Module (여러 generator 조합)
├─ Augmentation Module (여러 증강 전략)
└─ Evaluation Module (자동 평가)
```

### 2. Belcro의 현재 RAG 구성 요소

#### A. Retrieval Strategy (검색 전략)

**코드 위치**: `backend/services/llm.py#get_retriever()`

```python
def get_retriever(prompt: str, doc_version: str) -> EnsembleRetriever:
    # 1. BM25 Retriever (키워드 기반)
    bm25 = BM25Retriever.from_documents(_load_bm25_docs(doc_version))
    
    # 2. Vector Retriever with Component Filter (MMR)
    for comp in _extract_components(prompt):
        vector_with_filter = _vec().as_retriever(
            search_type="mmr",
            search_kwargs={"k": 2, "filter": {"slug": {"$eq": comp}}}
        )
    
    # 3. Vector Retriever without Filter (MMR)
    vector_general = _vec().as_retriever(
        search_type="mmr",
        search_kwargs={"k": 3}
    )
    
    # 4. Ensemble (Weighted Hybrid)
    weights = [0.3, 0.7/(n-1), 0.7/(n-1), ...]
    return EnsembleRetriever(retrievers=base, weights=weights)
```

**특징**:
- ✅ **Hybrid Search**: BM25 + Vector
- ✅ **MMR**: 중복 제거 (Maximal Marginal Relevance)
- ✅ **Component Filtering**: 컴포넌트별 필터링
- ✅ **Weighted Ensemble**: 가중치 조합
- ❌ **Reranking**: 없음 (Cross-Encoder로 재순위)
- ❌ **Query Routing**: 없음 (쿼리에 따라 다른 index 선택)
- ❌ **Self-RAG**: 없음 (검색 결과 자체 평가)

#### B. Chunking Strategy (청킹 전략)

**코드 위치**: `backend/services/embed.py#_chunk_document()`

```python
def _chunk_document(doc: Document, chunk_size: int = 1800, overlap: int = 300):
    # Structure-aware chunking
    base = doc.page_content
    struct = doc.metadata.get("structure", "")
    html = doc.metadata.get("example", "")
    
    full = f"{base}\n\nStructure: {struct}\n\nExample:\n{html}"
    
    # Sliding window with overlap
    chunks = []
    start = 0
    while start < len(full):
        end = start + chunk_size
        segment = full[start:end]
        chunks.append(Document(page_content=segment, metadata=doc.metadata))
        start += max(1, chunk_size - overlap)
    
    return chunks
```

**특징**:
- ✅ **Structure-Aware**: HTML 구조 포함
- ✅ **Sliding Window**: Overlap 300자
- ✅ **Metadata Preservation**: 메타데이터 보존
- ❌ **Semantic Chunking**: 의미 단위로 분할 (문장, 단락)
- ❌ **Recursive Chunking**: 계층적 분할
- ❌ **Parent-Child Chunking**: 상위-하위 컨텍스트

#### C. Embedding & Vector Store

**코드 위치**: `backend/services/embed.py#embvector()`

```python
# Embedding Model
emb = OpenAIEmbeddings(
    model=CFG.OPENAI_EMBED_MODEL,  # text-embedding-3-small (1536 dim)
    api_key=CFG.OPENAI_API_KEY
)

# Vector Store
store = PineconeVectorStore(
    index_name=CFG.PINE_INDEX,  # "belcro-docs"
    embedding=emb,
    namespace=namespace  # bootstrap5.3, react-current, tailwind-latest
)
```

**특징**:
- ✅ **OpenAI Embeddings**: `text-embedding-3-small` (1536차원)
- ✅ **Pinecone**: Serverless, Cosine 유사도
- ✅ **Namespace 분리**: 프레임워크별 격리
- ✅ **Deterministic IDs**: 중복 방지
- ❌ **LoRA**: 없음 (Fine-tuning 없음)
- ❌ **Custom Embeddings**: 도메인 특화 임베딩 없음

#### D. Generation Strategy (생성 전략)

**코드 위치**: `backend/services/llm.py#chat()`

```python
# Query Summarization
summary = _summarize_query(query)

# Retrieval
retriever = get_retriever(summary, doc_version)
docs = retriever.invoke(summary, k=8)

# Document Selection
picked = _select_docs_by_component(docs, per_comp=1, limit=4)

# Prompt Engineering
prompt = _make_prompt(summary, comps, structs, horizontal, hierarchy)

# Generation
raw = (_PROMPT | _LLM | _PARSER).invoke({"input": prompt})
```

**특징**:
- ✅ **Query Summarization**: 쿼리 요약으로 검색 정확도 향상
- ✅ **Component-based Selection**: 컴포넌트별 문서 선택
- ✅ **Structured Prompt**: 구조화된 프롬프트
- ❌ **Few-Shot Examples**: 예시 포함 없음
- ❌ **Chain-of-Thought**: 단계별 추론 없음

### 3. Namespace 관리 (CSS 프레임워크 분리)

#### Pinecone Namespace 구조

```
Pinecone Index: "belcro-docs"
├─ Namespace: bootstrap5.3
│  ├─ Documents: Bootstrap 5.3 docs
│  ├─ Parquet: data/docs_bootstrap5.3.parquet
│  └─ Embeddings: OpenAI text-embedding-3-small
│
├─ Namespace: react-current
│  ├─ Documents: React 19 docs
│  ├─ Parquet: data/react_docs.parquet
│  └─ Embeddings: OpenAI text-embedding-3-small
│
└─ Namespace: tailwind-latest
   ├─ Documents: Tailwind CSS 3.x docs
   ├─ Parquet: data/tailwind_docs.parquet
   └─ Embeddings: OpenAI text-embedding-3-small
```

**코드 위치**: `backend/app.py#_verify_and_update()`

```python
# Bootstrap
await asyncio.to_thread(embvector, b_docs, namespace=live_ver)  # "bootstrap5.3"

# React
await asyncio.to_thread(embvector, r_docs, namespace=f"react-{r_ver}")  # "react-current"

# Tailwind
await asyncio.to_thread(embvector, t_docs, namespace=f"tailwind-{t_ver}")  # "tailwind-latest"
```

**특징**:
- ✅ **완전 분리**: 각 프레임워크가 별도 namespace
- ✅ **독립 크롤링**: 각각 독립적으로 업데이트
- ✅ **Version 관리**: namespace에 버전 포함
- ✅ **Collision 방지**: namespace 간 충돌 없음
- ✅ **Selective Retrieval**: RAG Agent가 자동 선택

**Yes, 모듈처럼 완전히 분리되어 관리됩니다!** ✅

### 4. LoRA (Low-Rank Adaptation)

#### 현재 상태: **없음** ❌

```python
# backend/services/llm.py
_LLM = ChatOpenAI(
    api_key=CFG.OPENAI_API_KEY,
    model=CFG.OPENAI_CHAT_MODEL  # "gpt-4" or "gpt-3.5-turbo"
)

# backend/services/embed.py
emb = OpenAIEmbeddings(
    model=CFG.OPENAI_EMBED_MODEL,  # "text-embedding-3-small"
    api_key=CFG.OPENAI_API_KEY
)
```

**LoRA가 없는 이유**:
- LoRA는 모델 **Fine-tuning** 기법
- OpenAI API는 **호스팅된 모델**을 사용 (Fine-tuning 불가)
- LoRA를 사용하려면:
  - Llama, Mistral 같은 **오픈소스 모델** 필요
  - **로컬 또는 자체 서버**에서 호스팅
  - LoRA adapters를 학습 및 적용

**대안**:
- OpenAI Fine-tuning API (LoRA 아님, Full Fine-tuning)
- 오픈소스 LLM + LoRA (Llama 3 + LoRA adapters)

## 비교표

| 항목 | Belcro (현재) | Advanced RAG | Modular RAG |
|------|---------------|--------------|-------------|
| **검색 전략** | Hybrid (BM25 + Vector) | Multi-Stage Retrieval | Pluggable Modules |
| **Reranking** | ❌ | ✅ Cross-Encoder | ✅ Multiple Rerankers |
| **Query Routing** | ✅ (Namespace 선택) | ✅ Dynamic Routing | ✅ Rule + LLM Routing |
| **Self-Evaluation** | ❌ | ✅ | ✅ |
| **Chunking** | Fixed + Overlap | Semantic + Recursive | Adaptive Chunking |
| **LoRA** | ❌ | ❌ (Optional) | ❌ (Optional) |
| **Namespace 분리** | ✅ | ✅ | ✅ |
| **LLM** | OpenAI API | OpenAI / OSS | OpenAI / OSS |

## 개선 방향

### 1. Advanced RAG로 업그레이드

```python
# Reranking 추가
from langchain.retrievers import ContextualCompressionRetriever
from langchain.retrievers.document_compressors import CohereRerank

compressor = CohereRerank(model="rerank-english-v2.0")
compression_retriever = ContextualCompressionRetriever(
    base_compressor=compressor,
    base_retriever=ensemble_retriever
)
```

### 2. Semantic Chunking

```python
# LangChain Semantic Chunker
from langchain_experimental.text_splitter import SemanticChunker

chunker = SemanticChunker(OpenAIEmbeddings())
chunks = chunker.split_documents(docs)
```

### 3. Self-RAG

```python
# 검색 결과 평가
def evaluate_retrieval(query, docs):
    evaluator = ChatOpenAI()
    score = evaluator.invoke(f"Rate relevance of docs to query: {query}")
    if score < threshold:
        # Re-retrieve or use different strategy
        pass
```

### 4. LoRA 적용 (선택)

```python
# Llama 3 + LoRA
from transformers import AutoModelForCausalLM
from peft import PeftModel

base_model = AutoModelForCausalLM.from_pretrained("meta-llama/Llama-3-8B")
lora_model = PeftModel.from_pretrained(base_model, "path/to/lora/adapters")
```

## 결론

**현재 Belcro RAG 시스템**:
- 🟢 **Hybrid RAG** (BM25 + Vector + MMR)
- 🟡 **Intermediate 수준** (Basic과 Advanced 중간)
- 🟢 **Namespace 분리** 완벽 (Bootstrap, React, Tailwind)
- 🔴 **LoRA 없음** (OpenAI API 사용)
- 🔴 **Reranking 없음**
- 🔴 **Self-RAG 없음**

**충분한 수준**: 프로덕션에서 사용 가능한 견고한 Hybrid RAG ✅  
**개선 여지**: Reranking, Semantic Chunking, Self-Evaluation 추가 가능 🚀
