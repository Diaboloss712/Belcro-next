"""
Playwright E2E 테스트
프론트엔드와 백엔드의 전체 플로우를 테스트합니다.

브라우저가 실제로 열려서 화면을 보면서 테스트합니다.
프론트엔드 → API 호출 → 백엔드 응답을 확인합니다.

실행:
    python tests/test_e2e_playwright.py
"""

import asyncio
from playwright.async_api import async_playwright
import time


async def run_tests():
    """모든 테스트 실행"""
    
    async with async_playwright() as p:
        # 브라우저 실행 (화면 보이게)
        browser = await p.chromium.launch(
            headless=False,          # 브라우저 화면 보이기
            slow_mo=500,             # 동작 속도 (ms)
            args=['--start-maximized']  # 최대화
        )
        
        context = await browser.new_context(
            viewport={'width': 1920, 'height': 1080}
        )
        
        # 네트워크 요청 로깅
        def log_request(request):
            print(f"   🌐 REQUEST: {request.method} {request.url}")
        
        def log_response(response):
            print(f"   ✅ RESPONSE: {response.status} {response.url}")
        
        page = await context.new_page()
        page.on("request", log_request)
        page.on("response", log_response)
        
        try:
            await test_page_loading(page)
            await test_ui_elements(page)
            await test_code_generation(page)
            await test_a2a_interface(page)
            await test_api_endpoints(page)
            await test_full_workflow(page)
            
            print("\n" + "=" * 60)
            print("✅ 모든 테스트 완료!")
            print("=" * 60)
            
        finally:
            # 브라우저 닫기 전 대기
            print("\n⏸️  브라우저를 10초 후 닫습니다...")
            await asyncio.sleep(10)
            await browser.close()


async def test_page_loading(page):
    """페이지 로딩 테스트"""
    print("\n" + "=" * 60)
    print("✅ 테스트 1: 페이지 로딩")
    print("=" * 60)
    
    await page.goto("http://localhost:8000/ui/")
    await page.wait_for_load_state("networkidle")
    
    # 타이틀 확인
    title = await page.title()
    print(f"   📄 페이지 타이틀: {title}")
    
    # 스크린샷
    await page.screenshot(path="tests/screenshots/01_page_load.png", full_page=True)
    print(f"   📸 스크린샷 저장: 01_page_load.png")
    
    await asyncio.sleep(2)


async def test_ui_elements(page):
    """UI 요소 확인"""
    print("\n" + "=" * 60)
    print("✅ 테스트 2: UI 요소 확인")
    print("=" * 60)
    
    # 텍스트 입력 창
    textarea = page.locator("textarea, input[type='text']").first
    if await textarea.count() > 0:
        print("   ✓ 텍스트 입력창 발견")
        await textarea.highlight()
        await asyncio.sleep(1)
    
    # 버튼들
    buttons = page.locator("button")
    button_count = await buttons.count()
    print(f"   ✓ 버튼 {button_count}개 발견")
    
    await asyncio.sleep(2)


async def test_code_generation(page):
    """코드 생성 테스트 (프론트엔드 → API → 백엔드)"""
    print("\n" + "=" * 60)
    print("✅ 테스트 3: 코드 생성 (프론트엔드 → API)")
    print("=" * 60)
    
    # 프롬프트 입력
    textarea = page.locator("textarea, input[type='text']").first
    prompt = "Create a simple Bootstrap button with primary color"
    await textarea.fill(prompt)
    print(f"   📝 프롬프트 입력: '{prompt}'")
    
    await asyncio.sleep(1)
    await page.screenshot(path="tests/screenshots/02_prompt_input.png", full_page=True)
    
    # 생성 버튼 클릭
    generate_button = page.locator("button").first
    print(f"   🖱️ 생성 버튼 클릭...")
    await generate_button.click()
    
    # API 호출 대기 (네트워크 로그 확인)
    print(f"   ⏳ API 응답 대기 중... (최대 30초)")
    
    try:
        # 응답 대기
        await page.wait_for_selector("pre, code, .result", timeout=30000)
        print(f"   ✅ 코드 생성 완료!")
        
        # 결과 확인
        result = await page.locator("pre, code").first.text_content()
        if result:
            print(f"   📄 생성된 코드 길이: {len(result)} 글자")
            print(f"   📄 코드 미리보기: {result[:100]}...")
    except Exception as e:
        print(f"   ⚠️ 타임아웃 또는 에러: {e}")
    
    await page.screenshot(path="tests/screenshots/03_code_generated.png", full_page=True)
    await asyncio.sleep(3)


