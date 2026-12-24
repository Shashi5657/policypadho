"""All configuration in one place, read from backend/.env (like process.env + dotenv)."""

import os
from pathlib import Path

from dotenv import load_dotenv

BACKEND_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BACKEND_DIR / ".env")

DATABASE_URL = os.getenv(
    "DATABASE_URL", "postgresql://clausewise:clausewise@127.0.0.1:5433/clausewise"
)

LLM_PROVIDER = os.getenv("LLM_PROVIDER") or "groq"
LLM_MODEL = os.getenv("LLM_MODEL") or "openai/gpt-oss-20b"
# Used by itself when the first model reaches its usage limit. Same provider and key.
LLM_BACKUP_MODEL = os.getenv("LLM_BACKUP_MODEL") or ""
LLM_API_KEY = os.getenv("LLM_API_KEY") or ""
if LLM_PROVIDER == "gemini":
    # Its own line, so both keys can stay in .env and switching needs only LLM_PROVIDER and LLM_MODEL.
    LLM_API_KEY = os.getenv("GEMINI_API_KEY") or LLM_API_KEY
if LLM_PROVIDER == "ollama":
    LLM_API_KEY = "local"  # a local model needs no key
LLM_BASE_URL = os.getenv("LLM_BASE_URL") or ""  # only for a provider that llm.py does not list

EMBEDDING_MODEL = "BAAI/bge-small-en-v1.5"  # small, open, runs on this machine
MODEL_CACHE = BACKEND_DIR / ".model-cache"
MODEL_COPY = BACKEND_DIR / ".search-model"  # made by build.py, for hosts where nothing can be saved later

MAX_UPLOAD_BYTES = 4 * 1024 * 1024  # Vercel refuses requests above 4.5 MB
MAX_PAGES = 200
UPLOAD_LIFETIME_MINUTES = 60

# Limits on questions paid for by our own API key. A visitor's own key has no limit here.
FREE_QUESTIONS_VISITOR = 2   # per day, without an account
FREE_QUESTIONS_USER = 5      # per day, signed in
FREE_QUESTIONS_NETWORK = 20  # per day and IP address, in case cookies are cleared
FREE_QUESTIONS_TOTAL = int(os.getenv("FREE_QUESTIONS_TOTAL") or 60)  # per day, everybody together
FREE_UPLOADS_NETWORK = 10    # per day and IP address

# The header in which YOUR hosting platform puts the visitor's address, for example
# x-vercel-forwarded-for. A visitor can fake other headers, so none is trusted by default:
# then everybody counts as one network and shares the network limits.
CLIENT_IP_HEADER = os.getenv("CLIENT_IP_HEADER") or ""

SESSION_DAYS = 14
# Set PRODUCTION=1 where the site runs on https, so cookies are only sent over https.
PRODUCTION = os.getenv("PRODUCTION") == "1"
