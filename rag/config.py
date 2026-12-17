import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DOCS_DIR = ROOT / "documents"
MANIFEST = DOCS_DIR / "manifest.json"   # you fill this in by hand; see README
DATA_DIR = ROOT / os.environ.get("RAG_DATA", "data")   # extracted pages, chunks, indexes (override per experiment)
TRACE_DIR = ROOT / "traces"

OLLAMA = "http://localhost:11434"
EMBED_MODEL = "nomic-embed-text"
# nomic-embed-text expects task prefixes
DOC_PREFIX = "search_document: "
QUERY_PREFIX = "search_query: "

TOP_K = 5
RRF_K = 60
MAX_CHUNK_CHARS = int(os.environ.get("RAG_MAX_CHUNK", 3000))       # ~750 tokens; long sections are split on paragraph boundaries

# Abstain gate. These are PLACEHOLDERS until calibrated on the question set
# (python -m rag.eval calibrate). Do not trust them before that.
MIN_DENSE_COS = 0.0
MIN_BM25 = 0.0
