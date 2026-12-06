"""Plain-Python rules: parsing, classification and counting.

No AI in this file on purpose. Rules are fast, free and predictable, so they go
first. The LLM is only asked when the rules are unsure (see graph.py).
"""

import re
from typing import Any

CATEGORIES = (
    "database_connection",
    "missing_source_file",
    "schema_mismatch",
    "permission_failure",
    "partial_data_load",
    "duplicate_records",
    "disk_space",
    "upstream_dependency",
    "data_quality",
)

# Strongest signal: the error code printed by the (fictional) ETL tool.
CATEGORY_BY_CODE = {
    "DB_CONN_1001": "database_connection",
    "SRC_FILE_2001": "missing_source_file",
    "SCHEMA_3001": "schema_mismatch",
    "PERM_4001": "permission_failure",
    "PARTIAL_5001": "partial_data_load",
    "DUP_6001": "duplicate_records",
    "DISK_7001": "disk_space",
    "DEP_8001": "upstream_dependency",
    "DQ_9001": "data_quality",
}

# Second signal: phrases that appear in real-world logs when there is no code.
KEYWORDS = {
    "database_connection": (
        "connection timeout", "connection refused", "connect timeout", "database connection",
        "could not connect to", "unable to connect", "connection reset by peer",
        "ora-12170", "ora-12541", "tns:",
    ),
    "missing_source_file": (
        "file not found", "no such file", "filenotfounderror", "source file missing",
        "input file not found", "file is missing", "no files found",
    ),
    "schema_mismatch": (
        "datatype mismatch", "schema mismatch", "unexpected column", "column not found",
        "invalid column", "type mismatch", "expected decimal but received",
        "column count mismatch", "ora-00904",
    ),
    "permission_failure": (
        "access denied", "permission denied", "unauthorized", "insufficient privileges",
        "login failed", "not authorized", "authentication failed", "403 forbidden", "ora-01031",
    ),
    "partial_data_load": (
        "partial data load", "record count mismatch", "incomplete records",
        "terminated after loading", "row count mismatch", "loaded only",
    ),
    "duplicate_records": (
        "duplicate key", "unique constraint", "duplicate record", "duplicate rows",
        "primary key violation", "ora-00001",
    ),
    "disk_space": (
        "no space left", "disk full", "out of disk", "quota exceeded",
        "tablespace is full", "ora-01653", "insufficient storage",
    ),
    "upstream_dependency": (
        "upstream job", "dependency not met", "waiting for dependency", "predecessor",
        "dependency wait", "upstream dependency", "prerequisite job",
    ),
    "data_quality": (
        "null value", "not null constraint", "invalid date", "validation failed",
        "data quality", "out of range", "malformed", "ora-01400", "rejected rows",
    ),
}


def parse_key_value_lines(raw_log: str) -> dict[str, str]:
    """Turn 'KEY: value' lines into a dict. Other lines are ignored."""
    parsed: dict[str, str] = {}
    for line in raw_log.splitlines():
        if ":" not in line:
            continue
        key, value = line.split(":", 1)
        key = key.strip().upper().replace(" ", "_")
        value = value.strip()
        if key and value:
            parsed[key] = value
    return parsed


def classify_with_method(
    raw_log: str, parsed: dict[str, str] | None = None
) -> tuple[str, str]:
    """Return (category, method). method is error_code, keyword or none.

    Keyword matching counts phrases per category. If two categories tie, the log
    is ambiguous, so we return 'unknown' and let the LLM (or a human) decide.
    """
    parsed = parsed if parsed is not None else parse_key_value_lines(raw_log)
    error_code = parsed.get("ERROR_CODE", "").upper()
    if error_code in CATEGORY_BY_CODE:
        return CATEGORY_BY_CODE[error_code], "error_code"

    text = raw_log.lower()
    scores = {
        category: sum(phrase in text for phrase in phrases)
        for category, phrases in KEYWORDS.items()
    }
    best = max(scores.values())
    if best == 0:
        return "unknown", "none"
    winners = [c for c, s in scores.items() if s == best]
    if len(winners) > 1:
        return "unknown", "none"
    return winners[0], "keyword"


def classify_failure(raw_log: str, parsed: dict[str, str] | None = None) -> str:
    return classify_with_method(raw_log, parsed)[0]


def validate_llm_category(answer: str) -> str:
    """Accept the LLM's answer only if it is exactly one known label.

    Small models ramble. We look for a known label in the reply; if there is not
    exactly one, we treat the answer as 'unknown' instead of guessing.
    """
    cleaned = answer.lower().replace("-", "_").replace(" ", "_")
    found = [c for c in CATEGORIES if c in cleaned]
    return found[0] if len(found) == 1 else "unknown"


def extract_error_lines(raw_log: str) -> list[str]:
    patterns = ("error", "failed", "failure", "exception", "denied", "timeout", "fatal")
    return [
        line.strip()
        for line in raw_log.splitlines()
        if any(pattern in line.lower() for pattern in patterns)
    ]


_COUNT_PATTERNS = (
    re.compile(r"(?:loaded|loading)\s+([\d,]+)\s+of\s+([\d,]+)", re.IGNORECASE),
    re.compile(r"expected[^\d]{0,15}([\d,]+)[^\d]{1,40}(?:loaded|written|inserted)[^\d]{0,15}([\d,]+)", re.IGNORECASE),
)


def parse_record_counts(raw_log: str) -> tuple[int, int] | None:
    """Find (loaded, expected) record counts in a log, if the log states them."""
    for index, pattern in enumerate(_COUNT_PATTERNS):
        match = pattern.search(raw_log)
        if match:
            first, second = (int(g.replace(",", "")) for g in match.groups())
            # pattern 0 reads 'loaded X of Y'; pattern 1 reads 'expected Y ... loaded X'
            return (first, second) if index == 0 else (second, first)
    return None


def build_incident_summary(raw_log: str) -> dict[str, Any]:
    parsed = parse_key_value_lines(raw_log)
    category, method = classify_with_method(raw_log, parsed)
    return {
        "parsed_fields": parsed,
        "job_name": parsed.get("JOB_NAME", "UNKNOWN"),
        "error_code": parsed.get("ERROR_CODE", "UNKNOWN"),
        "failure_category": category,
        "classification_method": method,
        "error_lines": extract_error_lines(raw_log),
    }


def build_retrieval_query(raw_log: str, category: str, error_code: str, job_name: str) -> str:
    """The text we embed to search the knowledge base (shared with the evaluation script)."""
    return (
        f"ETL failure {category}. Error code {error_code}. Job {job_name}.\n{raw_log}"
    )
