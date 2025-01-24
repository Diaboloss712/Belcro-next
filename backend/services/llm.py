import ast
import json
import asyncio
import re
import textwrap
from collections import defaultdict
from html import unescape
from pathlib import Path
from typing import Dict, List

from pyarrow import parquet as pq
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser
from langchain_core.documents import Document
from langchain_community.retrievers import BM25Retriever
from langchain_classic.retrievers import EnsembleRetriever
from langchain_openai import ChatOpenAI, OpenAIEmbeddings
from langchain_pinecone import PineconeVectorStore
from pinecone import Pinecone, ServerlessSpec

from pathlib import Path
from backend.core import config as CFG
from .parsers import parse_code_with_lines

BASE_DIR = Path(__file__).resolve().parents[1]
DATA_DIR = BASE_DIR / "data"

_VEC: PineconeVectorStore | None = None
_LLM = ChatOpenAI(api_key=CFG.OPENAI_API_KEY, model=CFG.OPENAI_CHAT_MODEL)
_PARSER = StrOutputParser()

def _get_system_prompt(doc_version: str) -> str:
    """doc_version에 따라 적절한 시스템 프롬프트 반환"""
    if "tailwind" in doc_version.lower():
        return (
            "You are a senior front-end engineer.\n"
            "Generate a minimal Tailwind CSS HTML snippet inside a ```html``` block.\n"
            "Use Tailwind utility classes like bg-white, p-4, rounded-lg, flex, etc.\n"
            "Then under a '## 설명' heading, write a one-paragraph explanation in Korean.\n"
            "Do NOT output any <html>, <head>, or <body> tags—only their inner contents."
        )
    elif "react" in doc_version.lower():
        return (
            "You are a senior front-end engineer.\n"
            "Generate a minimal React JSX component inside a ```jsx``` block.\n"
            "Use React hooks like useState, useEffect if needed.\n"
            "Then under a '## 설명' heading, write a one-paragraph explanation in Korean.\n"
            "Do NOT output any <html>, <head>, or <body> tags—only the JSX component code."
        )
    else:  # Bootstrap
        return (
            "You are a senior front-end engineer.\n"
            "Generate a minimal Bootstrap HTML snippet inside a ```html``` block.\n"
            "Use Bootstrap classes like card, btn, container, row, col, etc.\n"
            "Then under a '## 설명' heading, write a one-paragraph explanation in Korean.\n"
            "Do NOT output any <html>, <head>, or <body> tags—only their inner contents."
        )

def _get_qsum_prompt(doc_version: str) -> str:
    """doc_version에 따라 적절한 요약 프롬프트 반환"""
    if "tailwind" in doc_version.lower():
        return "Summarize the user request into ONE short sentence, focusing on desired Tailwind CSS layout and components. Do NOT add explanations or markup."
    elif "react" in doc_version.lower():
        return "Summarize the user request into ONE short sentence, focusing on desired React components and features. Do NOT add explanations or markup."
    else:  # Bootstrap
        return "Summarize the user request into ONE short sentence, focusing on desired Bootstrap components and actions. Do NOT add explanations or markup."

def safe_list(val):
    if isinstance(val, list):
        return val
    if isinstance(val, str):
        try:
            return ast.literal_eval(val)
        except Exception:
            return []
    return []

def set_vectorstore(vs: PineconeVectorStore):
    global _VEC
    _VEC = vs

def _vec() -> PineconeVectorStore:
    if _VEC is None:
        raise RuntimeError("VectorStore not initialised.")
    return _VEC

def _embedding_dimension(model: str) -> int:
    # Common OpenAI embedding model dimensions
    if model == "text-embedding-3-large":
        return 3072
    # default small model dimension
    return 1536

