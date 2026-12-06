"""ChromaDB persistence with embeddings generated locally by Ollama."""

from typing import Any

from app.core import llm
from app.core.config import CHROMA_COLLECTION, CHROMA_PATH
from app.rag.chunking import chunk_documents
from app.rag.ingestion import load_knowledge_base


def get_collection():
    import chromadb

    CHROMA_PATH.mkdir(parents=True, exist_ok=True)
    client = chromadb.PersistentClient(path=str(CHROMA_PATH))
    return client.get_or_create_collection(
        name=CHROMA_COLLECTION,
        metadata={"hnsw:space": "cosine"},
    )


def embed_texts(texts: list[str]) -> list[list[float]]:
    return llm.embed(texts)


def index_knowledge_base() -> dict[str, int]:
    source_documents = load_knowledge_base()
    chunks = chunk_documents(source_documents)
    if not chunks:
        raise ValueError("No text chunks were created from the knowledge base.")

    collection = get_collection()

    # Remove previous bundled incident/runbook chunks so edits do not leave stale
    # chunk IDs behind. Keep human-reviewed resolved incidents in the collection.
    existing = collection.get(include=["metadatas"])
    existing_ids = existing.get("ids", [])
    existing_metadata = existing.get("metadatas", [])
    stale_ids = [
        doc_id
        for doc_id, metadata in zip(existing_ids, existing_metadata)
        if (metadata or {}).get("document_type") in {"incident", "runbook"}
    ]
    if stale_ids:
        collection.delete(ids=stale_ids)

    batch_size = 16
    for start in range(0, len(chunks), batch_size):
        batch = chunks[start:start + batch_size]
        embeddings = embed_texts([item["text"] for item in batch])
        collection.upsert(
            ids=[item["id"] for item in batch],
            documents=[item["text"] for item in batch],
            metadatas=[item["metadata"] for item in batch],
            embeddings=embeddings,
        )

    return {
        "source_documents": len(source_documents),
        "chunks_indexed": len(chunks),
        "collection_count": collection.count(),
    }


def search_knowledge(
    query: str,
    failure_category: str | None = None,
    top_k: int = 3,
    use_filter: bool = True,
) -> list[dict[str, Any]]:
    """Find the top_k most similar chunks.

    use_filter=True restricts the search to chunks of the same failure category
    (cheap and precise when the classification is right). The evaluation script
    switches it off to measure how good plain semantic search is on its own.
    """
    collection = get_collection()
    if collection.count() == 0:
        return []

    query_embedding = embed_texts([query])[0]
    query_args: dict[str, Any] = {
        "query_embeddings": [query_embedding],
        "n_results": min(top_k, collection.count()),
        "include": ["documents", "metadatas", "distances"],
    }
    if use_filter and failure_category and failure_category != "unknown":
        query_args["where"] = {"failure_category": failure_category}

    result = collection.query(**query_args)
    ids = (result.get("ids") or [[]])[0]
    documents = (result.get("documents") or [[]])[0]
    metadatas = (result.get("metadatas") or [[]])[0]
    distances = (result.get("distances") or [[]])[0]

    # If a metadata filter is too restrictive, retry the semantic search without it.
    if not ids and "where" in query_args:
        query_args.pop("where")
        result = collection.query(**query_args)
        ids = (result.get("ids") or [[]])[0]
        documents = (result.get("documents") or [[]])[0]
        metadatas = (result.get("metadatas") or [[]])[0]
        distances = (result.get("distances") or [[]])[0]

    return [
        {
            "id": ids[i],
            "text": documents[i],
            "metadata": metadatas[i] or {},
            "distance": distances[i] if i < len(distances) else None,
        }
        for i in range(len(ids))
    ]


def add_resolved_incident(
    incident_id: str,
    failure_category: str,
    job_name: str,
    confirmed_root_cause: str,
    confirmed_resolution: str,
    reviewer_name: str,
) -> None:
    text = (
        f"Human-reviewed resolved incident {incident_id}.\n"
        f"Job: {job_name}.\n"
        f"Failure category: {failure_category}.\n"
        f"Confirmed root cause: {confirmed_root_cause}.\n"
        f"Confirmed resolution: {confirmed_resolution}."
    )
    metadata = {
        "document_type": "resolved_incident",
        "source": "sqlite_human_review",
        "incident_id": incident_id,
        "failure_category": failure_category,
        "job_name": job_name or "UNKNOWN",
        "reviewer_name": reviewer_name or "Not provided",
    }
    vector = embed_texts([text])[0]
    collection = get_collection()
    collection.upsert(
        ids=[f"resolved:{incident_id}"],
        documents=[text],
        metadatas=[metadata],
        embeddings=[vector],
    )


def knowledge_stats() -> dict[str, int]:
    collection = get_collection()
    return {"collection_count": collection.count()}
