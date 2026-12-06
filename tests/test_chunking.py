from app.rag.chunking import chunk_documents, split_document
from app.rag.ingestion import load_runbooks


def test_chunking_preserves_metadata_and_creates_unique_ids():
    document = {
        "id": "incident:TEST",
        "text": "word " * 400,
        "metadata": {"document_type": "incident", "failure_category": "test"},
    }
    chunks = split_document(document, chunk_size=100, overlap=20)
    assert len(chunks) > 1
    assert len({chunk["id"] for chunk in chunks}) == len(chunks)
    assert all(chunk["metadata"]["failure_category"] == "test" for chunk in chunks)


def test_empty_document_returns_no_chunks():
    assert split_document({"id": "empty", "text": "  ", "metadata": {}}) == []


def test_runbooks_split_by_section_and_every_chunk_names_its_runbook():
    runbooks = load_runbooks()
    chunks = chunk_documents(runbooks)
    assert len(chunks) > len(runbooks) * 3  # several sections per runbook
    for chunk in chunks:
        meta = chunk["metadata"]
        assert meta["runbook_id"] in chunk["text"]       # context travels with the chunk
        assert meta["failure_category"] in chunk["text"]
        assert "section" in meta
    assert len({c["id"] for c in chunks}) == len(chunks)


def test_safety_checks_section_is_its_own_chunk():
    chunks = chunk_documents(load_runbooks())
    safety = [c for c in chunks if c["metadata"]["section"] == "Safety Checks"]
    assert len(safety) == len(load_runbooks())
