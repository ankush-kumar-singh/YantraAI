from pathlib import Path

# ============================================================
# BASE PATHS
# ============================================================

BASE_DIR = Path(__file__).resolve().parent

DOCUMENTS_FOLDER = BASE_DIR / "documents"
CHROMA_PATH = BASE_DIR / "chroma_db"

DOCUMENTS_FOLDER.mkdir(parents=True, exist_ok=True)
CHROMA_PATH.mkdir(parents=True, exist_ok=True)


# ============================================================
# CHROMA
# ============================================================

COLLECTION_NAME = "yantra_documents"


# ============================================================
# OLLAMA
# ============================================================

OLLAMA_BASE_URL = "http://127.0.0.1:11434"

EMBEDDING_MODEL = "nomic-embed-text"

EXPECTED_EMBEDDING_DIMENSION = 768


# ============================================================
# RETRIEVAL
# ============================================================

TOP_K = 10
DISTANCE_THRESHOLD = 0.90


# ============================================================
# RERANKER
# ============================================================

RERANKER_MODEL = "BAAI/bge-reranker-base"

RERANK_TOP_N = 3
RERANK_SCORE_THRESHOLD = 0.01


# ============================================================
# CHUNKING
# ============================================================

MAX_WORDS_PER_CHUNK = 180


# ============================================================
# ROLE → ACCESSIBLE CATEGORIES
# ============================================================

ROLE_CATEGORY_ACCESS = {
    "admin": [
        "technical",
        "onsite",
        "common",
    ],
    "technical": [
        "technical",
        "common",
    ],
    "onsite": [
        "onsite",
        "common",
    ],
}