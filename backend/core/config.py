import json, pathlib, os, re, functools, requests
from dotenv import load_dotenv

load_dotenv()

# Provider API keys
UPSTAGE_API_KEY=os.getenv("UPSTAGE_API_KEY")
OPENAI_API_KEY=os.getenv("OPENAI_API_KEY")
PINECONE_API_KEY=os.getenv("PINECONE_API_KEY")
META = pathlib.Path("data/meta.json")
# Use a new index name to avoid dimension conflicts with legacy (Upstage=4096)
PINE_INDEX = os.getenv("PINE_INDEX", "belcro-openai")

# Default model names (OpenAI)
OPENAI_CHAT_MODEL = os.getenv("OPENAI_CHAT_MODEL", "gpt-4o-mini")
OPENAI_EMBED_MODEL = os.getenv("OPENAI_EMBED_MODEL", "text-embedding-3-small")

# Clova (evaluation LLM) optional settings
CLOVA_API_KEY = os.getenv("CLOVA_API_KEY")
CLOVA_API_URL = os.getenv("CLOVA_API_URL")  # e.g., https://clovastudio.apigw.ntruss.com/... endpoint
CLOVA_MODEL = os.getenv("CLOVA_MODEL", "clova-default")
NCP_APIGW_API_KEY = os.getenv("NCP_APIGW_API_KEY")

def _meta_version() -> str | None:
    if META.is_file():
        try:
            return json.loads(META.read_text())["doc_version"]
        except Exception:
            pass
    return None

@functools.lru_cache(maxsize=1)
def detect_latest_version() -> str:
    xml = requests.get("https://getbootstrap.com/sitemap-0.xml", timeout=10).text
    m = re.search(r"/docs/(\d+\.\d+)/", xml)
    return m.group(1) if m else "5.3"

COMPONENTS: list[str] | None = None
