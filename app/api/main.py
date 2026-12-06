"""FastAPI backend for PipelineOps AI."""

import os
import sqlite3
from contextlib import asynccontextmanager
from uuid import uuid4

# LangGraph checkpoint security guidance: use strict MessagePack deserialisation.
os.environ.setdefault("LANGGRAPH_STRICT_MSGPACK", "true")

from fastapi import FastAPI, HTTPException
from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.types import Command
from pydantic import BaseModel, Field

from app.agent.graph import build_graph
from app.core import llm
from app.core.config import CHECKPOINT_PATH, CHAT_MODEL, EMBED_MODEL
from app.database.repository import (
    get_incident,
    initialize_database,
    list_incidents,
    save_resolution,
    save_triage,
)
from app.rag.vector_store import (
    add_resolved_incident,
    index_knowledge_base,
    knowledge_stats,
)


class TriageRequest(BaseModel):
    raw_log: str = Field(min_length=10, max_length=20000)


class DecisionRequest(BaseModel):
    approved: bool
    reviewer_note: str = Field(default="", max_length=1000)


class ResolutionRequest(BaseModel):
    confirmed_root_cause: str = Field(min_length=5, max_length=2000)
    confirmed_resolution: str = Field(min_length=5, max_length=2000)
    reviewer_name: str = Field(default="Human reviewer", max_length=100)


@asynccontextmanager
async def lifespan(app: FastAPI):
    initialize_database()
    CHECKPOINT_PATH.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(str(CHECKPOINT_PATH), check_same_thread=False)
    checkpointer = SqliteSaver(connection)
    checkpointer.setup()
    app.state.graph = build_graph(checkpointer)
    app.state.checkpoint_connection = connection
    yield
    connection.close()


app = FastAPI(
    title="PipelineOps AI API",
    description="Local synthetic ETL incident triage copilot. Restart operations are simulated only.",
    version="2.0.0",
    lifespan=lifespan,
)


@app.get("/health")
def health():
    ollama_status = "unavailable"
    available_models: list[str] = []
    try:
        available_models = llm.list_models()
        ollama_status = "connected"
    except Exception:
        pass
    try:
        stats = knowledge_stats()
    except Exception:
        stats = {"collection_count": 0}
    return {
        "status": "ok",
        "ollama": ollama_status,
        "chat_model": CHAT_MODEL,
        "embedding_model": EMBED_MODEL,
        "available_models": available_models,
        "knowledge_chunks": stats["collection_count"],
    }


@app.get("/knowledge/stats")
def get_knowledge_stats():
    try:
        return knowledge_stats()
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@app.post("/knowledge/reindex")
def reindex_knowledge():
    try:
        return index_knowledge_base()
    except Exception as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


@app.post("/triage")
def triage(request: TriageRequest):
    incident_id = f"INC-{uuid4().hex[:8].upper()}"
    config = {"configurable": {"thread_id": incident_id}}
    initial_state = {
        "incident_id": incident_id,
        "raw_log": request.raw_log,
    }
    try:
        result = app.state.graph.invoke(initial_state, config=config)
    except Exception as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc

    interrupts = result.get("__interrupt__", [])
    pending = interrupts[0].value if interrupts else None
    status = "AWAITING_APPROVAL" if pending else result.get("approval_status", "COMPLETED")
    save_triage(result, status)
    return {
        "incident_id": incident_id,
        "status": status,
        "failure_category": result.get("failure_category", "unknown"),
        "job_name": result.get("job_name", "UNKNOWN"),
        "error_code": result.get("error_code", "UNKNOWN"),
        "classification_method": result.get("classification_method", "none"),
        "route": result.get("route", []),
        "diagnosis": result.get("diagnosis", ""),
        "proposed_action": result.get("proposed_action", ""),
        "tool_evidence": result.get("tool_evidence", {}),
        "retrieved_documents": result.get("retrieved_documents", []),
        "approval_request": pending,
    }


@app.get("/incidents")
def recent_incidents(limit: int = 20):
    if limit < 1 or limit > 100:
        raise HTTPException(status_code=400, detail="limit must be between 1 and 100")
    return {"incidents": list_incidents(limit)}


@app.get("/incidents/{incident_id}")
def incident_detail(incident_id: str):
    record = get_incident(incident_id)
    if not record:
        raise HTTPException(status_code=404, detail="Incident not found")
    return record


@app.post("/incidents/{incident_id}/decision")
def decide_incident(incident_id: str, request: DecisionRequest):
    record = get_incident(incident_id)
    if not record:
        raise HTTPException(status_code=404, detail="Incident not found")
    if record["status"] != "AWAITING_APPROVAL":
        raise HTTPException(status_code=409, detail="Incident is not awaiting approval")

    config = {"configurable": {"thread_id": incident_id}}
    try:
        result = app.state.graph.invoke(
            Command(resume={
                "approved": request.approved,
                "reviewer_note": request.reviewer_note,
            }),
            config=config,
        )
    except Exception as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc

    status = result.get("approval_status", "COMPLETED")
    save_triage(result, status)
    return {
        "incident_id": incident_id,
        "status": status,
        "action_result": result.get("action_result", {}),
        "approval_note": result.get("approval_note", ""),
    }


@app.post("/incidents/{incident_id}/resolve")
def resolve_incident(incident_id: str, request: ResolutionRequest):
    record = get_incident(incident_id)
    if not record:
        raise HTTPException(status_code=404, detail="Incident not found")
    if record["status"] != "APPROVED_SIMULATED":
        raise HTTPException(
            status_code=409,
            detail="Only an approved simulation can be marked as human-reviewed/resolved.",
        )

    updated = save_resolution(
        incident_id,
        request.confirmed_root_cause,
        request.confirmed_resolution,
        request.reviewer_name,
    )
    try:
        add_resolved_incident(
            incident_id=incident_id,
            failure_category=record.get("failure_category") or "unknown",
            job_name=record.get("job_name") or "UNKNOWN",
            confirmed_root_cause=request.confirmed_root_cause,
            confirmed_resolution=request.confirmed_resolution,
            reviewer_name=request.reviewer_name,
        )
    except Exception as exc:
        # The human-reviewed resolution is retained in SQLite even if vector indexing fails.
        raise HTTPException(
            status_code=503,
            detail=f"Resolution saved in SQLite, but Chroma indexing failed: {exc}",
        ) from exc
    return {"status": "RESOLVED_AND_INDEXED", "incident": updated}
