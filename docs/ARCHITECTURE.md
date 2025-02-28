# Belcro-next 아키텍처

이 문서는 Belcro-next 프로젝트의 프론트엔드와 백엔드 아키텍처를 정의합니다.

## 1. 최상위 구조

```
/Belcro-next
|-- .githooks/         # Git 훅 (필요시 사용)
|-- backend/           # FastAPI 백엔드
|-- frontend/          # HTML, JS, CSS 프론트엔드
|-- docs/              # 프로젝트 문서 (ARCHITECTURE.md, CONVENTIONS.md)
|-- data/              # 데이터 파일 (JSON, CSV 등)
|-- tests/             # 통합 테스트 및 E2E 테스트
|-- .gitignore
|-- README.md
```

## 2. 백엔드 (`/backend`)

FastAPI 기반의 API 서버입니다.

```
/backend
|-- app.py             # FastAPI 앱 초기화, 미들웨어, 라우터 설정
|-- core/              # 핵심 로직 및 설정
|   |-- config.py      # 환경변수 등 설정 관리
|-- services/          # 비즈니스 로직 (LLM, RAG, 크롤링 등)
|   |-- crawling.py    # 데이터 크롤링
|   |-- embed.py       # 임베딩 및 벡터 저장
|   |-- llm.py         # LLM 모델 연동 및 앙상블 검색
|-- models/            # Pydantic 모델 (데이터 유효성 검사)
|   |-- request.py
|   |-- response.py
|-- api/               # API 엔드포인트 라우터
|   |-- v1/
|       |-- chat.py
|-- benchmark/         # 성능 평가 관련 스크립트
|   |-- evaluate.py
|-- README.md          # 백엔드 디렉터리 설명 및 규칙
```

## 3. 프론트엔드 (`/frontend`)

Vanilla JS와 TailwindCSS를 사용한 Live Preview 인터페이스입니다.

```
/frontend
|-- index.html         # 메인 페이지
|-- js/                # JavaScript 파일
|   |-- main.js        # 메인 로직 (이벤트 리스너, UI 조작)
|   |-- api.js         # 백엔드 API 통신
|   |-- ui.js          # UI 컴포넌트 동적 생성
|-- css/               # CSS 파일
|   |-- tailwind.css   # TailwindCSS 빌드 결과물
|   |-- style.css      # 전역적으로 사용될 기본 스타일
|-- components/        # 재사용 가능한 UI 컴포넌트 (HTML, JS, CSS)
|   |-- chat-bubble/   # 예시: 챗버블 컴포넌트
|       |-- index.html
|       |-- script.js
|       |-- style.css  # 해당 컴포넌트에서만 사용하는 스코프된 CSS
|-- assets/            # 이미지, 폰트 등 정적 에셋
|-- README.md          # 프론트엔드 디렉터리 설명 및 규칙
|-- tailwind.config.js # TailwindCSS 설정
```
