from fastapi import FastAPI, HTTPException
from fastmcp import FastMCP
import mcp
import asyncio, json, uvicorn
import os
try:
    import psutil
except ImportError:
    psutil = None
from datetime import datetime
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from contextlib import asynccontextmanager
from pathlib import Path

from backend.core import config as CFG
from .services.crawlers import crawl_bootstrap, crawl_react, crawl_tailwind
from .services.embed import embvector
from .services.llm import chat as llm_chat, ensure_vectorstore_ready, _compiled_patterns, get_retriever
from .services.graph import build_graph
from backend.models.request import QueryRequest
from backend.models.response import QueryResponse, Source
from backend.api.a2a import router as a2a_router
from backend.models.models import ChatRequest, ChatResponse, CodeLine

BASE_DIR = Path(__file__).resolve().parents[1]
DATA_DIR = BASE_DIR / "data"
META_FILE = DATA_DIR / "meta.json"


mcp = FastMCP(name="belcro-v1")

def safe_json_load(metadata: dict, key: str) -> list:
    raw = metadata.get(key, "[]")
    if isinstance(raw, str):
        try:
            return json.loads(raw)
        except json.JSONDecodeError:
            return []
    return raw if isinstance(raw, list) else []

@mcp.tool(name="chat")
def chat_tool(query: str, doc_version: str = "bootstrap5.3") -> dict:
    """사용자 질문에 대해 RAG 파이프라인을 실행하여 답변과 출처를 포함한 상세 결과를 반환합니다."""
    try:
        # TODO: doc_version을 파라미터나 설정으로 받아오도록 개선
        return llm_chat(query, doc_version=doc_version)
    except Exception as e:
        return {"error": str(e)}

@asynccontextmanager
async def lifespan(app: FastAPI):
    if META_FILE.exists():
        meta = json.loads(META_FILE.read_text())
        CFG.COMPONENTS = meta["components"]
        doc_version = meta["doc_version"]
    else:
        doc_version = "0.0"

    print(f"[app] Initializing vectorstores...")
    # Bootstrap vectorstore
    await asyncio.to_thread(ensure_vectorstore_ready, namespace=doc_version)
    print(f"[app] Bootstrap vectorstore ready: {doc_version}")
    
    # React vectorstore
    await asyncio.to_thread(ensure_vectorstore_ready, namespace="react-current")
    print(f"[app] React vectorstore ready")
    
    # Tailwind vectorstore
    await asyncio.to_thread(ensure_vectorstore_ready, namespace="tailwind-latest")
    print(f"[app] Tailwind vectorstore ready")
    
    await _verify_and_update()
    _compiled_patterns._cache = {}

    yield

mcp_app = mcp.http_app()

@asynccontextmanager
async def merged_lifespan(app: FastAPI):
    async with mcp_app.lifespan(app):
        async with lifespan(app):
            yield

app = FastAPI(lifespan=merged_lifespan)  # root_path 제거
app.mount("/mcp", mcp_app)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], allow_credentials=True,
    allow_methods=["*"], allow_headers=["*"]
)

# A2A Multi-Agent 라우터 추가 (prefix /api 유지)
app.include_router(a2a_router, prefix="/api")

# Live Preview 정적 프론트엔드 마운트
try:
    frontend_path = BASE_DIR / "frontend"
    if frontend_path.exists():
        app.mount("/ui", StaticFiles(directory=str(frontend_path), html=True), name="ui")
        print(f"[app] UI mounted at /ui → {frontend_path}")
    else:
        print(f"[app] WARNING: Frontend directory not found: {frontend_path}")
except Exception as e:
    print(f"[app] ERROR mounting UI: {e}")

def _merge(ctx: str | None, q: str) -> str:
    return f"{ctx.strip()}\nUser: {q}" if ctx else q

def retrieve_docs(query: str, doc_version: str = "0.0"):
    retriever = get_retriever(query, doc_version)
    return retriever.invoke(query, k=8)

