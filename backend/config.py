"""Central application configuration."""

import os
from pathlib import Path


BACKEND_DIR = Path(__file__).resolve().parent

EMBEDDING_MODEL = os.getenv(
    "EMBEDDING_MODEL",
    "sentence-transformers/all-MiniLM-L6-v2",
)
CHROMA_DB_PATH_RAW = os.getenv("CHROMA_DB_PATH", "chroma_db")
CHROMA_DB_PATH = str(
    (BACKEND_DIR / CHROMA_DB_PATH_RAW).resolve()
    if not os.path.isabs(CHROMA_DB_PATH_RAW)
    else Path(CHROMA_DB_PATH_RAW).resolve()
)
CHROMA_COLLECTION = os.getenv("CHROMA_COLLECTION", "document_collection")
MAX_UPLOAD_BYTES = int(os.getenv("MAX_UPLOAD_BYTES", str(15 * 1024 * 1024)))
CHUNK_SIZE = int(os.getenv("CHUNK_SIZE", "500"))
CHUNK_OVERLAP = int(os.getenv("CHUNK_OVERLAP", "100"))
DEFAULT_TOP_K = int(os.getenv("DEFAULT_TOP_K", "5"))
# This is a conservative starting point, not a universal quality score. Calibrate
# it against the labelled collection whenever the embedding model or chunking changes.
DEFAULT_MAX_DISTANCE = float(os.getenv("DEFAULT_MAX_DISTANCE", "0.80"))
CORS_ORIGINS = [
    origin.strip()
    for origin in os.getenv(
        "CORS_ORIGINS",
        "http://localhost:5173,http://127.0.0.1:5173",
    ).split(",")
    if origin.strip()
]
