# E2E 테스트 문제 해결 가이드

## ❌ 흔한 문제들

### 문제 1: `/ui` 경로가 없다고 나옴

```
ERROR: Failed to load http://localhost:8000/ui/
ERR_CONNECTION_REFUSED or 404 Not Found
```

#### 원인
**서버가 실행 중이지 않음**

#### ✅ 해결 방법

```bash
# 터미널 1: 서버 실행 (이거 먼저!)
uvicorn backend.app:app --host 0.0.0.0 --port 8000 --reload
```

**확인**:
- 터미널에 `Uvicorn running on http://0.0.0.0:8000` 표시되어야 함
- 브라우저에서 `http://localhost:8000/health` 접속 → `{"status":"ok"}`

---

### 문제 2: 테스트 2, 3이 안 됨

```
Traceback (most recent call last):
  File "tests/test_e2e_playwright.py", line 13, in <module>
    from playwright.async_api import async_playwright
ModuleNotFoundError: No module named 'playwright'
```

#### 원인
**Playwright가 설치 안 됨**

#### ✅ 해결 방법

```bash
# Playwright 설치
pip install playwright

# 브라우저 설치 (중요!)
playwright install chromium
```

---

### 문제 3: 서버는 켜졌는데 바로 꺼짐

```bash
INFO:     Application startup complete.
INFO:     Shutting down                    ← 바로 꺼짐!
INFO:     Application shutdown complete.
```

#### 원인
**서버를 포그라운드로 실행해야 함** (백그라운드가 아님)

#### ✅ 해결 방법

**터미널 2개 사용**:

```bash
# 터미널 1: 서버 (계속 실행 상태로 둠!)
uvicorn backend.app:app --host 0.0.0.0 --port 8000 --reload

# 터미널 2: 테스트 실행
python tests/test_e2e_playwright.py
```

**❌ 잘못된 방법**:
```bash
# 이렇게 하면 서버가 백그라운드로 가서 바로 꺼짐
uvicorn backend.app:app --host 0.0.0.0 --port 8000 &
```

---

## 🚀 올바른 실행 순서

### Step 1: 가상환경 활성화 (선택)

```bash
# Windows
.venv\Scripts\activate

# Linux/Mac
source .venv/bin/activate
```

### Step 2: 서버 실행 (터미널 1)

```bash
cd c:\Users\Dia\Belcro-next

# 서버 실행 (이 터미널은 계속 열어둠!)
uvicorn backend.app:app --host 0.0.0.0 --port 8000 --reload
```

**예상 출력**:
```
INFO:     Uvicorn running on http://0.0.0.0:8000 (Press CTRL+C to quit)
INFO:     Started reloader process [12345] using WatchFiles
INFO:     Started server process [67890]
INFO:     Waiting for application startup.
[app] DOC_VERSION: 5.3
[update] Bootstrap up-to-date: 5.3
[update] React up-to-date
[update] Tailwind up-to-date
INFO:     Application startup complete.
```

**이 상태로 계속 실행 중이어야 함!**

### Step 3: 서버 확인

**새 터미널 또는 브라우저**:
```bash
curl http://localhost:8000/health
```

또는 브라우저에서:
```
http://localhost:8000/health
```

**예상 응답**:
```json
{"status":"ok"}
```

### Step 4: UI 확인

브라우저에서:
```
http://localhost:8000/ui/
```

**화면이 보여야 함!**

### Step 5: 테스트 실행 (터미널 2)

```bash
cd c:\Users\Dia\Belcro-next

# Playwright 테스트 (브라우저 열림!)
python tests/test_e2e_playwright.py
```

---

## 🔍 디버깅 체크리스트

### ✅ 서버 상태 확인

```bash
# Health Check
curl http://localhost:8000/health

# UI 페이지 확인
curl http://localhost:8000/ui/

# A2A 페이지 확인
curl http://localhost:8000/ui/index_a2a.html
```

### ✅ 의존성 확인

```bash
# Playwright 설치 확인
python -c "import playwright; print(playwright.__version__)"

# Chromium 설치 확인
playwright install --dry-run chromium
```

### ✅ 포트 충돌 확인

```bash
# Windows
netstat -ano | findstr :8000

# Linux/Mac
lsof -i :8000
```

---

## 📝 테스트 종류별 차이

### 1. **일반 Playwright** (추천!)

```bash
python tests/test_e2e_playwright.py
```

**특징**:
- ✅ **브라우저 화면 보임** 👀
- ✅ 네트워크 요청/응답 로그 표시
- ✅ 디버깅 쉬움
- ✅ 설치 간단

**필요한 것**:
```bash
pip install playwright
playwright install chromium
```

---

### 2. **MCP 방식**

```bash
python tests/test_e2e_with_mcp.py
```

**특징**:
- ✅ MCP 프로토콜 사용
- ❌ 브라우저 안 보임 (헤드리스)
- ❌ 디버깅 어려움
- ❌ 설치 복잡

**필요한 것**:
```bash
npm install -g @playwright/mcp
pip install mcp
```

---

## 🎯 추천 워크플로우

### 개발 중 (디버깅)

```bash
# 브라우저 보면서 테스트
python tests/test_e2e_playwright.py
```

### CI/CD (자동화)

```bash
# 헤드리스 모드
python tests/test_e2e_with_mcp.py
```

---

## ⚠️ 자주 하는 실수

### ❌ 실수 1: 서버 안 켜고 테스트

```bash
# 잘못된 순서
python tests/test_e2e_playwright.py  # ← 서버 없으면 실패!
```

**올바른 순서**:
```bash
# 1. 서버 먼저
uvicorn backend.app:app --host 0.0.0.0 --port 8000 --reload

# 2. 테스트 실행 (새 터미널)
python tests/test_e2e_playwright.py
```

---

### ❌ 실수 2: Python으로 app.py 직접 실행

```bash
# 잘못됨!
python backend/app.py

# 에러: ModuleNotFoundError: No module named 'backend'
```

**올바른 방법**:
```bash
uvicorn backend.app:app --host 0.0.0.0 --port 8000 --reload
```

---

### ❌ 실수 3: Playwright 설치했는데 브라우저 설치 안 함

```bash
pip install playwright  # ← 이것만 하면 안 됨!
```

**올바른 방법**:
```bash
pip install playwright
playwright install chromium  # ← 브라우저 설치 필수!
```

---

## 💡 빠른 해결 명령어

### 전체 리셋

```bash
# 1. 서버 종료 (Ctrl+C)

# 2. 의존성 재설치
pip install playwright
playwright install chromium

# 3. 서버 재시작
uvicorn backend.app:app --host 0.0.0.0 --port 8000 --reload

# 4. 테스트 실행 (새 터미널)
python tests/test_e2e_playwright.py
```

---

## 🎉 성공 확인

### 터미널 1 (서버)
```
INFO:     Uvicorn running on http://0.0.0.0:8000 (Press CTRL+C to quit)
INFO:     Application startup complete.
```

### 터미널 2 (테스트)
```
✅ 테스트 1: 페이지 로딩
✅ 테스트 2: UI 요소 확인
✅ 테스트 3: 코드 생성 (프론트엔드 → API)
✅ 테스트 4: A2A Multi-Agent 시스템
✅ 테스트 5: API 엔드포인트
✅ 테스트 6: 전체 워크플로우

브라우저를 10초 후 닫습니다...
```

### 브라우저
- 🌐 Chrome이 자동으로 열림
- 📄 페이지가 로딩됨
- 🖱️ 자동으로 버튼 클릭
- 📸 스크린샷 저장

**이 상태가 정상입니다!** ✅