async def _verify_and_update():
    from .services.crawlers.bootstrap import prefix_map

    prev_ver = None
    if META_FILE.exists():
        meta = json.loads(META_FILE.read_text())
        prev_ver = meta.get("doc_version")

    mapping, live_ver = prefix_map()
    pq_bootstrap = DATA_DIR / f"docs_{live_ver}.parquet"
    pq_react = DATA_DIR / f"react_docs.parquet"
    pq_tailwind = DATA_DIR / f"tailwind_docs.parquet"

    changed = False

    # Bootstrap crawl + embed
    if live_ver != prev_ver or not pq_bootstrap.exists():
        print(f"[update] Crawling Bootstrap: meta={prev_ver} → live={live_ver}")
        b_docs = await crawl_bootstrap(outfile=str(pq_bootstrap))
        await asyncio.to_thread(embvector, b_docs, namespace=live_ver)
        changed = True
    else:
        print(f"[update] Bootstrap up-to-date: {live_ver}")

    # React crawl + embed (namespace: react)
    react_needs_crawl = not pq_react.exists()
    if pq_react.exists():
        # 빈 파일 체크
        import pyarrow.parquet as pq_lib
        try:
            table = pq_lib.read_table(pq_react)
            if table.num_rows == 0:
                react_needs_crawl = True
                pq_react.unlink()  # 빈 파일 삭제
                print("[update] React: empty file detected, re-crawling...")
        except:
            react_needs_crawl = True
            pq_react.unlink()  # 손상된 파일 삭제
            print("[update] React: corrupted file detected, re-crawling...")
    
    if react_needs_crawl:
        print("[update] Crawling React docs ...")
        r_docs, r_ver = await crawl_react(outfile=str(pq_react))
        await asyncio.to_thread(embvector, r_docs, namespace=f"react-{r_ver}")
        changed = True
    else:
        print("[update] React up-to-date")

    # Tailwind crawl + embed (namespace: tailwind)
    tailwind_needs_crawl = not pq_tailwind.exists()
    if pq_tailwind.exists():
        # 빈 파일 체크
        import pyarrow.parquet as pq_lib
        try:
            table = pq_lib.read_table(pq_tailwind)
            if table.num_rows == 0:
                tailwind_needs_crawl = True
                pq_tailwind.unlink()  # 빈 파일 삭제
                print("[update] Tailwind: empty file detected, re-crawling...")
        except:
            tailwind_needs_crawl = True
            pq_tailwind.unlink()  # 손상된 파일 삭제
            print("[update] Tailwind: corrupted file detected, re-crawling...")
    
    if tailwind_needs_crawl:
        print("[update] Crawling Tailwind docs ...")
        t_docs, t_ver = await crawl_tailwind(outfile=str(pq_tailwind))
        await asyncio.to_thread(embvector, t_docs, namespace=f"tailwind-{t_ver}")
        changed = True
    else:
        print("[update] Tailwind up-to-date")

    # Update metadata - 모든 소스 통합
    if changed:
        import pyarrow.parquet as pq
        all_components = set()
        
        # Bootstrap components
        if pq_bootstrap.exists():
            table = pq.read_table(pq_bootstrap)
            for row in table.to_pylist():
                sec = row.get("section", "unknown")
                all_components.add(f"bootstrap:{sec}")
        
        # React components
        if pq_react.exists():
            table = pq.read_table(pq_react)
            for row in table.to_pylist():
                sec = row.get("section", "unknown")
                all_components.add(f"react:{sec}")
        
        # Tailwind components
        if pq_tailwind.exists():
            table = pq.read_table(pq_tailwind)
            for row in table.to_pylist():
                sec = row.get("section", "unknown")
                all_components.add(f"tailwind:{sec}")
        
        CFG.COMPONENTS = sorted(all_components)
        META_FILE.write_text(json.dumps({
            "bootstrap_version": live_ver,
            "react_version": "current",
            "tailwind_version": "latest",
            "doc_version": live_ver,  # 하위 호환성
            "components": CFG.COMPONENTS,
            "generated_at": datetime.now().isoformat()
        }, indent=2, ensure_ascii=False))

@app.post("/api/ask", response_model=QueryResponse)
async def ask(req: QueryRequest):
    """웹 프론트엔드용 API 엔드포인트. llm.chat 결과를 QueryResponse에 맞게 변환합니다."""
    try:
        print(f"[API /api/ask] Received request:")
        print(f"  - query: {req.query[:50]}...")
        print(f"  - source: {req.source}")
        
        # 소스에 따라 doc_version 결정
        source_map = {
            "bootstrap": "bootstrap5.3",
            "react": "react-current",
            "tailwind": "tailwind-latest"
        }
        doc_version = source_map.get(req.source, "bootstrap5.3")
        print(f"  - doc_version: {doc_version}")
        
        result = llm_chat(query=req.query, doc_version=doc_version)
        print(f"  - code length: {len(result.get('code', ''))} chars")

        sources = []
        for doc in result.get("sources", []):
            if hasattr(doc, 'metadata') and isinstance(doc.metadata, dict):
                sources.append(
                    Source(
                        url=doc.metadata.get("url", ""),
                        title=doc.metadata.get("title", doc.metadata.get("slug", "")) or "",
                        snippet=doc.page_content or "",
                    )
                )

        return QueryResponse(
            answer=result.get("code", ""),
            sources=sources,
            selected_components=result.get("selected_components", [])
        )

    except Exception as e:
        print(f"Error during chat processing: {e}")
        raise HTTPException(status_code=500, detail="Internal Server Error")

