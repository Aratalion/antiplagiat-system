from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
DB_PATH = DATA_DIR / "antiplagiat.db"
REPORTS_DIR = DATA_DIR / "reports"
UPLOADS_DIR = DATA_DIR / "uploads"

REPORTS_DIR.mkdir(parents=True, exist_ok=True)
UPLOADS_DIR.mkdir(parents=True, exist_ok=True)

LEXICAL_THRESHOLD = 0.24
SHINGLE_THRESHOLD = 0.18
SEMANTIC_THRESHOLD = 0.72
SEGMENT_SIZE_WORDS = 90
SEGMENT_OVERLAP_WORDS = 30
TOP_K_CANDIDATES = 8
DEFAULT_EMBEDDING_MODEL = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
