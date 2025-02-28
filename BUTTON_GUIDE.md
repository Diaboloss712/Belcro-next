# 🚀 Belcro UI 버튼 설명

## 📌 두 가지 코드 생성 방식

### 1️⃣ 코드 생성 (RAG) - 추천! ⭐

**버튼**: 🚀 코드 생성 (RAG)

**동작 방식**:
```
프롬프트 입력
    ↓
RAG (Retrieval Augmented Generation)
    ↓
Bootstrap/React/Tailwind 문서 검색
    ↓
GPT-4로 코드 생성
    ↓
결과 표시
```

**특징**:
- ✅ 빠르고 안정적
- ✅ Bootstrap/React/Tailwind 공식 문서 기반
- ✅ 참고 자료 표시
- ✅ 감지된 컴포넌트 표시

**사용 예시**:
```
프롬프트: "Create a responsive navbar with dropdown"
→ Bootstrap 문서 검색 → 네비바 코드 생성
```

---

### 2️⃣ 고급 생성 (LangGraph) - 실험적 🧪

**버튼**: 🧪 고급 생성 (LangGraph)

**동작 방식**:
```
프롬프트 입력
    ↓
LangGraph Multi-Step 워크플로우
    ↓
1단계: 쿼리 분석
2단계: 문서 검색
3단계: 코드 생성
4단계: 최적화
    ↓
결과 표시
```

**특징**:
- 🧪 **실험적 기능**
- ⚙️ Multi-Step 워크플로우
- 🎯 더 복잡한 쿼리에 적합
- ⚠️ 느릴 수 있음

**LLM 모델 선택**:
- **OpenAI (GPT-4)**: ✅ 작동
- **sLLM**: ❌ 미구현

**사용 예시**:
```
프롬프트: "Create a complete landing page with hero section, features, and footer"
→ LangGraph로 단계별 생성 → 복잡한 페이지 코드 생성
```

---

## 🎯 언제 어떤 버튼을 쓸까?

### 🚀 코드 생성 (RAG) 사용

- 단순한 컴포넌트 생성
- 빠른 프로토타이핑
- Bootstrap/React/Tailwind 표준 컴포넌트
- **대부분의 경우 이걸 쓰세요!**

**예시**:
- "Create a card with image and button"
- "Make a form with validation"
- "Build a responsive navbar"

---

### 🧪 고급 생성 (LangGraph) 사용

- 복잡한 레이아웃
- Multi-Step 워크플로우 필요
- 여러 컴포넌트 조합
- **실험적 기능 테스트**

**예시**:
- "Create a complete dashboard with sidebar, header, and charts"
- "Build a multi-step form wizard"
- "Make a full landing page"

---

## 🔧 설정

### 소스 선택

| 소스 | 설명 | 사용 |
|------|------|------|
| **Bootstrap** | Bootstrap 5.3 | 기본, 가장 안정적 |
| **Tailwind** | Tailwind CSS | 유틸리티 클래스 |
| **React** | React 컴포넌트 | JSX 코드 생성 |

### LLM 모델 (LangGraph 전용)

| 모델 | 상태 | 설명 |
|------|------|------|
| **OpenAI (GPT-4)** | ✅ 작동 | LangGraph에서 사용 |
| **sLLM** | ❌ 미구현 | 향후 지원 예정 |

---

## ⚠️ 주의사항

### LangGraph 버튼 에러

**증상**: "고급 생성" 버튼 클릭 시 에러

**원인**:
1. OpenAI API 키 없음
2. LangGraph 의존성 설치 안 됨
3. 서버 설정 문제

**해결**:
```bash
# 1. OpenAI API 키 설정
export OPENAI_API_KEY="sk-..."

# 2. 의존성 설치
pip install langgraph langchain-openai

# 3. 서버 재시작
uvicorn backend.app:app --reload
```

---

## 💡 팁

### 1. 빠른 프로토타이핑
```
"코드 생성 (RAG)" 버튼 사용
→ 빠르고 안정적
```

### 2. 복잡한 레이아웃
```
"고급 생성 (LangGraph)" 버튼 사용
→ Multi-Step으로 정교하게 생성
```

### 3. 참고 자료 확인
```
코드 생성 후 아래 "참고 문서" 섹션 확인
→ Bootstrap/React/Tailwind 공식 문서 링크
```

### 4. 감지된 컴포넌트 확인
```
코드 생성 후 "감지된 컴포넌트" 확인
→ navbar, card, button 등 자동 감지
```

---

## 🎉 결론

- **일반 사용**: 🚀 코드 생성 (RAG)
- **실험/테스트**: 🧪 고급 생성 (LangGraph)
- **sLLM**: ❌ 아직 지원 안 됨 (향후 추가 예정)
