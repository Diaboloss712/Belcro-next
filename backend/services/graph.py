from __future__ import annotations

from typing import Dict, Any, List
from dataclasses import dataclass

from langgraph.graph import StateGraph, START, END
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser
from langchain_openai import ChatOpenAI

from backend.core import config as CFG
from .llm import get_retriever, extract_html_from_llm_output
from .parsers import parse_code_with_lines
from .agents.context7_agent import Context7Agent


@dataclass
class GraphState:
    query: str
    summary: str | None = None
    docs: list | None = None
    html: str | None = None
    lines: list | None = None
    meta: dict | None = None
    doc_version: str | None = None
    context7_result: Dict[str, Any] | None = None


def _summarize_node(state: Dict[str, Any]) -> Dict[str, Any]:
    q = state.get("query", "") if isinstance(state, dict) else getattr(state, "query", "")
    doc_version = state.get("doc_version", "5.3") if isinstance(state, dict) else getattr(state, "doc_version", "5.3")
    
    from .llm import _get_qsum_prompt
    
    prompt = ChatPromptTemplate.from_messages([
        ("system", _get_qsum_prompt(doc_version)),
        ("user", "{q}")
    ])
    llm = ChatOpenAI(api_key=CFG.OPENAI_API_KEY, model=CFG.OPENAI_CHAT_MODEL)
    parser = StrOutputParser()
    summary = (prompt | llm | parser).invoke({"q": q}).strip()
    
    if isinstance(state, dict):
        return {**state, "summary": summary}
    else:
        # dataclass인 경우
        return {"query": q, "summary": summary}


def _retrieve_node(state: Dict[str, Any], *, doc_version: str) -> Dict[str, Any]:
    if isinstance(state, dict):
        summary = state.get("summary", "") or state.get("query", "")
    else:
        summary = getattr(state, "summary", "") or getattr(state, "query", "")
    
    retriever = get_retriever(summary, doc_version)
    docs = list(retriever.invoke(summary, k=6))
    
    if isinstance(state, dict):
        return {**state, "docs": docs, "doc_version": doc_version}
    else:
        return {"query": getattr(state, "query", ""), "summary": summary, "docs": docs, "doc_version": doc_version}


async def _context7_node(state: Dict[str, Any]) -> Dict[str, Any]:
    """Context7 에이전트를 실행하여 코드베이스 검색"""
    q = state.get("query", "") if isinstance(state, dict) else getattr(state, "query", "")
    docs = state.get("docs", []) if isinstance(state, dict) else getattr(state, "docs", [])
    
    # AgentState 구성
    agent_state = {
        "query": q,
        "rag_docs": docs,
        "messages": []
    }
    
    # Context7 Agent 실행
    agent = Context7Agent(enabled=True, use_llm=True)
    result_state = await agent.execute(agent_state)
    context7_data = result_state.get("codebase_context", {})
    
    print(f"[LangGraph Context7] Tool: {context7_data.get('tool')}, Matches: {len(context7_data.get('matches', []))}")
    
    if isinstance(state, dict):
        return {**state, "context7_result": context7_data}
    else:
        # dataclass인 경우 필요한 필드만 반환 (LangGraph가 merge 처리)
        return {"context7_result": context7_data}


