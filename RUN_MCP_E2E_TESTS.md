# MCP를 활용한 E2E 테스트 실행 가이드

## 🎯 개요

**MCP 프로토콜**을 사용하여 Playwright로 전체 시스템을 테스트합니다.

**특징**:
- ✅ `@playwright/mcp` MCP 서버 사용
- ✅ Python MCP Client에서 제어
- ✅ 프론트엔드 + 백엔드 통합 테스트
- ✅ A2A Multi-Agent 시스템 테스트

---

## 📋 사전 준비

### 1. MCP 서버 설치 (Node.js)

```bash
npm install -g @playwright/mcp
```

### 2. MCP Python 클라이언트 설치

```bash
pip install mcp
```

### 3. 백엔드 서버 실행

```bash
# 터미널 1 (프로젝트 루트에서)
uvicorn backend.app:app --host 0.0.0.0 --port 8000 --reload
```

**확인**: 
- 터미널에 `Uvicorn running on http://0.0.0.0:8000` 표시
- 브라우저에서 `http://localhost:8000/health` 접속 → `{"status":"ok"}`

---

## 🚀 테스트 실행

### 전체 테스트 실행

```bash
python tests/test_e2e_with_mcp.py
```

---

## 📊 테스트 목록

### 1. **페이지 네비게이션**
```
✅ 메인 페이지 이동
✅ 스크린샷 캡처
```

### 2. **UI 요소 확인**
```
✅ 텍스트 입력창 발견
✅ 버튼 발견 및 클릭 가능
```

### 3. **코드 생성 플로우**
```
✅ 프롬프트 입력
✅ 생성 버튼 클릭
✅ 결과 확인
```

### 4. **A2A Multi-Agent 인터페이스**
```
✅ A2A 페이지 로딩
✅ RAG Agent 활성화
✅ Multi-Agent 실행
```

### 5. **Live Preview**
```
✅ Preview 버튼 클릭
✅ Preview 창 확인
```

### 6. **API 엔드포인트**
```
✅ Health Check
✅ A2A Health Check
✅ A2A Agents 목록
```

### 7. **전체 워크플로우**
```
✅ 코드 생성 → Live Preview
✅ 전체 플로우 검증
```

---

## 📸 스크린샷

테스트 실행 후 자동으로 저장됩니다:

```
screenshots/
├── main_page.png                    # 메인 페이지
├── code_generation_result.png       # 코드 생성 결과
├── a2a_result.png                   # A2A Multi-Agent 결과
├── live_preview.png                 # Live Preview (옵션)
└── full_workflow_result.png         # 전체 워크플로우
```

---

## 🔄 MCP 프로토콜 동작 방식

```
Python Test Script (MCP Client)
    ↓ MCP Protocol (stdio)
@playwright/mcp (MCP Server - Node.js)
    ↓ Playwright API
Browser (Chromium)
    ↓ HTTP
Backend Server (FastAPI)
```

**특징**:
- Python에서 MCP 프로토콜로 Playwright 제어
- MCP 서버가 브라우저를 실제로 조작
- 표준 MCP 프로토콜 사용

---

## 🎬 전체 실행 워크플로우

### Step 1: 설치

```bash
# Node.js 의존성
npm install -g @playwright/mcp

# Python 의존성
pip install mcp
```

### Step 2: 백엔드 시작

```bash
# 터미널 1 (프로젝트 루트에서)
uvicorn backend.app:app --host 0.0.0.0 --port 8000 --reload
```

### Step 3: 테스트 실행

```bash
# 터미널 2
python tests/test_e2e_with_mcp.py
```

---

## 📋 예상 출력