@app.get("/health")
async def health():
    meta = json.loads(META_FILE.read_text()) if META_FILE.exists() else {}
    return {
        "status": "ok",
        "bootstrap_version": meta.get("bootstrap_version", meta.get("doc_version", "unknown")),
        "react_version": meta.get("react_version", "unknown"),
        "tailwind_version": meta.get("tailwind_version", "unknown"),
        "total_components": len(meta.get("components", []))
    }

@app.get("/check")
async def check_update():
    await _verify_and_update()
    meta = json.loads(META_FILE.read_text())
    return {"doc_version": meta["doc_version"], "components": len(meta.get("components", []))}

@app.post("/api/graph_ask")
async def graph_ask(req: ChatRequest, provider: str = "openai", source: str = "bootstrap", doc_version: str | None = None):
    """LangGraph 기반 파이프라인 호출. provider: openai|sllm 등 확장 가능"""
    try:
        print(f"[API /api/graph_ask] Received request:")
        print(f"  - question: {req.question[:50]}...")
        print(f"  - provider: {provider}")
        print(f"  - source: {source}")
        
        # 소스에 따라 doc_version 결정
        if not doc_version:
            source_map = {
                "bootstrap": "bootstrap5.3",
                "react": "react-current",
                "tailwind": "tailwind-latest"
            }
            v = source_map.get(source, "bootstrap5.3")
        else:
            v = doc_version
        
        print(f"  - doc_version: {v}")
        
        graph = build_graph(provider=provider, doc_version=v)
        result = await graph.invoke({"query": req.question})
        
        print(f"[API /api/graph_ask] Result keys: {list(result.keys())}")
        print(f"  - code: {len(result.get('code', ''))} chars")
        print(f"  - lines: {len(result.get('lines', []))} items")
        print(f"  - selected_components: {result.get('selected_components', [])}")
        print(f"  - horizontal_options: {len(result.get('horizontal_options', []))} items")
        
        # lines는 딕셔너리 리스트 (Runner에서 .dict()로 변환됨)
        lines_data = result.get("lines", [])
        
        # CodeLine 객체로 변환
        if lines_data:
            if isinstance(lines_data[0], dict):
                lines_data = [CodeLine(**line) for line in lines_data]
            # 이미 CodeLine 객체라면 그대로 둠
        
        return ChatResponse(
            answer="아래 HTML 코드를 참고하세요.",
            code=result.get("code", ""),
            lines=lines_data,
            horizontal_options=result.get("horizontal_options", []),
            selected_components=result.get("selected_components", [])
        )
        
    except Exception as e:
        print(f"[API /api/graph_ask] ERROR: {e}")
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"LangGraph 실행 중 오류: {str(e)}")

@app.post("/preview")
async def preview(req: ChatRequest, source: str = "bootstrap"):
    """프론트에서 Live Preview용으로 사용할 HTML 래퍼를 반환합니다.
    source에 따라 Bootstrap/React/Tailwind CDN을 주입합니다.
    """
    res = llm_chat(req.question, doc_version="0.0")
    html = res["code"]
    if source == "bootstrap":
        head = '<link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/css/bootstrap.min.css" rel="stylesheet" />'
        scripts = '<script src="https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/js/bootstrap.bundle.min.js"></script>'
    elif source == "tailwind":
        head = '<script src="https://cdn.tailwindcss.com"></script>'
        scripts = ''
    else:
        # React는 별도 번들이 필요하지만, 미리보기에서는 단순 DOM만 렌더
        head = ''
        scripts = ''
    full = f"<html><head>{head}</head><body>{html}{scripts}</body></html>"
    return {"html": full, "raw": html, "lines": res.get("lines", [])}

@app.get("/system/memory")
async def get_system_memory():
    """현재 프로세스의 메모리 사용량을 반환합니다 (실시간 모니터링용)."""
    if psutil is None:
        return {"error": "psutil 모듈이 필요합니다. 'pip install psutil'을 실행하세요."}
    
    try:
        process = psutil.Process(os.getpid())
        mem_info = process.memory_info()
        return {
            "status": "online",
            "pid": os.getpid(),
            "rss_memory_mb": round(mem_info.rss / 1024 / 1024, 2),
            "cpu_percent": process.cpu_percent(),
            "timestamp": datetime.now().isoformat()
        }
    except Exception as e:
        return {"error": str(e)}

if __name__ == "__main__":
    # mcp.run(transport="http", host="0.0.0.0", port=8000)
    uvicorn.run("app:app", host="0.0.0.0", port=8000, reload=True, timeout_keep_alive=60)
