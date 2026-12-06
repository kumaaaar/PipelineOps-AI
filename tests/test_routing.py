from app.agent.routing import after_llm_classify, after_parse, after_tools


def test_known_category_skips_the_llm():
    assert after_parse({"failure_category": "disk_space"}) == "run_diagnostic_tools"


def test_unknown_category_asks_the_llm():
    assert after_parse({"failure_category": "unknown"}) == "llm_classify"
    assert after_parse({}) == "llm_classify"


def test_llm_still_unknown_escalates():
    assert after_llm_classify({"failure_category": "unknown"}) == "escalate"


def test_llm_success_continues():
    assert after_llm_classify({"failure_category": "schema_mismatch"}) == "run_diagnostic_tools"


def test_only_partial_loads_get_the_reconcile_tool():
    assert after_tools({"failure_category": "partial_data_load"}) == "reconcile_counts"
    assert after_tools({"failure_category": "disk_space"}) == "retrieve_knowledge"