def ensure_vectorstore_ready(namespace: str) -> None:
    pc = Pinecone(api_key=CFG.PINECONE_API_KEY)
    index_name = CFG.PINE_INDEX
    if index_name not in pc.list_indexes().names():
        pc.create_index(
            name=index_name,
            dimension=_embedding_dimension(CFG.OPENAI_EMBED_MODEL),
            metric="cosine",
            spec=ServerlessSpec(cloud="aws", region="us-east-1")
        )
    vec = PineconeVectorStore.from_existing_index(
        index_name=index_name,
        embedding=OpenAIEmbeddings(model=CFG.OPENAI_EMBED_MODEL, api_key=CFG.OPENAI_API_KEY),
        namespace=namespace,
    )
    set_vectorstore(vec)

def _variants(base: str) -> List[str]:
    forms = {base}
    if "-" in base: forms |= {base.replace("-", " "), base.replace("-", "")}
    if " " in base: forms.add(base.replace(" ", ""))
    if not base.endswith("s"): forms.add(f"{base}s")
    return list(forms)

_compiled_patterns_cache: Dict[tuple, Dict[str, re.Pattern]] = {}

def _compiled_patterns() -> Dict[str, re.Pattern]:
    comps = CFG.COMPONENTS or []
    try:
        key = tuple(comps)
    except TypeError:
        # In case comps is not iterable for any reason
        comps = []
        key = tuple()
    if key in _compiled_patterns_cache:
        return _compiled_patterns_cache[key]
    if not comps:
        _compiled_patterns_cache[key] = {}
        return _compiled_patterns_cache[key]
    pats = {
        c: re.compile(rf"\b(?:{'|'.join(map(re.escape, _variants(str(c).lower())))})\b(?!-)\b", re.I)
        for c in comps if isinstance(c, str)
    }
    _compiled_patterns_cache[key] = pats
    return pats

def _extract_components(text: str) -> List[str]:
    if not isinstance(text, str):
        raise TypeError(f"Expected string in _extract_components, got {type(text)}")
    low = text.lower()
    return [c for c, p in _compiled_patterns().items() if p.search(low)]

def _ensure_parquet(pq_path: Path) -> None:
    if pq_path.exists(): return
    from .crawlers.bootstrap import crawl
    async def _job(): await crawl(outfile=str(pq_path))
    try:
        asyncio.get_running_loop()
    except RuntimeError:
        asyncio.run(_job())
    else:
        from concurrent.futures import ThreadPoolExecutor
        with ThreadPoolExecutor() as ex:
            ex.submit(lambda: asyncio.run(_job())).result()

def _load_bm25_docs(doc_version: str) -> List[Document]:
    # 파일 경로 매핑
    path_map = {
        "bootstrap5.3": DATA_DIR / "docs_5.3.parquet",
        "react-current": DATA_DIR / "react_docs.parquet",
        "tailwind-latest": DATA_DIR / "tailwind_docs.parquet"
    }
    path = path_map.get(doc_version, DATA_DIR / f"docs_{doc_version}.parquet")
    print(f"[llm] Loading BM25 docs from {path}")
    _ensure_parquet(path)
    
    # [PyArrow] memory_map=True를 통해 OS의 메모리 매핑 기능을 명시적으로 사용
    # 파일을 힙 메모리에 즉시 복사하지 않고, 가상 메모리 주소에 매핑하여 효율적으로 접근
    table = pq.read_table(path, memory_map=True)

    docs = []
    for row in table.to_pylist():
        metadata = {}
        for key in [
            "url", "source", "version", "section", "slug", "description", "example",
            "structure", "horizontal_groups", "keywords", "style_categories", "component"
        ]:
            val = row.get(key)
            if key in ["structure", "horizontal_groups", "keywords"]:
                try:
                    val = json.loads(val)
                except Exception:
                    val = []
            metadata[key] = val
        docs.append(Document(
            page_content=row.get("page_content", ""),
            metadata=metadata,
            id=row.get("id", "")
        ))
    return docs

_BM25_CACHE: dict[str, BM25Retriever] = {}

_VECTORSTORE_CACHE: dict[str, PineconeVectorStore] = {}

