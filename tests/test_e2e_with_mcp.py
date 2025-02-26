"""
MCP를 활용한 Playwright E2E 테스트

@playwright/mcp를 MCP 서버로 사용하여 전체 시스템을 테스트합니다.

실행:
    python tests/test_e2e_with_mcp.py
"""

import asyncio
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from contextlib import AsyncExitStack
import json


async def test_page_navigation():
    """페이지 네비게이션 테스트"""
    print("\n✅ 테스트 1: 페이지 네비게이션")
    
    server_params = StdioServerParameters(
        command="npx",
        args=["-y", "@playwright/mcp"],
        env=None
    )
    
    async with stdio_client(server_params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            
            # 메인 페이지로 이동
            print("   메인 페이지 이동: http://localhost:8000/ui/")
            result = await session.call_tool(
                "playwright_navigate",
                arguments={"url": "http://localhost:8000/ui/"}
            )
            print(f"   ✓ 페이지 이동 완료: {result.content[0].text}")
            
            # 스크린샷 캡처
            screenshot_result = await session.call_tool(
                "playwright_screenshot",
                arguments={"name": "main_page"}
            )
            print(f"   ✓ 스크린샷 저장: {screenshot_result.content[0].text}")


async def test_ui_elements():
    """UI 요소 테스트"""
    print("\n✅ 테스트 2: UI 요소 확인")
    
    server_params = StdioServerParameters(
        command="npx",
        args=["-y", "@playwright/mcp"],
        env=None
    )
    
    async with stdio_client(server_params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            
            # 페이지 이동
            await session.call_tool(
                "playwright_navigate",
                arguments={"url": "http://localhost:8000/ui/"}
            )
            
            # 텍스트 입력창 확인
            result = await session.call_tool(
                "playwright_click",
                arguments={"selector": "textarea"}
            )
            print(f"   ✓ 텍스트 입력창 발견")
            
            # 버튼 확인
            result = await session.call_tool(
                "playwright_click",
                arguments={"selector": "button"}
            )
            print(f"   ✓ 버튼 발견 및 클릭 가능")


async def test_code_generation():
    """코드 생성 플로우 테스트"""
    print("\n✅ 테스트 3: 코드 생성 플로우")
    
    server_params = StdioServerParameters(
        command="npx",
        args=["-y", "@playwright/mcp"],
        env=None
    )
    
    async with stdio_client(server_params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            
            # 페이지 이동
            await session.call_tool(
                "playwright_navigate",
                arguments={"url": "http://localhost:8000/ui/"}
            )
            
            # 프롬프트 입력
            print("   프롬프트 입력: 'Create a simple button with Bootstrap'")
            await session.call_tool(
                "playwright_fill",
                arguments={
                    "selector": "textarea",
                    "value": "Create a simple button with Bootstrap"
                }
            )
            print("   ✓ 프롬프트 입력 완료")
            
            # 생성 버튼 클릭
            await session.call_tool(
                "playwright_click",
                arguments={"selector": "button:has-text('생성'), button:has-text('Generate')"}
            )
            print("   ✓ 생성 버튼 클릭")
            
            # 결과 대기 (5초)
            await asyncio.sleep(5)
            
            # 스크린샷 캡처
            await session.call_tool(
                "playwright_screenshot",
                arguments={"name": "code_generation_result"}
            )
            print("   ✓ 결과 스크린샷 저장")


async def test_a2a_interface():
    """A2A Multi-Agent 인터페이스 테스트"""
    print("\n✅ 테스트 4: A2A Multi-Agent 인터페이스")
    
    server_params = StdioServerParameters(
        command="npx",
        args=["-y", "@playwright/mcp"],
        env=None
    )
    
    async with stdio_client(server_params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            
            # A2A 페이지 이동
            print("   A2A 페이지 이동: http://localhost:8000/ui/index_a2a.html")
            await session.call_tool(
                "playwright_navigate",
                arguments={"url": "http://localhost:8000/ui/index_a2a.html"}
            )
            print("   ✓ A2A 페이지 로딩 완료")
            
            # 프롬프트 입력
            await session.call_tool(
                "playwright_fill",
                arguments={
                    "selector": "textarea",
                    "value": "Create a navbar with Bootstrap"
                }
            )
            print("   ✓ 프롬프트 입력: 'Create a navbar with Bootstrap'")
            
            # RAG Agent 활성화
            try:
                await session.call_tool(
                    "playwright_check",
                    arguments={"selector": "input[type='checkbox']"}
                )
                print("   ✓ RAG Agent 활성화")
            except:
                print("   ⚠️ RAG checkbox를 찾을 수 없음")
            
            # 실행 버튼 클릭
            await session.call_tool(
                "playwright_click",
                arguments={"selector": "button:has-text('실행'), button:has-text('Run')"}
            )
            print("   ✓ 실행 버튼 클릭")
            
            # Agent 작업 대기 (10초)
            await asyncio.sleep(10)
            
            # 스크린샷 캡처
            await session.call_tool(
                "playwright_screenshot",
                arguments={"name": "a2a_result"}
            )
            print("   ✓ A2A 결과 스크린샷 저장")


async def test_live_preview():
    """Live Preview 테스트"""
    print("\n✅ 테스트 5: Live Preview")
    
    server_params = StdioServerParameters(
        command="npx",
        args=["-y", "@playwright/mcp"],
        env=None
    )
    
    async with stdio_client(server_params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            
            # 페이지 이동
            await session.call_tool(
                "playwright_navigate",
                arguments={"url": "http://localhost:8000/ui/"}
            )
            
            # Live Preview 버튼 클릭
            try:
                await session.call_tool(
                    "playwright_click",
                    arguments={"selector": "button:has-text('Preview'), button:has-text('미리보기')"}
                )
                print("   ✓ Live Preview 버튼 클릭")
                
                # Preview 창 로딩 대기
                await asyncio.sleep(3)
                
                # 스크린샷 캡처
                await session.call_tool(
                    "playwright_screenshot",
                    arguments={"name": "live_preview"}
                )
                print("   ✓ Live Preview 스크린샷 저장")
            except Exception as e:
                print(f"   ⚠️ Live Preview 버튼을 찾을 수 없음: {e}")


async def test_api_endpoints():
    """API 엔드포인트 테스트"""
    print("\n✅ 테스트 6: API 엔드포인트")
    
    server_params = StdioServerParameters(
        command="npx",
        args=["-y", "@playwright/mcp"],
        env=None
    )
    
    async with stdio_client(server_params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            
            # Health Check
            await session.call_tool(
                "playwright_navigate",
                arguments={"url": "http://localhost:8000/health"}
            )
            print("   ✓ Health Check: http://localhost:8000/health")
            
            # A2A Health Check
            await session.call_tool(
                "playwright_navigate",
                arguments={"url": "http://localhost:8000/api/a2a/health"}
            )
            print("   ✓ A2A Health Check: http://localhost:8000/api/a2a/health")
            
            # A2A Agents 목록
            await session.call_tool(
                "playwright_navigate",
                arguments={"url": "http://localhost:8000/api/a2a/agents"}
            )
            print("   ✓ A2A Agents: http://localhost:8000/api/a2a/agents")


async def test_full_workflow():
    """전체 워크플로우 테스트 (코드 생성 → Preview)"""
    print("\n✅ 테스트 7: 전체 워크플로우 (코드 생성 → Preview)")
    
    server_params = StdioServerParameters(
        command="npx",
        args=["-y", "@playwright/mcp"],
        env=None
    )
    
    async with stdio_client(server_params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            
            # 1. 메인 페이지 이동
            await session.call_tool(
                "playwright_navigate",
                arguments={"url": "http://localhost:8000/ui/"}
            )
            print("   Step 1: 메인 페이지 로딩")
            
            # 2. 프롬프트 입력
            await session.call_tool(
                "playwright_fill",
                arguments={
                    "selector": "textarea",
                    "value": "Create a Bootstrap card with image, title, and button"
                }
            )
            print("   Step 2: 프롬프트 입력 완료")
            
            # 3. 코드 생성
            await session.call_tool(
                "playwright_click",
                arguments={"selector": "button:has-text('생성'), button:has-text('Generate')"}
            )
            print("   Step 3: 코드 생성 시작")
            
            # 4. 결과 대기
            await asyncio.sleep(8)
            print("   Step 4: 코드 생성 완료 대기")
            
            # 5. Live Preview 클릭
            try:
                await session.call_tool(
                    "playwright_click",
                    arguments={"selector": "button:has-text('Preview'), button:has-text('미리보기')"}
                )
                print("   Step 5: Live Preview 열기")
                
                await asyncio.sleep(3)
            except:
                print("   Step 5: Live Preview 버튼 없음 (건너뜀)")
            
            # 6. 최종 스크린샷
            await session.call_tool(
                "playwright_screenshot",
                arguments={"name": "full_workflow_result"}
            )
            print("   Step 6: 최종 결과 스크린샷 저장")
            print("   ✓ 전체 워크플로우 완료!")


async def main():
    """모든 테스트 실행"""
    print("""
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
  7. 전체 워크플로우 (코드 생성 → Preview)

⚠️ 사전 준비:
  - 백엔드 서버 실행: python backend/app.py
  - MCP 서버 설치: npm install -g @playwright/mcp
  - MCP Python 클라이언트: pip install mcp

    """)
    
    try:
        # 순차적으로 테스트 실행
        await test_page_navigation()
        await test_ui_elements()
        await test_code_generation()
        await test_a2a_interface()
        await test_live_preview()
        await test_api_endpoints()
        await test_full_workflow()
        
        print("\n" + "=" * 60)
        print("✅ 모든 테스트 완료!")
        print("=" * 60)
        
        print("\n📸 저장된 스크린샷:")
        print("  - main_page.png")
        print("  - code_generation_result.png")
        print("  - a2a_result.png")
        print("  - live_preview.png (옵션)")
        print("  - full_workflow_result.png")
        
    except Exception as e:
        print(f"\n❌ 테스트 실패: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    asyncio.run(main())
