from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

APP_ROOT = Path(__file__).resolve().parents[2]
load_dotenv(APP_ROOT / ".env")
MONOREPO_SOFTWARE = APP_ROOT.parent
PHASE2_ROOT = Path(os.environ.get("IVA_PHASE2_ROOT") or MONOREPO_SOFTWARE / "phase2_voice_demo")
DEFAULT_OIDO_ROOT = APP_ROOT / "vendor" / "oido"
if not DEFAULT_OIDO_ROOT.is_dir():
    DEFAULT_OIDO_ROOT = MONOREPO_SOFTWARE / "vendor" / "oido"
OIDO_SOURCE_ROOT = Path(os.environ.get("IVA_OIDO_SOURCE_ROOT") or DEFAULT_OIDO_ROOT)
DATA_ROOT = APP_ROOT / "data"
DOCS_ROOT = DATA_ROOT / "documents"
INDEX_ROOT = DATA_ROOT / "indexes"
DB_ROOT = DATA_ROOT / "database"
RECORDINGS_ROOT = DATA_ROOT / "recordings"
REPORTS_ROOT = DATA_ROOT / "reports"
MODEL_CACHE = DATA_ROOT / "models" / "fastembed"
PIPER_MODEL = DATA_ROOT / "models" / "piper" / "en_US-ljspeech-medium.onnx"
DB_PATH = Path(os.environ.get("IVA_DB_PATH", str(DB_ROOT / "industrial_assistant.sqlite3")))
QWEN_MODEL = Path(os.environ.get("IVA_QWEN_MODEL") or PHASE2_ROOT / "models" / "Qwen3-0.6B-Q4_K_M.gguf")
LLAMA_SERVER = Path(os.environ.get("IVA_LLAMA_SERVER") or PHASE2_ROOT / "runtime" / "llama-server.exe")
OIDO_BIN = Path(os.environ.get("IVA_OIDO_BIN") or APP_ROOT / "bin" / "tasr_cli.exe")
OIDO_MODEL = Path(os.environ.get("IVA_OIDO_MODEL") or OIDO_SOURCE_ROOT / "models" / "nemo8.tnm")
EMBEDDING_MODEL = os.environ.get("IVA_EMBEDDING_MODEL", "sentence-transformers/all-MiniLM-L6-v2")
LLM_URL = "http://127.0.0.1:8089"
HOST = os.environ.get("IVA_HOST", "127.0.0.1")
PORT = int(os.environ.get("IVA_PORT", "8770"))
MAX_UPLOAD_BYTES = 32 * 1024 * 1024
KEEP_RECORDINGS = os.environ.get("IVA_KEEP_RECORDINGS", "1").strip().lower() not in {"0","false","no"}

for directory in (DOCS_ROOT / "imported", INDEX_ROOT, DB_ROOT, RECORDINGS_ROOT, REPORTS_ROOT, MODEL_CACHE):
    directory.mkdir(parents=True, exist_ok=True)
