import json

from app.agent.classifier import classify
from app.agent.logic import CATEGORIES
from app.core.config import EVAL_DIR
from app.rag.ingestion import load_incidents, load_runbooks

CASES = json.loads((EVAL_DIR / "test_cases.json").read_text(encoding="utf-8"))


def test_eval_set_is_well_formed():
    ids = [c["case_id"] for c in CASES]
    assert len(ids) == len(set(ids))
    runbook_ids = {d["metadata"]["runbook_id"] for d in load_runbooks()}
    for case in CASES:
        assert case["expected_category"] in (*CATEGORIES, "unknown")
        if case["expected_category"] == "unknown":
            assert case["expected_runbook_id"] is None
        else:
            assert case["expected_runbook_id"] in runbook_ids


def test_eval_logs_are_not_copied_from_the_knowledge_base():
    kb_messages = {d["text"].split("Error Message: ")[1].split("\n")[0] for d in load_incidents()}
    for case in CASES:
        for message in kb_messages:
            assert message not in case["raw_log"], case["case_id"]


def test_rules_handle_coded_and_clear_cases_and_do_not_force_out_of_scope_ones():
    for case in CASES:
        if case["group"] in ("coded", "no_code_clear", "out_of_scope"):
            predicted, _ = classify(case["raw_log"], use_llm=False)
            assert predicted == case["expected_category"], case["case_id"]
