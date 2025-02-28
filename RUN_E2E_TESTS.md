# Playwright E2E 테스트 실행 가이드

## 🎯 개요

Belcro 프로젝트의 전체 E2E 테스트를 Playwright로 실행합니다.

**테스트 범위**:
- ✅ 프론트엔드 UI
- ✅ 코드 생성 기능
- ✅ A2A Multi-Agent 시스템
- ✅ Live Preview
- ✅ API 엔드포인트

---

## 📋 사전 준비

### 1. 의존성 설치

```bash
# Playwright 설치
pip install playwright pytest-asyncio

# Playwright 브라우저 설치
playwright install chromium
```

### 2. 백엔드 서버 실행

```bash
# 프로젝트 루트에서 uvicorn으로 실행 (추천)
uvicorn backend.app:app --host 0.0.0.0 --port 8000 --reload
```

**또는**:

```bash
# Python 모듈로 실행
python -m uvicorn backend.app:app --host 0.0.0.0 --port 8000 --reload
```

**확인**:
- 서버가 `http://localhost:8000`에서 실행 중인지 확인
- 브라우저에서 `http://localhost:8000/health` 접속 → `{"status":"ok"}` 응답

---

## 🚀 테스트 실행

### Option 1: 모든 테스트 실행

```bash
pytest tests/test_e2e_playwright.py -v -s
```

**옵션**:
- `-v`: 상세 출력 (verbose)
- `-s`: print 출력 표시

### Option 2: 특정 테스트만 실행

```bash
# 기본 UI 테스트만
pytest tests/test_e2e_playwright.py::TestBasicUI -v -s

# 코드 생성 테스트만
pytest tests/test_e2e_playwright.py::TestCodeGeneration -v -s

# A2A 테스트만
pytest tests/test_e2e_playwright.py::TestA2AInterface -v -s

# Live Preview 테스트만
pytest tests/test_e2e_playwright.py::TestLivePreview -v -s

# API 테스트만
pytest tests/test_e2e_playwright.py::TestAPI -v -s
```

### Option 3: 브라우저 보이기 (디버그)

기본적으로 브라우저가 표시됩니다 (`headless=False`).

브라우저를 숨기려면:

```python
# test_e2e_playwright.py에서 수정
browser = await p.chromium.launch(headless=True, slow_mo=1000)
```

---

## 📊 테스트 목록

### 1. 기본 UI 테스트 (TestBasicUI)
```
✅ test_page_loads - 페이지 로딩 확인
✅ test_ui_elements_exist - UI 요소 존재 확인
```

### 2. 코드 생성 테스트 (TestCodeGeneration)
```
✅ test_simple_prompt - 간단한 프롬프트로 코드 생성
✅ test_complex_prompt - 복잡한 프롬프트로 코드 생성
```

### 3. A2A Multi-Agent 테스트 (TestA2AInterface)
```
✅ test_a2a_page_loads - A2A 페이지 로딩
✅ test_a2a_multi_agent - Multi-Agent 시스템 동작
```

### 4. Live Preview 테스트 (TestLivePreview)
```
✅ test_live_preview_button - Live Preview 버튼 동작
```

### 5. API 테스트 (TestAPI)
```
✅ test_health_endpoint - Health Check API
✅ test_a2a_health_endpoint - A2A Health Check
```

### 6. 스크린샷 테스트
```
✅ test_screenshot_capture - 페이지 스크린샷 캡처
```

---

## 📸 스크린샷

테스트 실행 후 스크린샷이 자동으로 저장됩니다:

```
tests/screenshots/
├── main_page.png       # 메인 페이지
└── a2a_page.png        # A2A 페이지
```

---

## 🔧 설정

### 타임아웃 조정

```python
# 기본 타임아웃 30초
await page.wait_for_selector(".result", timeout=30000)

# 복잡한 작업은 60초
await page.wait_for_selector(".agent-log", timeout=60000)
```

### 실행 속도 조정

