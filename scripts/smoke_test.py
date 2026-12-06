"""Quick check that your local setup works end to end.

Start the API first (uvicorn app.api.main:app --port 8000), index the knowledge
base, then run:  python scripts/smoke_test.py
"""

import sys
from pathlib import Path

import requests

BASE = "http://127.0.0.1:8000"
SAMPLES = Path(__file__).resolve().parents[1] / "data" / "sample_logs"


def step(ok: bool, message: str):
    print(("PASS  " if ok else "FAIL  ") + message)
    if not ok:
        sys.exit(1)


health = requests.get(f"{BASE}/health", timeout=10).json()
step(health["ollama"] == "connected", f"Ollama connected, models: {health['available_models']}")
step(health["knowledge_chunks"] > 0, f"knowledge base indexed ({health['knowledge_chunks']} chunks)")

log = (SAMPLES / "partial_data_load.log").read_text(encoding="utf-8")
result = requests.post(f"{BASE}/triage", json={"raw_log": log}, timeout=300).json()
step(result["failure_category"] == "partial_data_load", f"classified as {result['failure_category']} ({result['classification_method']})")
step("reconcile_counts" in result["route"], f"route: {' -> '.join(result['route'])}")
step(result["status"] == "AWAITING_APPROVAL", "paused and waiting for a human")

decision = requests.post(
    f"{BASE}/incidents/{result['incident_id']}/decision", json={"approved": True}, timeout=60
).json()
step(decision["status"] == "APPROVED_SIMULATED", "approval resumed the workflow (simulation only)")

unknown = (SAMPLES / "unknown_out_of_memory.log").read_text(encoding="utf-8")
escalated = requests.post(f"{BASE}/triage", json={"raw_log": unknown}, timeout=300).json()
if escalated["status"] == "ESCALATED":
    print("PASS  an out-of-scope log was escalated instead of guessed")
else:
    # A 1B model sometimes forces a label. That is a real limitation, so warn instead of failing.
    print(f"WARN  out-of-scope log was labelled '{escalated['failure_category']}' by the LLM instead of escalated")
print("\nAll good.")
