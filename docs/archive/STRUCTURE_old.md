# Belcro-next 프로젝트 구조 가이드

이 문서는 현재 코드베이스를 기능/역할별로 명확히 나눠 헷갈림을 줄이기 위한 구조 제안과 실제 반영 현황을 설명합니다.

## 최상위 레이아웃
```
Belcro-next/
├─ app.py                  # FastAPI 엔트리포인트(+ MCP 마운트, /api/* 엔드포인트)
├─ config.py               # 환경 변수/모델/인덱스 설정
├─ llm.py                  # OpenAI LLM, 앙상블 리트리버, VectorStore 준비/헬퍼
├─ embed.py                # 구조 인지 청킹 + Pinecone 업서트(결정적 ID)
├─ graph.py                # LangGraph 파이프라인(요약→검색→합성)
├─ models.py               # Pydantic 모델 (ChatRequest/Response 등)
├─ parsers.py              # HTML 파서(라인 주석 등)
├─ benchmark_current.py    # 성능 벤치마크(크롤/청킹/임베딩/검색)
├─ evaluate_system.py      # RAGAS 평가(생성=OpenAI, 평가=Clova, 임베딩=BGE/e5)
├─ evaluate.py             # 기존 평가 스크립트(비교/시각화 유틸)
├─ requirements.txt        # 의존성 고정
├─ STRUCTURE.md            # 이 문서
│
├─ crawlers/               # 문서 소스별 크롤러
│  ├─ __init__.py
│  ├─ bootstrap.py         # Bootstrap 전용(Context7 스타일 기초)
│  ├─ react.py             # React 문서 크롤(학습/예제 위주)
│  └─ tailwind.py          # Tailwind 문서 크롤
│
├─ frontend/               # Live Preview 정적 UI (Tailwind 기반)
│  ├─ index.html
│  └─ main.js
│
├─ data/                   # 산출물(Parquet/JSON/차트 등)
│  ├─ meta.json            # 최신 버전/컴포넌트 메타
│  ├─ docs_5.3.parquet     # Bootstrap 파케이(버전별)
│  ├─ react_docs.parquet   # React 파케이
│  ├─ tailwind_docs.parquet# Tailwind 파케이
│  └─ current_performance.json
│
└─ .env                    # OPENAI/PINECONE/CLOVA 등 시크릿
```

## 역할별 설명
- crawlers/
  - `bootstrap.py`: 사이트맵 기반으로 섹션/슬러그 수집 후, 페이지에서 예제/구조/수평 클래스/키워드/설명 추출
  - `react.py`: `react.dev`의 /learn 문서를 중심으로 텍스트/예제를 수집(과도한 트래픽 방지를 위해 상위 N건)
  - `tailwind.py`: `tailwindcss.com/docs` 문서를 중심으로 텍스트/예제를 수집
  - 출력 스키마는 공통 메타 키를 유지(`source, version, section, slug, description, example, structure, horizontal_groups, keywords, style_categories, component`)

- embed.py
  - 문서 → 구조 인지 청킹 → OpenAI 임베딩 → Pinecone 업서트(결정적 ID)
  - 인덱스 차원은 `config.OPENAI_EMBED_MODEL`에 맞춰 `llm.ensure_vectorstore_ready()`에서 자동 생성

- llm.py
  - `get_retriever()`: BM25 + 벡터(필터/MMR) 앙상블
  - `_compiled_patterns()` 안전화: `CFG.COMPONENTS` 미설정 시에도 동작
  - `chat()`: 요약 → 검색 → 문맥 기반 HTML 합성 및 라인 주석

- graph.py
  - LangGraph 구성: summarize → retrieve → synthesize
  - `/api/graph_ask`에서 사용

- app.py
  - `/api/check`: 필요 시 각각 Bootstrap/React/Tailwind 크롤+임베딩 수행
  - `/api/preview`: 소스별 CDN 주입한 전체 HTML 래핑 반환
  - `/api/graph_ask`: LangGraph 기반 생성
  - `/api/ui`: `frontend/` 정적 서빙

- evaluate_system.py
  - 데이터셋 빌드(생성 LLM=OpenAI) → RAGAS 평가(LLM=Clova, 임베딩=BGE/e5) → JSON 저장

## 이전 파일 대비 변경점
- 기존 루트의 `crawling.py`, `crawling_react.py`, `crawling_tailwind.py`는 `crawlers/`로 기능 이전됨
  - 참고: 하위호환 위해 임포트를 전부 `crawlers/` 기준으로 교체했으므로 루트 파일은 사용하지 않는 것을 권장

## 향후 리팩터링(2차)
- 평가 LLM Clova REST 연동(폴백 제거) — `evaluate_system.py`
- crawlers/* Context7 스타일 고도화: 코드/프롭/테이블 파싱 강화
- LangGraph: 소스 브랜칭/리랭킹/후처리 노드 추가
- frontend: 문서 트레이스 탭/옵션 인터랙션/토큰/지연 표시 강화

## 사용 팁
- 최초 실행 후 `/api/check`로 크롤/임베딩 자동 준비
- Live Preview: `http://localhost:8000/api/ui`
- 벤치마크: `python benchmark_current.py`
- 정확도: `python evaluate_system.py --version 5.3 --emb bge` (평가 LLM 기본 Clova)
