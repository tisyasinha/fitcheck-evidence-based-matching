from __future__ import annotations

import os
from pathlib import Path
from importlib.util import find_spec

ROOT_DIR = Path(__file__).resolve().parents[2]

def load_local_env() -> None:
    env_file = ROOT_DIR / ".env"
    if not env_file.exists():
        return
    for line in env_file.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        value = value.strip().strip("\"'")
        os.environ.setdefault(key.strip(), value)


load_local_env()
DATA_DIR = Path(os.getenv("FITCHECK_DATA_DIR", str(ROOT_DIR / "database" / "data"))).expanduser()
DATABASE_PATH = DATA_DIR / "fitcheck.sqlite3"
STATIC_DIR = ROOT_DIR / "frontend" / "static"

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "").strip()
OPENAI_CHAT_MODEL = os.getenv("OPENAI_CHAT_MODEL", "gpt-4o-mini").strip()
OPENAI_EMBEDDING_MODEL = os.getenv(
    "OPENAI_EMBEDDING_MODEL", "text-embedding-3-small"
).strip()
AI_SDK_AVAILABLE = find_spec("openai") is not None

