from __future__ import annotations

import asyncio
import json
import re
from typing import List, Tuple
from urllib.parse import urlparse

import httpx
import requests
from bs4 import BeautifulSoup
from langchain_core.documents import Document
import pyarrow as pa
import pyarrow.parquet as pq


# React는 sitemap이 없으므로 문서 인덱스에서 직접 링크 추출
DOCS_INDEX_URL = "https://react.dev/learn"


def load_sitemap() -> list[str]:
    """React 문서 인덱스 페이지에서 링크 추출"""
    try:
        print(f"[react] Fetching docs index from {DOCS_INDEX_URL}")
        response = requests.get(DOCS_INDEX_URL, timeout=15, headers={'User-Agent': 'Mozilla/5.0'})
        response.raise_for_status()
        
        soup = BeautifulSoup(response.text, "html.parser")
        
        # 문서 링크 추출 (a 태그에서 /learn/ 경로)
        urls = set()
        for a in soup.find_all("a", href=True):
            href = a["href"]
            # 상대 경로를 절대 경로로 변환
            if href.startswith("/learn/"):
                urls.add(f"https://react.dev{href}")
            elif href.startswith("https://react.dev/learn/"):
                urls.add(href)
        
        result = sorted(list(urls))[:60]
        print(f"[react] Found {len(result)} documentation URLs")
        return result
    except Exception as e:
        print(f"[react] docs index load failed: {e}")
        import traceback
        traceback.print_exc()
        # 폴백: 주요 문서 페이지 정적 리스트
        print("[react] Using fallback static URL list")
        return [
            "https://react.dev/learn",
            "https://react.dev/learn/installation",
            "https://react.dev/learn/start-a-new-react-project",
            "https://react.dev/learn/describing-the-ui",
            "https://react.dev/learn/your-first-component",
            "https://react.dev/learn/importing-and-exporting-components",
            "https://react.dev/learn/writing-markup-with-jsx",
            "https://react.dev/learn/javascript-in-jsx-with-curly-braces",
            "https://react.dev/learn/passing-props-to-a-component",
            "https://react.dev/learn/conditional-rendering",
            "https://react.dev/learn/rendering-lists",
            "https://react.dev/learn/keeping-components-pure",
            "https://react.dev/learn/understanding-your-ui-as-a-tree",
            "https://react.dev/learn/adding-interactivity",
            "https://react.dev/learn/responding-to-events",
            "https://react.dev/learn/state-a-components-memory",
            "https://react.dev/learn/render-and-commit",
            "https://react.dev/learn/state-as-a-snapshot",
            "https://react.dev/learn/queueing-a-series-of-state-updates",
            "https://react.dev/learn/updating-objects-in-state",
        ]


async def fetch_html(url: str) -> str | None:
    try:
        async with httpx.AsyncClient(timeout=15.0) as client:
            res = await client.get(url)
            if res.status_code >= 400:
                return None
            return res.text
    except Exception as e:
        print(f"[react] fetch failed {url}: {e}")
        return None


def extract_version(html: str) -> str:
    # react.dev는 명시적 버전 노출이 적어, 'current' 사용
    return "current"


def extract_doc(url: str, html: str) -> Document | None:
    """React 사이트 구조에 맞게 문서 추출"""
    try:
        soup = BeautifulSoup(html, "html.parser")
        
        # React는 main 또는 article 태그 사용
        main = soup.find("main") or soup.find("article")
        if not main:
            print(f"[react] No main/article found for {url}")
            return None
        
        # 제목 추출 (h1)
        title = ""
        h1 = main.find("h1")
        if h1:
            title = h1.get_text(strip=True)
        
        # 설명: 첫 번째 단락들 결합 (최대 300자)
        desc_parts = []
        for p in main.find_all("p", limit=3):
            text = p.get_text(strip=True)
            if text:
                desc_parts.append(text)
        desc = " ".join(desc_parts)[:300] if desc_parts else title
        
        # 코드 예시: pre>code 블록 수집 (최대 3개)
        examples = []
        for pre in main.find_all("pre", limit=3):
            code = pre.find("code")
            if code:
                examples.append(code.get_text(strip=True)[:300])
        example_html = "\n\n".join(examples) if examples else ""
        
        # slug 추출
        path = urlparse(url).path.rstrip("/")
        slug = path.split("/")[-1] or "learn"
        
        # React 주요 개념 추출 (Hook, Component 등)
        concepts = []
        keywords_found = set()
        text_lower = desc.lower()
        
        # Hook 관련
        for hook in ["useState", "useEffect", "useContext", "useReducer", "useCallback", "useMemo", "useRef"]:
            if hook.lower() in text_lower:
                concepts.append(hook)
                keywords_found.add("hooks")
        
        # 주요 개념
        for concept in ["component", "props", "state", "jsx", "event", "rendering"]:
            if concept in text_lower:
                concepts.append(concept)
                keywords_found.add(concept)
        
        # 카테고리 결정
        category = "learn"
        if "hook" in text_lower or any(h in slug.lower() for h in ["use", "state", "effect"]):
            category = "hooks"
        elif "component" in text_lower:
            category = "components"
        elif "jsx" in text_lower or "markup" in text_lower:
            category = "jsx"
        elif "event" in text_lower or "interact" in text_lower:
            category = "interactivity"
        
        return Document(
            page_content=desc,
            id=slug,
            metadata={
                "url": url,
                "source": "react",
                "version": "current",
                "section": category,
                "slug": slug,
                "title": title,
                "description": desc,
                "example": example_html,
                "structure": json.dumps(concepts, ensure_ascii=False),  # Hook, Component 등
                "horizontal_groups": json.dumps([], ensure_ascii=False),
                "keywords": [slug, "react", category] + list(keywords_found),
                "style_categories": [category, "react"],
                "component": "component" in text_lower,
            },
        )
    except Exception as e:
        print(f"[react] parse failed {url}: {e}")
        import traceback
        traceback.print_exc()
        return None


async def crawl(*, outfile: str | None = None) -> Tuple[List[Document], str]:
    urls = load_sitemap()
    docs: List[Document] = []

    # 병렬 제한: 순차 또는 소량 동시 실행으로 안전성 확보
    for url in urls:
        html = await fetch_html(url)
        if not html:
            continue
        d = extract_doc(url, html)
        if d:
            docs.append(d)

    version = "current"

    if outfile:
        rows = []
        for d in docs:
            m = d.metadata
            rows.append({
                "id": d.id,
                "page_content": d.page_content,
                "url": m["url"],
                "source": m.get("source", "react"),
                "version": m.get("version", version),
                "section": m.get("section", "learn"),
                "slug": m["slug"],
                "description": m.get("description", ""),
                "example": m.get("example", ""),
                "structure": m.get("structure", json.dumps([], ensure_ascii=False)),
                "horizontal_groups": m.get("horizontal_groups", json.dumps([], ensure_ascii=False)),
                "component": m.get("component", False),
                "style_categories": m.get("style_categories", ["react"]),
                "keywords": json.dumps(m.get("keywords", []), ensure_ascii=False),
            })
        table = pa.Table.from_pylist(rows)
        pq.write_table(table, outfile)

    return docs, version