```python
# 느리게 실행 (디버그용)
browser = await p.chromium.launch(headless=False, slow_mo=2000)

# 빠르게 실행
browser = await p.chromium.launch(headless=False, slow_mo=500)
```

---

## 🎬 전체 실행 워크플로우

### Step 1: 환경 설정

```bash
# 1. 의존성 설치
pip install playwright pytest-asyncio
playwright install chromium

# 2. 프로젝트 디렉토리로 이동
cd c:\Users\Dia\Belcro-next
```

### Step 2: 백엔드 시작

```bash
# 터미널 1 (프로젝트 루트에서)
uvicorn backend.app:app --host 0.0.0.0 --port 8000 --reload
```

**확인**: 
- 터미널에 `Uvicorn running on http://0.0.0.0:8000` 표시
- 브라우저에서 `http://localhost:8000/health` 접속 → `{"status":"ok"}` 응답

### Step 3: 테스트 실행

```bash
# 터미널 2
pytest tests/test_e2e_playwright.py -v -s
```

---

## 📋 예상 출력

```
tests/test_e2e_playwright.py::TestBasicUI::test_page_loads

✅ 테스트 1: 페이지 로딩
   페이지 타이틀: Belcro RAG System
PASSED

tests/test_e2e_playwright.py::TestBasicUI::test_ui_elements_exist

✅ 테스트 2: UI 요소 확인
   ✓ 텍스트 입력창 발견
   ✓ 버튼 5개 발견
PASSED

tests/test_e2e_playwright.py::TestCodeGeneration::test_simple_prompt

✅ 테스트 3: 간단한 코드 생성
   프롬프트 입력: 'Create a simple button'
   ✓ 생성 버튼 클릭
   ✓ 응답 수신 완료
PASSED

...

========== 10 passed in 120.45s ==========
```

---

## ⚠️ 문제 해결

### Q: `ModuleNotFoundError: No module named 'playwright'`

**해결**:
```bash
pip install playwright
playwright install chromium
```

### Q: `pytest: command not found`

**해결**:
```bash
pip install pytest pytest-asyncio
```

### Q: 서버 연결 실패 (`ERR_CONNECTION_REFUSED`)

**해결**:
```bash
# 1. 백엔드 서버 실행 (프로젝트 루트에서)
uvicorn backend.app:app --host 0.0.0.0 --port 8000 --reload

# 2. 서버 상태 확인
curl http://localhost:8000/health

# 또는 브라우저에서 접속
# http://localhost:8000/health
```

### Q: 테스트 타임아웃

**원인**: LLM 응답이 느리거나 서버 과부하

**해결**:
1. 타임아웃 증가:
   ```python
   await page.wait_for_selector(".result", timeout=60000)  # 60초
   ```

2. 서버 로그 확인:
   ```bash
   # backend/app.py 실행 로그 확인
   ```

### Q: 브라우저가 열리지 않음

**해결**:
```bash
# Playwright 브라우저 재설치
playwright install chromium --force
```

---

## 🎯 빠른 시작 (원 라이너)

```bash
# 전체 실행
playwright install chromium && python backend/app.py & sleep 5 && pytest tests/test_e2e_playwright.py -v -s
```

---

## ✅ 체크리스트

실행 전 확인:

- [ ] Python 3.8+ 설치
- [ ] `playwright` 및 `pytest-asyncio` 설치
- [ ] Chromium 브라우저 설치 (`playwright install chromium`)
- [ ] 백엔드 서버 실행 중 (`http://localhost:8000`)
- [ ] 환경변수 설정 (`.env` 파일)
- [ ] 필요한 API 키 설정 (Upstage, Pinecone 등)

---

## 📚 참고

- [Playwright 공식 문서](https://playwright.dev/python/)
- [pytest-asyncio 문서](https://pytest-asyncio.readthedocs.io/)
- [Belcro 프로젝트 README](../README.md)

---

**완료!** 🎉

이제 전체 E2E 테스트를 실행하여 Belcro 시스템의 모든 기능을 검증할 수 있습니다.
