#!/usr/bin/env python3
"""크롤링 직접 테스트"""

import asyncio
from backend.services.crawlers.react import crawl as crawl_react, load_sitemap as react_sitemap
from backend.services.crawlers.tailwind import crawl as crawl_tailwind, load_sitemap as tailwind_sitemap

async def test_react():
    print("\n" + "="*70)
    print("📊 React 크롤링 테스트")
    print("="*70)
    
    # 1. Sitemap 로드
    print("\n1️⃣ Sitemap 로드 중...")
    urls = react_sitemap()
    print(f"   ✅ URL 수: {len(urls)}")
    if urls:
        print(f"   예시: {urls[0]}")
    
    # 2. 크롤링 실행
    print("\n2️⃣ 크롤링 실행 중...")
    docs, version = await crawl_react(outfile="data/react_docs.parquet")
    print(f"   ✅ 문서 수: {len(docs)}")
    print(f"   ✅ 버전: {version}")
    
    if docs:
        print(f"\n   📄 첫 번째 문서:")
        print(f"      ID: {docs[0].id}")
        print(f"      Content: {docs[0].page_content[:100]}...")
        print(f"      URL: {docs[0].metadata.get('url', 'N/A')}")
    
    return len(docs)

async def test_tailwind():
    print("\n" + "="*70)
    print("📊 Tailwind 크롤링 테스트")
    print("="*70)
    
    # 1. Sitemap 로드
    print("\n1️⃣ Sitemap 로드 중...")
    urls = tailwind_sitemap()
    print(f"   ✅ URL 수: {len(urls)}")
    if urls:
        print(f"   예시: {urls[0]}")
    
    # 2. 크롤링 실행
    print("\n2️⃣ 크롤링 실행 중...")
    docs, version = await crawl_tailwind(outfile="data/tailwind_docs.parquet")
    print(f"   ✅ 문서 수: {len(docs)}")
    print(f"   ✅ 버전: {version}")
    
    if docs:
        print(f"\n   📄 첫 번째 문서:")
        print(f"      ID: {docs[0].id}")
        print(f"      Content: {docs[0].page_content[:100]}...")
        print(f"      URL: {docs[0].metadata.get('url', 'N/A')}")
    
    return len(docs)

async def main():
    print("🚀 크롤링 테스트 시작\n")
    
    react_count = await test_react()
    tailwind_count = await test_tailwind()
    
    print("\n" + "="*70)
    print("📊 최종 결과")
    print("="*70)
    print(f"React 문서 수: {react_count}")
    print(f"Tailwind 문서 수: {tailwind_count}")
    
    if react_count == 0:
        print("\n⚠️ React 크롤링 실패!")
        print("   - Sitemap URL 확인 필요")
        print("   - 네트워크 연결 확인")
    
    if tailwind_count == 0:
        print("\n⚠️ Tailwind 크롤링 실패!")
        print("   - Sitemap URL 확인 필요")
        print("   - 네트워크 연결 확인")

if __name__ == "__main__":
    asyncio.run(main())
