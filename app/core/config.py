"""Central configuration. Every setting can be overridden from the .env file."""

import os
from pathlib import Path

from dotenv import load_dotenv

ROOT_DIR = Path(__file__).resolve().parents[2]
load_dotenv(ROOT_DIR / ".env")

DATA_DIR = ROOT_DIR / "data"
INCIDENTS_FILE = DATA_DIR / "incidents" / "incidents.json"
RUNBOOKS_DIR = DATA_DIR / "runbooks"
FIXTURES_DIR = DATA_DIR / "fixtures"
SAMPLE_LOGS_DIR = DATA_DIR / "sample_logs"
EVAL_DIR = ROOT_DIR / "evaluation"

CHROMA_PATH = ROOT_DIR / os.getenv("CHROMA_PATH", "data/chroma_db")
SQLITE_PATH = ROOT_DIR / os.getenv("SQLITE_PATH", "data/pipelineops.sqlite3")
CHECKPOINT_PATH = ROOT_DIR / os.getenv(
    "CHECKPOINT_PATH", "data/langgraph_checkpoints.sqlite3"
)

OLLAMA_HOST = os.getenv("OLLAMA_HOST", "http://127.0.0.1:11434")
CHAT_MODEL = os.getenv("CHAT_MODEL", "llama3.2:1b")
EMBED_MODEL = os.getenv("EMBED_MODEL", "nomic-embed-text")
API_BASE_URL = os.getenv("API_BASE_URL", "http://127.0.0.1:8000")
CHROMA_COLLECTION = "pipelineops_knowledge"

# How many knowledge chunks the agent reads before writing a diagnosis.
RETRIEVAL_TOP_K = int(os.getenv("RETRIEVAL_TOP_K", "3"))
