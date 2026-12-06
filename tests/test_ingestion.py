from app.agent.logic import CATEGORIES
from app.rag.ingestion import load_knowledge_base


def _docs(kind):
    return [d for d in load_knowledge_base() if d["metadata"]["document_type"] == kind]


def test_one_runbook_per_category():
    assert {d["metadata"]["failure_category"] for d in _docs("runbook")} == set(CATEGORIES)
    assert len(_docs("runbook")) == len(CATEGORIES)


def test_enough_incidents_in_every_category():
    for category in CATEGORIES:
        count = sum(d["metadata"]["failure_category"] == category for d in _docs("incident"))
        assert count >= 3, category


def test_each_incident_links_to_a_runbook_of_the_same_category():
    runbooks = {d["metadata"]["runbook_id"]: d["metadata"]["failure_category"] for d in _docs("runbook")}
    for incident in _docs("incident"):
        meta = incident["metadata"]
        assert runbooks[meta["runbook_id"]] == meta["failure_category"]