def _get_vectorstore(doc_version: str) -> PineconeVectorStore:
    """doc_version에 해당하는 Pinecone vectorstore 반환"""
    if doc_version not in _VECTORSTORE_CACHE:
        # namespace 매핑
        namespace_map = {
            "bootstrap5.3": "5.3",
            "react-current": "react-current",
            "tailwind-latest": "tailwind-latest"
        }
        namespace = namespace_map.get(doc_version, "5.3")
        print(f"[llm] Creating vectorstore for doc_version={doc_version}, namespace={namespace}")
        
        pc = Pinecone(api_key=CFG.PINECONE_API_KEY)
        index = pc.Index(CFG.PINE_INDEX)
        embed_model = OpenAIEmbeddings(api_key=CFG.OPENAI_API_KEY, model=CFG.OPENAI_EMBED_MODEL)
        
        _VECTORSTORE_CACHE[doc_version] = PineconeVectorStore(
            index=index,
            embedding=embed_model,
            namespace=namespace
        )
    
    return _VECTORSTORE_CACHE[doc_version]

def get_retriever(prompt: str, doc_version: str) -> EnsembleRetriever:
    if doc_version not in _BM25_CACHE:
        _BM25_CACHE[doc_version] = BM25Retriever.from_documents(_load_bm25_docs(doc_version))

    vec_store = _get_vectorstore(doc_version)
    
    base: List = [_BM25_CACHE[doc_version]]
    for comp in _extract_components(prompt):
        base.append(vec_store.as_retriever(search_type="mmr", search_kwargs={"k": 2, "filter": {"slug": {"$eq": comp}}}))
    base.append(vec_store.as_retriever(search_type="mmr", search_kwargs={"k": 3}))

    base_w = [1.0] if len(base) == 1 else [0.3] + [(0.7)/(len(base)-1)]*(len(base)-1)
    return EnsembleRetriever(retrievers=base, weights=base_w)

def _summarize_query(q: str, doc_version: str = "bootstrap5.3") -> str:
    qsum_prompt = ChatPromptTemplate.from_messages([
        ("system", _get_qsum_prompt(doc_version)),
        ("user", "{query}")
    ])
    result = (qsum_prompt | _LLM | _PARSER).invoke({"query": q})
    if not isinstance(result, str):
        raise TypeError(f"LLM summary must return string, got {type(result)} → {result}")
    return result.strip()

def _make_prompt(summary: str, comps: List[str], structs: List[str],
                  horizontal: list[str] = None,
                  hierarchy: list[str] = None) -> str:
    prompt = f"""User request: {summary}
Components in context: {', '.join(sorted(comps))}
Available classes: {', '.join(sorted(structs))}"""

    if horizontal:
        prompt += f"\n\nAdd the following horizontal layout classes where appropriate: {', '.join(horizontal)}"

    if hierarchy:
        prompt += f"\n\nAdjust the component hierarchy according to: {', '.join(hierarchy)}"

    prompt += "\n\nPlease follow the system prompt: 먼저 HTML 코드 블록을, 그 아래에 '## 설명' 헤딩과 한국어 설명을 작성하세요."
    return prompt.strip()

def _select_docs_by_component(docs: List[Document], *, per_comp=1, limit=4) -> List[Document]:
    bucket: defaultdict[str, List[Document]] = defaultdict(list)
    for d in docs:
        if not hasattr(d, 'metadata') or not isinstance(d.metadata, dict):
            continue
        c = d.metadata.get("slug", "unknown")
        if not isinstance(c, str):
            continue
        if len(bucket[c]) < per_comp:
            bucket[c].append(d)
    picked: List[Document] = []
    for d in docs:
        c = d.metadata.get("slug")
        if not isinstance(c, str):
            continue
        while bucket[c]:
            picked.append(bucket[c].pop(0))
            if len(picked) >= limit:
                return picked
    return picked

def clean_html_snippet(raw: str):
    stripped = re.sub(r"```(?:html)?\s*|\s*```", "", raw.strip())
    stripped = stripped.replace("\\n", "\n")
    return unescape(stripped).strip()

