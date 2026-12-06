"""Shared test setup. Tests never need Ollama: the LLM and the vector search are faked."""

import os
import tempfile
from pathlib import Path

# Point every database at a throw-away folder BEFORE the app is imported.
_TMP = Path(tempfile.mkdtemp(prefix="pipelineops_tests_"))
os.environ["SQLITE_PATH"] = str(_TMP / "app.sqlite3")
os.environ["CHECKPOINT_PATH"] = str(_TMP / "checkpoints.sqlite3")
os.environ["CHROMA_PATH"] = str(_TMP / "chroma")