```
╔════════════════════════════════════════════════════════════╗
║  MCP를 활용한 Playwright E2E 테스트                         ║
╚════════════════════════════════════════════════════════════╝

📦 MCP 서버: @playwright/mcp (npx)
🌐 테스트 대상: http://localhost:8000

테스트 항목:
  1. 페이지 네비게이션
  2. UI 요소 확인
  3. 코드 생성 플로우
  4. A2A Multi-Agent 인터페이스
  5. Live Preview
  6. API 엔드포인트
  7. 전체 워크플로우

✅ 테스트 1: 페이지 네비게이션
   메인 페이지 이동: http://localhost:8000/ui/
   ✓ 페이지 이동 완료
   ✓ 스크린샷 저장

✅ 테스트 2: UI 요소 확인
   ✓ 텍스트 입력창 발견
   ✓ 버튼 발견 및 클릭 가능

✅ 테스트 3: 코드 생성 플로우
   프롬프트 입력: 'Create a simple button with Bootstrap'
   ✓ 프롬프트 입력 완료
   ✓ 생성 버튼 클릭
   ✓ 결과 스크린샷 저장

✅ 테스트 4: A2A Multi-Agent 인터페이스
   A2A 페이지 이동: http://localhost:8000/ui/index_a2a.html
   ✓ A2A 페이지 로딩 완료
   ✓ 프롬프트 입력: 'Create a navbar with Bootstrap'
   ✓ RAG Agent 활성화
   ✓ 실행 버튼 클릭
   ✓ A2A 결과 스크린샷 저장

✅ 테스트 5: Live Preview
   ✓ Live Preview 버튼 클릭
   ✓ Live Preview 스크린샷 저장

✅ 테스트 6: API 엔드포인트
   ✓ Health Check: http://localhost:8000/health
   ✓ A2A Health Check: http://localhost:8000/api/a2a/health
   ✓ A2A Agents: http://localhost:8000/api/a2a/agents

✅ 테스트 7: 전체 워크플로우 (코드 생성 → Preview)
   Step 1: 메인 페이지 로딩
   Step 2: 프롬프트 입력 완료
   Step 3: 코드 생성 시작
   Step 4: 코드 생성 완료 대기
   Step 5: Live Preview 열기
   Step 6: 최종 결과 스크린샷 저장
   ✓ 전체 워크플로우 완료!

============================================================
✅ 모든 테스트 완료!
============================================================

📸 저장된 스크린샷:
  - main_page.png
  - code_generation_result.png
  - a2a_result.png
  - live_preview.png
  - full_workflow_result.png
```

---

## ⚠️ 문제 해결

### Q: `ModuleNotFoundError: No module named 'mcp'`

**해결**:
```bash
pip install mcp
```

### Q: `@playwright/mcp: command not found`

**해결**:
```bash
npm install -g @playwright/mcp

# 또는 npx 사용 (자동 설치)
npx -y @playwright/mcp
```

### Q: 서버 연결 실패

**해결**:
```bash
# 백엔드 서버 실행 확인
curl http://localhost:8000/health

# 또는
python backend/app.py
```

### Q: MCP 프로토콜 에러

**원인**: MCP 서버가 실행되지 않거나 stdio 통신 실패

**해결**:
1. `@playwright/mcp` 재설치:
   ```bash
   npm uninstall -g @playwright/mcp
   npm install -g @playwright/mcp
   ```

2. 환경변수 확인:
   ```bash
   which npx  # Unix
   where npx  # Windows
   ```

---

## 💡 MCP vs 일반 Playwright 비교

| 항목 | MCP 방식 | 일반 Playwright |
|------|---------|----------------|
| 설치 | `npm install -g @playwright/mcp` + `pip install mcp` | `pip install playwright` |
| 프로토콜 | MCP (Model Context Protocol) | 직접 호출 |
| 통신 | stdio (표준 입출력) | Python API |
| 구조 | Python → MCP → Node.js → Browser | Python → Browser |
| 복잡도 | 복잡 (MCP 레이어) | 간단 |
| 확장성 | 높음 (MCP 표준) | 중간 |
| 용도 | MCP 프로토콜 검증, Agent 통합 | 일반 E2E 테스트 |

**이 프로젝트는 MCP 방식을 사용합니다!** ✅

---

## 🎯 빠른 시작 (3줄)

```bash
# 1. 설치
npm install -g @playwright/mcp && pip install mcp

# 2. 백엔드 시작 (별도 터미널)
python backend/app.py

# 3. 테스트 실행
python tests/test_e2e_with_mcp.py
```

---

## 📚 참고

- [MCP 공식 문서](https://modelcontextprotocol.io/)
- [Playwright MCP 서버](https://github.com/microsoft/playwright-mcp)
- [Belcro 프로젝트 README](../README.md)

---

**완료!** 🎉

이제 MCP 프로토콜을 통한 전체 E2E 테스트를 실행할 수 있습니다!
