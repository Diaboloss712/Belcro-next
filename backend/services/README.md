# Services (`/backend/services`)

이 디렉터리는 프로젝트의 핵심 비즈니스 로직을 담당하는 서비스 모듈을 포함합니다.

## 원칙

- **독립성**: 각 서비스 파일은 특정 도메인(예: LLM, 임베딩, 크롤링)에 대한 책임만 집니다.
- **느슨한 결합**: 서비스 간의 직접적인 호출을 최소화하고, 필요 시 `core/dependencies.py` 등을 통한 의존성 주입을 사용합니다.
- **API 무관**: 이 디렉터리의 코드는 HTTP 요청/응답에 대해 전혀 몰라야 합니다.

---

### `llm.py`

- **역할**: RAG 파이프라인을 구성하고 실행하는 핵심 서비스.
- **라이브러리**: `langchain`, `langgraph`, `langchain_upstage`.
- **작동 방식**:
    1. `embed.py`의 Retriever와 `BM25Retriever`를 `EnsembleRetriever`로 결합하여 하이브리드 검색기를 구성합니다.
    2. `ChatPromptTemplate`을 사용해 검색된 문맥과 질문으로 프롬프트를 만듭니다.
    3. `ChatUpstage` 모델을 호출하고, `StrOutputParser`로 결과를 파싱하여 최종 답변을 생성합니다.
- **규칙**: RAG 파이프라인의 '조리법'에만 집중하며, 데이터베이스나 API의 세부 구현을 직접 다루지 않습니다.

### `embed.py`

- **역할**: 텍스트 임베딩 및 벡터 저장소(Pinecone) 관리.
- **라이브러리**: `pinecone-client`, `langchain_upstage`.
- **작동 방식**:
    - `UpstageEmbeddings`로 텍스트를 벡터로 변환합니다.
    - `pinecone-client`를 사용해 벡터와 메타데이터를 `upsert`합니다. ID(URL 해시 등)를 기준으로 중복 저장을 방지합니다.
    - 쿼리 시 유사도 높은 `Document` 객체 리스트를 반환하는 Retriever 인터페이스를 제공합니다.
- **규칙**: '벡터 DB 관리자' 역할만 수행하며, LLM이나 RAG의 존재를 몰라야 합니다.

### `crawling.py`

- **역할**: 외부 웹사이트에서 원시 데이터(HTML)를 수집.
- **라이브러리**: `requests`, `beautifulsoup4`, `lxml`.
- **작동 방식**: 사이트맵이나 링크 재귀 탐색으로 URL을 수집하고, `requests`와 `beautifulsoup4`로 필요한 HTML 부분만 추출하여 중간 파일(JSONL)로 저장합니다.
- **규칙**: 오직 '수집'만 담당하며, 파싱이나 임베딩에 관여하지 않습니다.

### `parsers.py`

- **역할**: 수집된 원시 데이터(HTML)를 의미 있는 텍스트 청크로 파싱.
- **라이브러리**: `langchain_text_splitters`, `beautifulsoup4`.
- **작동 방식**: `RecursiveCharacterTextSplitter` 등을 사용해 HTML에서 추출한 텍스트를 적절한 크기의 청크로 분할하고, 메타데이터(출처 등)를 첨부합니다.
- **규칙**: '데이터 정제 및 분할' 역할에만 집중합니다.