def extract_html_from_llm_output(raw: str) -> str:
    match = re.search(r"```html\s*(.*?)\s*```", raw, re.DOTALL)
    if match:
        return match.group(1).strip()
    return clean_html_snippet(raw)

def build_class_tables_from_docs(docs: List[Document]) -> tuple[dict[str, list[str]], dict[str, list[str]]]:
    h_table: dict[str, set[str]] = {}
    hier_table: dict[str, set[str]] = {}

    for doc in docs:
        if not hasattr(doc, 'metadata') or not isinstance(doc.metadata, dict):
            continue

        slug = doc.metadata.get("slug", "")
        if not isinstance(slug, str):
            continue
        slug = slug.strip().lower()

        horizontal = safe_list(doc.metadata.get("horizontal_groups", []))
        hierarchy = safe_list(doc.metadata.get("hierarchy_groups", []))

        if horizontal:
            h_table.setdefault(slug, set()).update(horizontal)
        if hierarchy:
            hier_table.setdefault(slug, set()).update(hierarchy)

    return (
        {k: sorted(v) for k, v in h_table.items()},
        {k: sorted(v) for k, v in hier_table.items()},
    )

def extract_used_horizontal_classes(html: str, class_table: dict[str, list[str]]) -> list[str]:
    all_class_names = re.findall(r'class="([^"]+)"', html)
    used_classes = set()
    for class_attr in all_class_names:
        used_classes |= set(class_attr.strip().split())

    horizontal_candidates = set()
    for _, class_list in class_table.items():
        horizontal_candidates.update(class_list)

    return sorted(list(used_classes & horizontal_candidates))

def chat(query: str, doc_version: str):
    print(f"[llm.chat] Starting with doc_version={doc_version}")
    
    summary = _summarize_query(query, doc_version=doc_version)
    print(f"[llm.chat] Summary: {summary}")
    
    retriever = get_retriever(summary, doc_version)
    docs = list(retriever.invoke(summary, k=8))
    print(f"[llm.chat] Retrieved {len(docs)} documents")
    
    if not docs:
        raise ValueError("No relevant documents")

    picked = _select_docs_by_component(docs)
    
    comps = set()
    structs = set()
    for d in picked:
        if not isinstance(d.metadata, dict):
            continue
        
        slug_value = d.metadata.get("slug")
        if isinstance(slug_value, str):
            comps.add(slug_value)
            
        structure_list = safe_list(d.metadata.get("structure", []))
        if isinstance(structure_list, list):
            for cls in structure_list:
                if isinstance(cls, str):
                    structs.add(cls)

    horizontal_table, hierarchy_table = build_class_tables_from_docs(picked)

    prompt = _make_prompt(summary, list(comps), list(structs),
                          horizontal=[h for v in horizontal_table.values() for h in v],
                          hierarchy=[h for v in hierarchy_table.values() for h in v])

    # doc_version에 따라 동적으로 시스템 프롬프트 생성
    system_prompt = _get_system_prompt(doc_version)
    print(f"[llm.chat] Using system prompt for: {doc_version}")
    print(f"[llm.chat] System prompt preview: {system_prompt[:80]}...")
    
    dynamic_prompt = ChatPromptTemplate.from_messages([
        ("system", system_prompt),
        ("user", "{input}")
    ])
    raw = (dynamic_prompt | _LLM | _PARSER).invoke({"input": prompt}).strip()
    raw = raw.replace("\\n", "").replace("\\", "")

    html_code = extract_html_from_llm_output(raw)
    lines = parse_code_with_lines(
        html_code,
        horizontal_table,
        selected_components=list(comps)
    )

    horizontal_options = sorted({h for v in horizontal_table.values() for h in v})
    hierarchy_options = sorted({h for v in hierarchy_table.values() for h in v})
    return {
        "code": html_code,
        "lines": [line.dict() for line in lines],
        "selected_components": sorted(list(comps)),
        "horizontal_options": horizontal_options,
        "hierarchy_options": hierarchy_options,
        "structure": list(structs),
        "sources": picked
    }