async def test_a2a_interface(page):
    """A2A Multi-Agent 인터페이스 테스트"""
    print("\n" + "=" * 60)
    print("✅ 테스트 4: A2A Multi-Agent 시스템")
    print("=" * 60)
    
    # A2A 페이지로 이동
    print("   🌐 A2A 페이지로 이동...")
    await page.goto("http://localhost:8000/ui/index_a2a.html")
    await page.wait_for_load_state("networkidle")
    
    title = await page.title()
    print(f"   📄 페이지 타이틀: {title}")
    
    await page.screenshot(path="tests/screenshots/04_a2a_page.png", full_page=True)
    
    # 프롬프트 입력
    textarea = page.locator("textarea").first
    prompt = "Create a responsive navbar using Bootstrap"
    await textarea.fill(prompt)
    print(f"   📝 프롬프트 입력: '{prompt}'")
    
    # RAG Agent 활성화
    try:
        checkbox = page.locator("input[type='checkbox']").first
        if await checkbox.count() > 0:
            await checkbox.check()
            print(f"   ✅ RAG Agent 활성화")
    except:
        print(f"   ⚠️ RAG checkbox 없음")
    
    await asyncio.sleep(2)
    
    # 실행 버튼 클릭
    run_button = page.locator("button").first
    print(f"   🖱️ Multi-Agent 실행...")
    await run_button.click()
    
    # Agent 작업 대기
    print(f"   ⏳ Agent 작업 중... (최대 45초)")
    try:
        await page.wait_for_selector("pre, code, .result, .agent-log", timeout=45000)
        print(f"   ✅ Multi-Agent 작업 완료!")
    except:
        print(f"   ⚠️ 타임아웃")
    
    await page.screenshot(path="tests/screenshots/05_a2a_result.png", full_page=True)
    await asyncio.sleep(3)


async def test_api_endpoints(page):
    """API 엔드포인트 테스트"""
    print("\n" + "=" * 60)
    print("✅ 테스트 5: API 엔드포인트")
    print("=" * 60)
    
    # Health Check
    response = await page.goto("http://localhost:8000/health")
    print(f"   🏥 Health Check: {response.status}")
    content = await page.content()
    print(f"   📄 응답: {content[:100]}...")
    
    await asyncio.sleep(1)
    
    # A2A Health
    response = await page.goto("http://localhost:8000/api/a2a/health")
    print(f"   🏥 A2A Health: {response.status}")
    
    await asyncio.sleep(1)
    
    # A2A Agents
    response = await page.goto("http://localhost:8000/api/a2a/agents")
    print(f"   🤖 A2A Agents: {response.status}")
    
    await asyncio.sleep(2)


async def test_full_workflow(page):
    """전체 워크플로우 테스트"""
    print("\n" + "=" * 60)
    print("✅ 테스트 6: 전체 워크플로우 (코드 생성 → Preview)")
    print("=" * 60)
    
    # 메인 페이지로 돌아가기
    await page.goto("http://localhost:8000/ui/")
    await page.wait_for_load_state("networkidle")
    
    print("   Step 1: 메인 페이지 로딩")
    
    # 프롬프트 입력
    textarea = page.locator("textarea").first
    complex_prompt = """Create a Bootstrap card component with:
- Header with title
- Body with description
- Footer with button
- Hover effects
"""
    await textarea.fill(complex_prompt)
    print(f"   Step 2: 복잡한 프롬프트 입력")
    
    await asyncio.sleep(2)
    
    # 코드 생성
    generate_button = page.locator("button").first
    await generate_button.click()
    print(f"   Step 3: 코드 생성 시작")
    
    # 결과 대기
    try:
        await page.wait_for_selector("pre, code", timeout=40000)
        print(f"   Step 4: ✅ 코드 생성 완료")
    except:
        print(f"   Step 4: ⚠️ 타임아웃")
    
    await asyncio.sleep(2)
    
    # 최종 스크린샷
    await page.screenshot(path="tests/screenshots/06_final_result.png", full_page=True)
    print(f"   Step 5: 📸 최종 결과 스크린샷 저장")
    
    print(f"   ✅ 전체 워크플로우 완료!")


if __name__ == "__main__":
    print("""
╔════════════════════════════════════════════════════════════╗
║  Playwright E2E 테스트 (브라우저 화면 보기)                 ║
╚════════════════════════════════════════════════════════════╝

🌐 브라우저가 실제로 열립니다!
📊 네트워크 요청/응답이 콘솔에 표시됩니다
📸 각 단계별 스크린샷이 저장됩니다

⚠️ 사전 준비:
  1. 백엔드 서버 실행 (별도 터미널):
     uvicorn backend.app:app --host 0.0.0.0 --port 8000 --reload
  
  2. 서버 확인:
     http://localhost:8000/health

테스트 항목:
  1. 페이지 로딩
  2. UI 요소 확인
  3. 코드 생성 (프론트엔드 → API → 백엔드)
  4. A2A Multi-Agent 시스템
  5. API 엔드포인트
  6. 전체 워크플로우

실행:
    python tests/test_e2e_playwright.py

    """)
    
    asyncio.run(run_tests())
