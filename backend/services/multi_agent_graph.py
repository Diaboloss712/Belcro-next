"""
Multi-Agent Graph 구성

LangGraph를 사용하여 여러 Agent들이 협업하는 워크플로우를 정의합니다.
"""

from typing import Dict, Any, Literal
from langgraph.graph import StateGraph, START, END

from .agents import (
    AgentState,
    RAGAgent,
    Context7Agent,
    CodeGeneratorAgent,
    SupervisorAgent
)


def build_multi_agent_graph(
    doc_version: str = "bootstrap5.3",
    enable_context7: bool = False,
    repo_path: str | None = None,
    context7_use_llm: bool = True,
    rag_use_llm: bool = True
):
    """
    Multi-Agent 협업 그래프 구성
    
    워크플로우:
    1. START → Supervisor
    2. Supervisor가 다음 Agent 결정:
       - RAG Agent: 문서 검색 (지능형: 프레임워크 자동 감지)
       - Context7 Agent: 코드베이스 검색 (선택적, 지능형)
       - Code Agent: 코드 생성
       - END: 작업 완료
    3. 각 Agent 실행 후 다시 Supervisor로 돌아감
    4. Supervisor가 END를 선택할 때까지 반복
    
    Args:
        doc_version: RAG에서 검색할 문서 버전 (기본값, LLM이 없을 때만 사용)
        enable_context7: Context7 Agent 사용 여부
        repo_path: Context7에서 검색할 코드베이스 경로
        context7_use_llm: Context7 Agent가 LLM을 사용할지 여부 (기본: True)
        rag_use_llm: RAG Agent가 LLM을 사용할지 여부 (기본: True)
        
    Returns:
        컴파일된 LangGraph
    """
    
    # Agent 인스턴스 생성
    rag_agent = RAGAgent(
        doc_version=doc_version,
        use_llm=rag_use_llm  # 지능형 RAG Agent
    )
    context7_agent = Context7Agent(
        repo_path=repo_path,
        enabled=enable_context7,
        use_llm=context7_use_llm  # 지능형 Context7 Agent
    )
    code_agent = CodeGeneratorAgent()
    supervisor = SupervisorAgent()
    
    # StateGraph 정의
    graph = StateGraph(AgentState)
    
    # Node 추가
    graph.add_node("supervisor", supervisor)
    graph.add_node("rag_agent", rag_agent)
    graph.add_node("context7_agent", context7_agent)
    graph.add_node("code_agent", code_agent)
    
    # 시작점: Supervisor
    graph.add_edge(START, "supervisor")
    
    # Supervisor의 라우팅 로직
    def route_from_supervisor(
        state: AgentState
    ) -> Literal["rag_agent", "context7_agent", "code_agent", "__end__"]:
        """Supervisor가 결정한 다음 Agent로 라우팅"""
        next_agent = state.get("next_agent", "end")
        
        if next_agent == "rag":
            return "rag_agent"
        elif next_agent == "context7":
            return "context7_agent"
        elif next_agent == "code":
            return "code_agent"
        else:  # "end"
            return "__end__"
    
    # Conditional edges: Supervisor → 다음 Agent
    graph.add_conditional_edges(
        "supervisor",
        route_from_supervisor,
        {
            "rag_agent": "rag_agent",
            "context7_agent": "context7_agent",
            "code_agent": "code_agent",
            "__end__": END
        }
    )
    
    # 각 Agent 실행 후 다시 Supervisor로
    graph.add_edge("rag_agent", "supervisor")
    graph.add_edge("context7_agent", "supervisor")
    graph.add_edge("code_agent", "supervisor")
    
    # 컴파일
    compiled_graph = graph.compile()
    
    return compiled_graph


async def run_multi_agent(
    query: str,
    doc_version: str = "bootstrap5.3",
    enable_context7: bool = False,
    repo_path: str | None = None
) -> Dict[str, Any]:
    """
    Multi-Agent 시스템 실행
    
    Args:
        query: 사용자 쿼리
        doc_version: 문서 버전
        enable_context7: Context7 사용 여부
        repo_path: 코드베이스 경로
        
    Returns:
        실행 결과 (generated_code, messages, etc.)
    """
    graph = build_multi_agent_graph(
        doc_version=doc_version,
        enable_context7=enable_context7,
        repo_path=repo_path
    )
    
    # 초기 상태
    initial_state: AgentState = {
        "query": query,
        "messages": [],
        "rag_docs": None,
        "codebase_context": None,
        "generated_code": None,
        "next_agent": None,
        "error": None
    }
    
    # 그래프 실행 (config에 recursion_limit 설정)
    config = {"recursion_limit": 50}
    final_state = await graph.ainvoke(initial_state, config=config)
    
    return final_state


def visualize_graph(output_path: str = "multi_agent_graph.png"):
    """
    그래프 구조를 시각화 (디버깅용)
    
    Args:
        output_path: 저장할 이미지 경로
    """
    try:
        from langchain_core.runnables.graph import MermaidDrawMethod
        
        graph = build_multi_agent_graph()
        
        # Mermaid 다이어그램 생성
        mermaid_png = graph.get_graph().draw_mermaid_png(
            draw_method=MermaidDrawMethod.API
        )
        
        with open(output_path, "wb") as f:
            f.write(mermaid_png)
        
        print(f"Graph visualization saved to {output_path}")
    
    except ImportError:
        print("Install pygraphviz to visualize the graph")
    except Exception as e:
        print(f"Failed to visualize graph: {e}")


if __name__ == "__main__":
    # 그래프 시각화 테스트
    visualize_graph()
    
    # 실행 테스트
    import asyncio
    
    async def test():
        result = await run_multi_agent(
            query="부트스트랩으로 네비게이션 바 만들어줘",
            enable_context7=False
        )
        
        print("\n=== 실행 결과 ===")
        print(f"생성된 코드 길이: {len(result.get('generated_code', ''))}")
        print(f"\n메시지 히스토리:")
        for msg in result.get("messages", []):
            print(f"  - [{msg['agent']}] {msg['action']}: {msg['content']}")
        
        if result.get("error"):
            print(f"\n에러: {result['error']}")
    
    asyncio.run(test())
