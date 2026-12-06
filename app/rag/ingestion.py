"""Load synthetic historical incidents and Markdown runbooks."""

import json
import re
from pathlib import Path
from typing import Any

from app.core.config import INCIDENTS_FILE, RUNBOOKS_DIR


def load_incidents(path: Path = INCIDENTS_FILE) -> list[dict[str, Any]]:
    if not path.exists():
        raise FileNotFoundError(f"Incident file not found: {path}")

    raw_data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(raw_data, list):
        raise ValueError("Incident JSON must contain a list.")

    required = (
        "incident_id", "job_name", "failure_category", "error_code",
        "error_message", "root_cause", "resolution", "resolution_status",
        "runbook_id",
    )
    documents = []
    seen_ids = set()

    for incident in raw_data:
        if not isinstance(incident, dict):
            raise ValueError("Each incident must be a JSON object.")
        missing = [field for field in required if not incident.get(field)]
        if missing:
            raise ValueError(
                f"Incident {incident.get('incident_id', 'UNKNOWN')} is missing: {missing}"
            )

        incident_id = str(incident["incident_id"])
        if incident_id in seen_ids:
            raise ValueError(f"Duplicate incident_id: {incident_id}")
        seen_ids.add(incident_id)

        text = (
            f"Historical Incident: {incident_id}\n"
            f"Job Name: {incident['job_name']}\n"
            f"Failure Category: {incident['failure_category']}\n"
            f"Error Code: {incident['error_code']}\n"
            f"Error Message: {incident['error_message']}\n"
            f"Known Root Cause: {incident['root_cause']}\n"
            f"Previous Resolution: {incident['resolution']}\n"
            f"Resolution Status: {incident['resolution_status']}"
        )
        documents.append({
            "id": f"incident:{incident_id}",
            "text": text,
            "metadata": {
                "document_type": "incident",
                "source": path.name,
                "incident_id": incident_id,
                "job_name": str(incident["job_name"]),
                "failure_category": str(incident["failure_category"]),
                "error_code": str(incident["error_code"]),
                "runbook_id": str(incident["runbook_id"]),
            },
        })
    return documents


def extract_field(text: str, field_name: str) -> str:
    pattern = rf"^{re.escape(field_name)}\s*:\s*(.+?)\s*$"
    match = re.search(pattern, text, re.IGNORECASE | re.MULTILINE)
    if not match:
        raise ValueError(f"Could not find '{field_name}' in runbook.")
    return match.group(1).strip()


def load_runbooks(directory: Path = RUNBOOKS_DIR) -> list[dict[str, Any]]:
    if not directory.exists():
        raise FileNotFoundError(f"Runbooks directory not found: {directory}")
    files = sorted(directory.glob("*.md"))
    if not files:
        raise ValueError(f"No Markdown runbooks found in {directory}")

    documents = []
    seen_ids = set()
    for file_path in files:
        text = file_path.read_text(encoding="utf-8").strip()
        if not text:
            raise ValueError(f"Runbook is empty: {file_path.name}")
        runbook_id = extract_field(text, "Runbook ID")
        category = extract_field(text, "Failure Category")
        if runbook_id in seen_ids:
            raise ValueError(f"Duplicate runbook_id: {runbook_id}")
        seen_ids.add(runbook_id)
        documents.append({
            "id": f"runbook:{runbook_id}",
            "text": text,
            "metadata": {
                "document_type": "runbook",
                "source": file_path.name,
                "runbook_id": runbook_id,
                "failure_category": category,
            },
        })
    return documents


def load_knowledge_base() -> list[dict[str, Any]]:
    incidents = load_incidents()
    runbooks = load_runbooks()
    available_runbooks = {
        doc["metadata"]["runbook_id"] for doc in runbooks
    }
    for incident in incidents:
        linked_id = incident["metadata"]["runbook_id"]
        if linked_id not in available_runbooks:
            raise ValueError(
                f"{incident['id']} references missing runbook: {linked_id}"
            )
    return incidents + runbooks


if __name__ == "__main__":
    docs = load_knowledge_base()
    print("INGESTION COMPLETED SUCCESSFULLY")
    print("--------------------------------")
    print(f"Total documents: {len(docs)}")
    for doc in docs:
        meta = doc["metadata"]
        print(
            f"\nID: {doc['id']}\nType: {meta['document_type']}\n"
            f"Category: {meta['failure_category']}\n"
            f"Text length: {len(doc['text'])} characters"
        )
    print("\nAll documents are ready for embedding generation.")
