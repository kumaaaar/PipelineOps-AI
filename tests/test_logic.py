import pytest

from app.agent.logic import (
    CATEGORIES,
    CATEGORY_BY_CODE,
    classify_failure,
    classify_with_method,
    extract_error_lines,
    parse_key_value_lines,
    parse_record_counts,
    validate_llm_category,
)


def test_parse_key_value_lines():
    parsed = parse_key_value_lines("JOB_NAME: TEST_JOB\nERROR_CODE: DB_CONN_1001")
    assert parsed["JOB_NAME"] == "TEST_JOB"
    assert parsed["ERROR_CODE"] == "DB_CONN_1001"


def test_every_error_code_maps_to_a_known_category():
    assert set(CATEGORY_BY_CODE.values()) == set(CATEGORIES)


def test_error_code_beats_misleading_text():
    raw = "ERROR_CODE: DB_CONN_1001\nERROR: access denied"
    assert classify_with_method(raw) == ("database_connection", "error_code")


def test_keyword_classification_without_a_code():
    raw = "2026-12-02 ERROR ORA-00001: unique constraint violated"
    assert classify_with_method(raw) == ("duplicate_records", "keyword")


def test_ambiguous_log_is_unknown_instead_of_guessing():
    raw = "ERROR connection timeout\nERROR access denied"  # one phrase each -> tie
    assert classify_failure(raw) == "unknown"


def test_log_with_no_signal_is_unknown():
    assert classify_with_method("JOB_NAME: TEST\nSTATUS: FAILED") == ("unknown", "none")


@pytest.mark.parametrize("answer,expected", [
    ("disk_space", "disk_space"),
    ("Disk space.", "disk_space"),
    ("  Upstream-Dependency\n", "upstream_dependency"),
    ("unknown", "unknown"),
    ("I think it is schema_mismatch or data_quality", "unknown"),  # two labels -> do not guess
    ("something totally different", "unknown"),
])
def test_llm_answer_is_validated(answer, expected):
    assert validate_llm_category(answer) == expected


def test_extract_error_lines():
    lines = extract_error_lines("STARTED\nINFO: loading\nERROR: timeout\nCOMPLETED")
    assert lines == ["ERROR: timeout"]


def test_parse_record_counts_both_styles():
    assert parse_record_counts("terminated after loading 7500 of 10,000 expected records") == (7500, 10000)
    assert parse_record_counts("expected 12000 records but only loaded 11880") == (11880, 12000)
    assert parse_record_counts("no numbers here") is None
