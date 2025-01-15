from __future__ import annotations

import asyncio
import json
from typing import List, Tuple
from urllib.parse import urlparse

import httpx
import requests
from bs4 import BeautifulSoup
from langchain_core.documents import Document
import pyarrow as pa
import pyarrow.parquet as pq

# Tailwind도 sitemap이 없으므로 문서 인덱스에서 직접 링크 추출
DOCS_INDEX_URL = "https://tailwindcss.com/docs"


def load_sitemap() -> list[str]:
    """Tailwind 문서 인덱스 페이지에서 링크 추출"""
    try:
        print(f"[tailwind] Fetching docs index from {DOCS_INDEX_URL}")
        response = requests.get(DOCS_INDEX_URL, timeout=15, headers={'User-Agent': 'Mozilla/5.0'})
        response.raise_for_status()
        
        soup = BeautifulSoup(response.text, "html.parser")
        
        # 문서 링크 추출 (a 태그에서 /docs/ 경로)
        urls = set()
        for a in soup.find_all("a", href=True):
            href = a["href"]
            # 상대 경로를 절대 경로로 변환
            if href.startswith("/docs/"):
                urls.add(f"https://tailwindcss.com{href}")
            elif href.startswith("https://tailwindcss.com/docs/"):
                urls.add(href)
        
        result = sorted(list(urls))[:80]
        print(f"[tailwind] Found {len(result)} documentation URLs")
        return result
    except Exception as e:
        print(f"[tailwind] docs index load failed: {e}")
        import traceback
        traceback.print_exc()
        # 폴백: 주요 문서 페이지 정적 리스트
        print("[tailwind] Using fallback static URL list")
        return [
            "https://tailwindcss.com/docs/installation",
            "https://tailwindcss.com/docs/utility-first",
            "https://tailwindcss.com/docs/responsive-design",
            "https://tailwindcss.com/docs/dark-mode",
            "https://tailwindcss.com/docs/container",
            "https://tailwindcss.com/docs/box-sizing",
            "https://tailwindcss.com/docs/display",
            "https://tailwindcss.com/docs/float",
            "https://tailwindcss.com/docs/clear",
            "https://tailwindcss.com/docs/position",
            "https://tailwindcss.com/docs/top-right-bottom-left",
            "https://tailwindcss.com/docs/visibility",
            "https://tailwindcss.com/docs/z-index",
            "https://tailwindcss.com/docs/flex-direction",
            "https://tailwindcss.com/docs/flex-wrap",
            "https://tailwindcss.com/docs/flex",
            "https://tailwindcss.com/docs/flex-grow",
            "https://tailwindcss.com/docs/flex-shrink",
            "https://tailwindcss.com/docs/order",
            "https://tailwindcss.com/docs/grid-template-columns",
        ]


async def fetch_html(url: str) -> str | None:
    try:
        async with httpx.AsyncClient(timeout=15.0) as client:
            res = await client.get(url)
            if res.status_code >= 400:
                return None
            return res.text
    except Exception as e:
        print(f"[tailwind] fetch failed {url}: {e}")
        return None


def extract_version(html: str) -> str:
    # tailwind docs도 버전 표기가 명확치 않을 수 있어 latest로 둠
    return "latest"


def extract_doc(url: str, html: str) -> Document | None:
    """Tailwind 사이트 구조에 맞게 문서 추출"""
    try:
        soup = BeautifulSoup(html, "html.parser")
        
        # Tailwind는 main, article, #content, div.prose 등 다양한 구조 사용
        content = None
        for selector in ["main", "article", "#content", ".prose", "[id^='content']"]:
            if selector.startswith("."):
                content = soup.find(class_=selector[1:])
            elif selector.startswith("#"):
                content = soup.find(id=selector[1:])
            elif selector.startswith("["):
                content = soup.select_one(selector)
            else:
                content = soup.find(selector)
            if content:
                break
        
        # 대체: body에서 직접 텍스트 추출
        if not content:
            content = soup.find("body")
        
        if not content:
            print(f"[tailwind] No content found for {url}")
            return None
        
        # 설명: 첫 번째 단락 또는 h1 다음 텍스트
        desc = ""
        h1 = content.find("h1")
        if h1:
            # h1 제목 포함
            desc = h1.get_text(strip=True)
            # h1 다음 p 태그 찾기
            next_p = h1.find_next("p")
            if next_p:
                desc += " " + next_p.get_text(strip=True)[:200]
        else:
            # h1 없으면 첫 p 태그
            p = content.find("p")
            desc = p.get_text(strip=True)[:200] if p else ""
        
        # 코드 예시: pre>code 블록 수집 (최대 3개)
        examples = []
        for pre in content.find_all("pre", limit=3):
            code = pre.find("code")
            if code:
                examples.append(code.get_text(strip=True)[:300])
        example_html = "\n".join(examples) if examples else ""
        
        # URL에서 slug 추출
        path = urlparse(url).path.rstrip("/")
        slug = path.split("/")[-1] or "index"
        
        # Tailwind 클래스 추출 (class="..." 패턴)
        classes = set()
        for tag in content.find_all(class_=True):
            for cls in tag.get("class", []):
                if cls and "-" in cls:  # Tailwind 스타일: bg-blue-500
                    classes.add(cls)
        
        # 주요 카테고리 추출 (URL 경로에서)
        category = "utility"
        if "/layout/" in url or "flex" in slug or "grid" in slug:
            category = "layout"
        elif "/spacing/" in url or "padding" in slug or "margin" in slug:
            category = "spacing"
        elif "/typography/" in url or "text" in slug or "font" in slug:
            category = "typography"
        elif "/backgrounds/" in url or "bg-" in slug:
            category = "backgrounds"
        elif "/borders/" in url or "border" in slug:
            category = "borders"
        
        return Document(
            page_content=desc,
            id=slug,
            metadata={
                "url": url,
                "source": "tailwind",
                "version": "latest",
                "section": category,
                "slug": slug,
                "description": desc,
                "example": example_html,
                "structure": json.dumps(sorted(list(classes))[:20], ensure_ascii=False),  # 주요 클래스 20개
                "horizontal_groups": json.dumps([], ensure_ascii=False),
                "keywords": [slug, "tailwind", category] + list(classes)[:10],
                "style_categories": [category, "tailwind"],
                "component": False,
            },
        )
    except Exception as e:
        print(f"[tailwind] parse failed {url}: {e}")
        import traceback
        traceback.print_exc()
        return None


async def crawl(*, outfile: str | None = None) -> Tuple[List[Document], str]:
    urls = load_sitemap()
    docs: List[Document] = []

    for url in urls:
        html = await fetch_html(url)
        if not html:
            continue
        d = extract_doc(url, html)
        if d:
            docs.append(d)

    version = "latest"

    if outfile:
        rows = []
        for d in docs:
            m = d.metadata
            rows.append({
                "id": d.id,
                "page_content": d.page_content,
                "url": m["url"],
                "source": m.get("source", "tailwind"),
                "version": m.get("version", version),
                "section": m.get("section", "docs"),
                "slug": m["slug"],
                "description": m.get("description", ""),
                "example": m.get("example", ""),
                "structure": m.get("structure", json.dumps([], ensure_ascii=False)),
                "horizontal_groups": m.get("horizontal_groups", json.dumps([], ensure_ascii=False)),
                "component": m.get("component", False),
                "style_categories": m.get("style_categories", ["docs"]),
                "keywords": json.dumps(m.get("keywords", []), ensure_ascii=False),
            })
        table = pa.Table.from_pylist(rows)
        pq.write_table(table, outfile)

    return docs, version