def _synthesize_node(state: Dict[str, Any]) -> Dict[str, Any]:
    if isinstance(state, dict):
        docs = state.get("docs", [])
        summary = state.get("summary", "") or state.get("query", "")
        query = state.get("query", "")
        doc_version = state.get("doc_version", "5.3")
    else:
        docs = getattr(state, "docs", [])
        summary = getattr(state, "summary", "") or getattr(state, "query", "")
        query = getattr(state, "query", "")
        doc_version = getattr(state, "doc_version", "5.3")
    
    print(f"[LangGraph synthesize] Processing {len(docs)} docs with doc_version={doc_version}")
    
    # 간단한 컴포넌트/클래스 추출 (llm.chat과 동일 구조 유지)
    from .llm import safe_list, _get_system_prompt
    components: set[str] = set()
    structures: set[str] = set()
    for d in docs:
        md = getattr(d, "metadata", {}) or {}
        slug = md.get("slug")
        if isinstance(slug, str):
            components.add(slug)
        for s in safe_list(md.get("structure", [])):
            if isinstance(s, str):
                structures.add(s)

    print(f"[LangGraph synthesize] Found components: {components}")
    print(f"[LangGraph synthesize] Found structures: {len(structures)} items")

    horizontal = []
    for d in docs:
        md = getattr(d, "metadata", {}) or {}
        for h in safe_list(md.get("horizontal_groups", [])):
            if isinstance(h, str):
                horizontal.append(h)

    # doc_version에 따라 동적 시스템 프롬프트 사용
    system_prompt = _get_system_prompt(doc_version)
    print(f"[LangGraph synthesize] Using prompt for: {doc_version}")
    
    # Context7 결과 반영
    c7_res = state.get("context7_result") if isinstance(state, dict) else getattr(state, "context7_result", None)
    c7_summary = "No code matches found."
    if c7_res and c7_res.get("matches"):
        matches = c7_res["matches"]
        c7_summary = f"Found {len(matches)} relevant code snippets in codebase:\n"
        for i, m in enumerate(matches[:3]):
            c7_summary += f"{i+1}. {m.get('file', 'unknown')}: {m.get('content', '')[:100]}...\n"
            
    print(f"[LangGraph synthesize] Context7 summary: {c7_summary}")

    prompt = ChatPromptTemplate.from_messages([
        ("system", system_prompt),
        ("user", "요약: {summary}\n컴포넌트: {comps}\n가용 클래스: {structs}\n수평 클래스: {horizontal}\n\n[Context7 심화 검색 결과]\n{c7_summary}")
    ])
    llm = ChatOpenAI(api_key=CFG.OPENAI_API_KEY, model=CFG.OPENAI_CHAT_MODEL)
    parser = StrOutputParser()
    raw = (prompt | llm | parser).invoke({
        "summary": summary,
        "comps": list(components),
        "structs": list(structures),
        "horizontal": horizontal,
        "c7_summary": c7_summary
    })
    html = extract_html_from_llm_output(raw)
    print(f"[LangGraph synthesize] Generated HTML: {len(html)} chars")
    
    # 수평 클래스 테이블 생성
    from .llm import build_class_tables_from_docs
    h_table, hier_table = build_class_tables_from_docs(docs)
    print(f"[LangGraph synthesize] h_table keys: {list(h_table.keys())}")
    
    lines_data = parse_code_with_lines(html, h_table, list(components))
    print(f"[LangGraph synthesize] Parsed {len(lines_data)} lines")
    
    # horizontal_options 계산
    horizontal_options = sorted({h for v in h_table.values() for h in v})
    hierarchy_options = sorted({h for v in hier_table.values() for h in v})
    print(f"[LangGraph synthesize] horizontal_options: {len(horizontal_options)} items")
    print(f"[LangGraph synthesize] hierarchy_options: {len(hierarchy_options)} items")
    
    meta = {
        "selected_components": list(components),
        "horizontal_options": horizontal_options,
        "hierarchy_options": hierarchy_options,
    }
    
    if isinstance(state, dict):
        return {**state, "html": html, "lines": lines_data, "meta": meta}
    else:
        return {
            "query": query,
            "summary": summary,
            "docs": docs,
            "html": html,
            "lines": lines_data,
            "meta": meta
        }


def build_graph(*, provider: str = "openai", doc_version: str = "5.3"):
    # provider는 향후 sLLM 분기를 위해 보존
    sg = StateGraph(GraphState)

    def retrieve(state: Dict[str, Any]):
        return _retrieve_node(state, doc_version=doc_version)
    
    async def context7(state: Dict[str, Any]):
        return await _context7_node(state)

    def synthesize(state: Dict[str, Any]):
        return _synthesize_node(state)

    # summarize 노드 제거
    sg.add_node("retrieve", retrieve)
    sg.add_node("context7", context7)
    sg.add_node("synthesize", synthesize)

    # Start -> Retrieve로 바로 연결
    sg.add_edge(START, "retrieve")
    sg.add_edge("retrieve", "context7")
    sg.add_edge("context7", "synthesize")
    sg.add_edge("synthesize", END)

    graph = sg.compile()

    class Runner:
        async def invoke(self, inputs: Dict[str, Any]):
            print(f"[LangGraph Runner] Starting with query: {inputs.get('query', '')[:50]}...")
            st: Dict[str, Any] = {"query": inputs.get("query", "")}
            
            try:
                out = await graph.ainvoke(st)
                print(f"[LangGraph Runner] Graph execution complete")
                print(f"[LangGraph Runner] Output keys: {list(out.keys())}")
                
                meta = out.get("meta", {})
                print(f"[LangGraph Runner] Meta keys: {list(meta.keys())}")
                
                result = {
                    "code": out.get("html", ""),
                    "lines": [line.dict() if hasattr(line, "dict") else line for line in out.get("lines", [])],
                    "selected_components": meta.get("selected_components", []),
                    "horizontal_options": meta.get("horizontal_options", []),
                    "hierarchy_options": meta.get("hierarchy_options", []),
                }
                
                print(f"[LangGraph Runner] Returning: code={len(result['code'])} chars, "
                      f"lines={len(result['lines'])}, components={len(result['selected_components'])}, "
                      f"horizontal={len(result['horizontal_options'])}")
                
                return result
                
            except Exception as e:
                print(f"[LangGraph Runner] ERROR: {e}")
                import traceback
                traceback.print_exc()
                raise

    return Runner()
