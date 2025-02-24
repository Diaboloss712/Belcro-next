"""
LangGraph 기능 테스트 스크립트

이 스크립트는 LangGraph가 정상적으로 작동하는지 확인합니다.
- Bootstrap, Tailwind, React 각각 테스트
- 컴포넌트 감지 확인
- horizontal_options 확인
- 500 에러 체크
"""

import sys
from pathlib import Path

# 프로젝트 루트를 sys.path에 추가
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from backend.services.graph import build_graph

def test_langgraph(query: str, doc_version: str, framework: str):
    """LangGraph 단일 테스트"""
    print(f"\n{'='*80}")
    print(f"테스트: {framework}")
    print(f"Query: {query}")
    print(f"Doc Version: {doc_version}")
    print(f"{'='*80}\n")
    
    try:
        # 그래프 빌드
        graph = build_graph(provider="openai", doc_version=doc_version)
        print(f"✅ Graph built successfully")
        
        # 실행
        result = graph.invoke({"query": query})
        
        # 결과 검증
        print(f"\n{'─'*80}")
        print(f"📊 결과 검증:")
        print(f"{'─'*80}")
        
        code = result.get("code", "")
        lines = result.get("lines", [])
        components = result.get("selected_components", [])
        horizontal = result.get("horizontal_options", [])
        hierarchy = result.get("hierarchy_options", [])
        
        print(f"✅ Code: {len(code)} chars")
        print(f"   Preview: {code[:100]}...")
        print(f"✅ Lines: {len(lines)} items")
        print(f"✅ Selected Components: {len(components)} items")
        if components:
            print(f"   → {', '.join(components[:5])}")
        print(f"✅ Horizontal Options: {len(horizontal)} items")
        if horizontal:
            print(f"   → {', '.join(horizontal[:10])}")
        print(f"✅ Hierarchy Options: {len(hierarchy)} items")
        
        # 검증
        assert len(code) > 0, "❌ Code is empty!"
        assert len(lines) > 0, "❌ Lines is empty!"
        assert len(components) > 0, "❌ Selected components is empty!"
        
        # Framework별 검증
        if framework == "Tailwind":
            # Tailwind 클래스 확인
            tailwind_classes = ["bg-", "text-", "p-", "m-", "flex", "grid", "rounded"]
            found_tailwind = any(cls in code for cls in tailwind_classes)
            if found_tailwind:
                print(f"✅ Tailwind classes detected in code")
            else:
                print(f"⚠️  WARNING: No Tailwind classes detected!")
                
        elif framework == "React":
            # React JSX 확인
            react_patterns = ["useState", "useEffect", "const", "function", "=>"]
            found_react = any(pattern in code for pattern in react_patterns)
            if found_react:
                print(f"✅ React patterns detected in code")
            else:
                print(f"⚠️  WARNING: No React patterns detected!")
                
        elif framework == "Bootstrap":
            # Bootstrap 클래스 확인
            bootstrap_classes = ["btn", "card", "container", "row", "col"]
            found_bootstrap = any(cls in code for cls in bootstrap_classes)
            if found_bootstrap:
                print(f"✅ Bootstrap classes detected in code")
            else:
                print(f"⚠️  WARNING: No Bootstrap classes detected!")
        
        print(f"\n{'='*80}")
        print(f"✅ {framework} 테스트 성공!")
        print(f"{'='*80}\n")
        
        return True
        
    except Exception as e:
        print(f"\n{'='*80}")
        print(f"❌ {framework} 테스트 실패!")
        print(f"{'='*80}")
        print(f"Error: {e}")
        import traceback
        traceback.print_exc()
        print(f"{'='*80}\n")
        return False


def main():
    """모든 테스트 실행"""
    print("\n" + "="*80)
    print("🧪 LangGraph 테스트 시작")
    print("="*80)
    
    tests = [
        {
            "query": "학생증처럼 네모난 카드에 왼쪽에 작은 이미지, 우하단에 OK 붉은색 버튼",
            "doc_version": "tailwind-latest",
            "framework": "Tailwind"
        },
        {
            "query": "useState를 사용한 카운터 컴포넌트",
            "doc_version": "react-current",
            "framework": "React"
        },
        {
            "query": "navbar with dropdown menu",
            "doc_version": "bootstrap5.3",
            "framework": "Bootstrap"
        },
    ]
    
    results = []
    for test in tests:
        success = test_langgraph(
            query=test["query"],
            doc_version=test["doc_version"],
            framework=test["framework"]
        )
        results.append({
            "framework": test["framework"],
            "success": success
        })
    
    # 최종 결과
    print("\n" + "="*80)
    print("📊 최종 결과:")
    print("="*80)
    
    for r in results:
        status = "✅ 성공" if r["success"] else "❌ 실패"
        print(f"{r['framework']:12} : {status}")
    
    success_count = sum(1 for r in results if r["success"])
    total_count = len(results)
    
    print(f"\n총 {total_count}개 테스트 중 {success_count}개 성공")
    
    if success_count == total_count:
        print("\n🎉 모든 테스트 통과!")
        print("="*80)
        return 0
    else:
        print("\n⚠️  일부 테스트 실패")
        print("="*80)
        return 1


if __name__ == "__main__":
    sys.exit(main())
