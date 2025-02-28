# 🚀 빠른 테스트 가이드

## 📌 2분 안에 실행하기

### 1️⃣ PyArrow 벤치마크 (메모리/속도 테스트)

```bash
# 한 줄 실행
python tests/test_pyarrow_benchmark.py
```

**예상 결과**:
```
📈 개선율:
  • 로딩 시간 단축: 84.0% ✅
  • 메모리 절감: 60.0% ✅
  • 프리티어(1GB) 적합: ✅
```

---

### 2️⃣ E2E 테스트 (브라우저 자동화)

```bash
# 터미널 1: 서버 실행
uvicorn backend.app:app --host 0.0.0.0 --port 8000 --reload

# 터미널 2: 테스트 실행
python tests/test_e2e_playwright.py
```

**브라우저가 열리면서 자동으로 테스트!** 🎉

---

## 🔧 설치 (최초 1회)

```bash
# PyArrow 벤치마크용
pip install pyarrow pandas

# E2E 테스트용
pip install playwright
playwright install chromium
```

---

## ❓ 문제 발생 시

### `/ui` 경로 없음
→ **서버 실행 안 됨**
→ `uvicorn backend.app:app --host 0.0.0.0 --port 8000 --reload`

### `No module named 'playwright'`
→ **Playwright 설치 안 됨**
→ `pip install playwright && playwright install chromium`

### `Parquet file not found`
→ **데이터 크롤링 안 됨**
→ `python -m backend.services.crawlers.bootstrap`

---

## 📊 전체 테스트 목록

| 테스트 | 명령어 | 설명 |
|--------|--------|------|
| **PyArrow 벤치마크** | `python tests/test_pyarrow_benchmark.py` | 메모리/속도 84%/60% 개선 검증 |
| **E2E (브라우저)** | `python tests/test_e2e_playwright.py` | 화면 보면서 테스트 |
| **E2E (MCP)** | `python tests/test_e2e_with_mcp.py` | 헤드리스 테스트 |
| **성능 벤치마크** | `python -m backend.benchmark.benchmark_current` | RAG 시스템 전체 성능 |

---

## 🎯 체크리스트

- [ ] 서버 실행 (`uvicorn backend.app:app`)
- [ ] Health Check (`http://localhost:8000/health`)
- [ ] UI 확인 (`http://localhost:8000/ui/`)
- [ ] PyArrow 벤치마크 실행
- [ ] E2E 테스트 실행

**모두 완료하면 끝!** ✅

---

## 📝 상세 가이드

- **PyArrow 벤치마크**: `PYARROW_BENCHMARK_GUIDE.md`
- **E2E 문제 해결**: `E2E_TEST_TROUBLESHOOTING.md`
- **E2E 실행 방법**: `RUN_E2E_TESTS.md`
- **MCP 실행 방법**: `RUN_MCP_E2E_TESTS.md`
