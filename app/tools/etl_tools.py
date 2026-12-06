"""Safe, local-only diagnostic tools for fictional ETL jobs."""

import json
from pathlib import Path
from typing import Any

from app.core.config import FIXTURES_DIR, INCIDENTS_FILE
from app.agent.logic import extract_error_lines, parse_record_counts


def get_mock_job_status(job_name: str) -> dict[str, Any]:
    """Read the status of a fictional job from a local JSON fixture."""
    path = FIXTURES_DIR / "job_status.json"
    if not path.exists():
        return {"job_name": job_name, "status": "UNKNOWN", "note": "No fixture file found."}
    records = json.loads(path.read_text(encoding="utf-8"))
    for record in records:
        if record.get("job_name", "").upper() == job_name.upper():
            return record
    return {
        "job_name": job_name,
        "status": "UNKNOWN",
        "note": "Job not found in synthetic status fixture.",
    }


def find_recent_incidents(job_name: str, category: str) -> list[dict[str, str]]:
    """Find matching synthetic historical incidents without querying production."""
    if not INCIDENTS_FILE.exists():
        return []
    records = json.loads(INCIDENTS_FILE.read_text(encoding="utf-8"))
    matches = []
    for record in records:
        same_job = record.get("job_name", "").upper() == job_name.upper()
        same_category = record.get("failure_category") == category
        if same_job or same_category:
            matches.append({
                "incident_id": record["incident_id"],
                "job_name": record["job_name"],
                "failure_category": record["failure_category"],
                "error_message": record["error_message"],
                "previous_resolution": record["resolution"],
                "runbook_id": record["runbook_id"],
            })
    return matches[:5]


def simulate_restart(job_name: str, approved: bool) -> dict[str, str]:
    """Simulate a retry. This function never calls a scheduler or real system."""
    if not approved:
        return {
            "status": "NOT_EXECUTED",
            "message": "Simulation was not run because human approval was not granted.",
        }
    return {
        "status": "SIMULATED",
        "message": (
            f"SIMULATION ONLY: a controlled retry for {job_name} was recorded. "
            "No real ETL job or scheduler was contacted."
        ),
    }


def inspect_log_tool(raw_log: str) -> dict[str, Any]:
    return {"error_lines": extract_error_lines(raw_log)}


def reconcile_counts(raw_log: str) -> dict[str, Any]:
    """Read-only check for partial loads: how many records are missing?

    It only reads numbers that are written in the log. It never queries a database.
    """
    counts = parse_record_counts(raw_log)
    if counts is None:
        return {
            "counts_found": False,
            "note": "The log does not state loaded/expected record counts. Compare source and target manually.",
        }
    loaded, expected = counts
    missing = expected - loaded
    return {
        "counts_found": True,
        "expected_records": expected,
        "loaded_records": loaded,
        "missing_records": missing,
        "loaded_percent": round(100 * loaded / expected, 1) if expected else None,
        "duplicate_risk": (
            "HIGH: a blind rerun may re-insert the records that were already committed."
            if 0 < loaded < expected
            else "Counts match or nothing was loaded; still verify the target table."
        ),
    }
