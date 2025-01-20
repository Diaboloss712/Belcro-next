from typing import List
from tqdm import tqdm
import json
import hashlib

from langchain_core.documents import Document
from langchain_openai import OpenAIEmbeddings
from langchain_pinecone import PineconeVectorStore

from backend.core import config as CFG

def _chunk_document(doc: Document, chunk_size: int = 1800, overlap: int = 300) -> List[Document]:
    """
    Structure-aware chunking. Includes example HTML and any extracted structure
    signals to help the retriever. Returns chunks as Documents; IDs are assigned
    later deterministically per chunk to ensure idempotent upserts.
    """
    base = (doc.page_content or "").strip()
    struct = doc.metadata.get("structure", "")
    html   = doc.metadata.get("example", "")
    if isinstance(struct, (list, dict)):
        try:
            struct = json.dumps(struct, ensure_ascii=False)
        except Exception:
            struct = str(struct)
    full   = f"{base}\n\nStructure: {struct}\n\nExample:\n{html}"

    chunks: List[Document] = []
    start = 0
    while start < len(full):
        end = start + chunk_size
        segment = full[start:end].strip()
        if not segment:
            break
        chunks.append(Document(
            page_content=segment,
            metadata=doc.metadata
        ))
        start += max(1, chunk_size - overlap)
    return chunks

def _sanitize_metadata(md: dict) -> dict:
    """Ensure metadata contains only JSON-serializable primitives and lists."""
    result = {}
    for k, v in (md or {}).items():
        try:
            # Primitive types
            if isinstance(v, (str, int, float, bool)) or v is None:
                result[k] = v
                continue

            # Numpy types and arrays
            try:
                import numpy as np  # local import to avoid hard dep at import time
                if isinstance(v, (np.integer,)):
                    result[k] = int(v)
                    continue
                if isinstance(v, (np.floating,)):
                    result[k] = float(v)
                    continue
                if isinstance(v, (np.ndarray,)):
                    v = v.tolist()
            except Exception:
                # numpy may not be present or type check failed; ignore
                pass

            # Lists/Tuples/Sets -> list of primitives
            if isinstance(v, (list, tuple, set)):
                safe_list = []
                for item in v:
                    if isinstance(item, (str, int, float, bool)) or item is None:
                        safe_list.append(item)
                    else:
                        safe_list.append(str(item))
                result[k] = safe_list
                continue

            # Dicts -> json dumps
            if isinstance(v, dict):
                result[k] = json.dumps(v, ensure_ascii=False)
                continue

            # Fallback to string
            result[k] = str(v)
        except Exception:
            # As last resort, stringify
            result[k] = str(v)
    return result


def _deterministic_chunk_id(md: dict, chunk_content: str, idx: int) -> str:
    """
    Build a deterministic ID using stable metadata fields to avoid duplicates in Pinecone.
    """
    src = str(md.get("source", "unknown")).lower()
    ver = str(md.get("version", "0")).lower()
    section = str(md.get("section", "")).lower()
    slug = str(md.get("slug", "")).lower()
    base = f"{src}|{ver}|{section}|{slug}|{idx}|{hashlib.sha256(chunk_content.encode('utf-8')).hexdigest()[:16]}"
    return hashlib.sha256(base.encode("utf-8")).hexdigest()

def embvector(docs: List[Document], *, namespace: str, index_name: str | None = None):
    """Embed and upsert with deterministic IDs to prevent duplicates."""
    index_name = index_name or CFG.PINE_INDEX
    chunked_docs = [chunk for doc in docs for chunk in _chunk_document(doc)]

    emb = OpenAIEmbeddings(model=CFG.OPENAI_EMBED_MODEL, api_key=CFG.OPENAI_API_KEY)
    store = PineconeVectorStore(
        index_name=index_name,
        embedding=emb,
        namespace=namespace
    )

    batch = 32
    for i in tqdm(range(0, len(chunked_docs), batch), desc=f"Pinecone upsert ({namespace})"):
        sub = chunked_docs[i:i + batch]
        ids = [
            _deterministic_chunk_id(doc.metadata or {}, doc.page_content, i + j)
            for j, doc in enumerate(sub)
        ]
        docs_batch = [
            Document(
                page_content=doc.page_content,
                metadata=_sanitize_metadata(doc.metadata or {})
            )
            for doc in sub
        ]
        # Upsert with deterministic IDs
        store.add_documents(docs_batch, ids=ids)

    return store.as_retriever(
        search_type="mmr",
        search_kwargs={"k": 3},
        namespace=namespace
    )
