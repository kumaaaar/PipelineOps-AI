from app.agent.policy import ESCALATION_ACTION, PROPOSED_ACTIONS, propose_action
from app.agent.logic import CATEGORIES
from app.tools.etl_tools import (
    find_recent_incidents,
    get_mock_job_status,
    reconcile_counts,
    simulate_restart,
)


def test_mock_job_status_reads_fixture():
    assert get_mock_job_status("CUSTOMER_DAILY_LOAD")["status"] == "FAILED"


def test_unknown_job_is_reported_not_invented():
    assert get_mock_job_status("NO_SUCH_JOB")["status"] == "UNKNOWN"


def test_restart_simulation_requires_approval():
    rejected = simulate_restart("TEST_JOB", approved=False)
    approved = simulate_restart("TEST_JOB", approved=True)
    assert rejected["status"] == "NOT_EXECUTED"
    assert approved["status"] == "SIMULATED"
    assert "No real ETL job" in approved["message"]


def test_historical_incident_tool_returns_matching_category():
    records = find_recent_incidents("UNKNOWN_JOB", "database_connection")
    assert records
    assert all(item["failure_category"] == "database_connection" for item in records)


def test_reconcile_counts_reports_missing_records_and_risk():
    result = reconcile_counts("Pipeline terminated after loading 7500 of 10000 expected records")
    assert result["missing_records"] == 2500
    assert result["loaded_percent"] == 75.0
    assert result["duplicate_risk"].startswith("HIGH")


def test_reconcile_counts_without_numbers_says_so():
    assert reconcile_counts("load failed")["counts_found"] is False


def test_every_category_has_a_proposed_action():
    assert set(PROPOSED_ACTIONS) == set(CATEGORIES)


def test_unknown_category_proposes_escalation_only():
    assert propose_action("unknown", "JOB") == ESCALATION_ACTION


def test_risky_categories_never_propose_a_blind_retry():
    for category in ("partial_data_load", "duplicate_records", "permission_failure", "schema_mismatch"):
        assert "Do not" in propose_action(category, "JOB")
