"""Streamlit frontend for PipelineOps AI."""

import json
import os
from pathlib import Path

import requests
import streamlit as st
from dotenv import load_dotenv

ROOT_DIR = Path(__file__).resolve().parents[2]
load_dotenv(ROOT_DIR / ".env")
API_BASE_URL = os.getenv("API_BASE_URL", "http://127.0.0.1:8000").rstrip("/")
SAMPLE_DIR = ROOT_DIR / "data" / "sample_logs"

st.set_page_config(page_title="PipelineOps AI", page_icon="🛠️", layout="wide")
st.title("🛠️ PipelineOps AI")
st.caption("ETL Incident Triage Copilot · Synthetic data · Local AI · Simulated actions only")


def api_request(method: str, path: str, **kwargs):
    try:
        response = requests.request(
            method, f"{API_BASE_URL}{path}", timeout=180, **kwargs
        )
        response.raise_for_status()
        return response.json()
    except requests.RequestException as exc:
        detail = ""
        if getattr(exc, "response", None) is not None:
            detail = exc.response.text
        st.error(
            f"Could not reach the backend: {exc}\n{detail}\n\n"
            "Make sure the FastAPI backend is running in another terminal."
        )
        return None


def load_samples():
    samples = {}
    for path in sorted(SAMPLE_DIR.glob("*.log")):
        samples[path.stem.replace("_", " ").title()] = path.read_text(encoding="utf-8")
    return samples


with st.sidebar:
    st.header("System status")
    health = api_request("GET", "/health")
    if health:
        st.success("FastAPI connected")
        st.write(f"Ollama: **{health['ollama']}**")
        st.write(f"Chat model: `{health['chat_model']}`")
        st.write(f"Embedding model: `{health['embedding_model']}`")
        st.metric("Indexed chunks", health.get("knowledge_chunks", 0))
    st.divider()
    st.subheader("Knowledge base")
    if st.button("Index / refresh runbooks", use_container_width=True):
        with st.spinner("Embedding documents with local Ollama..."):
            indexed = api_request("POST", "/knowledge/reindex")
        if indexed:
            st.success(
                f"Indexed {indexed['chunks_indexed']} chunks from "
                f"{indexed['source_documents']} source documents."
            )
    st.caption("Run indexing after changing the bundled runbooks or incident JSON.")
    st.divider()
    with st.expander("How it works"):
        st.markdown(
            "1. **Rules** read the log and pick a failure type.\n"
            "2. If the rules are unsure, a **small LLM** is asked to pick one label.\n"
            "3. If it is still unsure, the case is **escalated** to a human.\n"
            "4. Otherwise: read-only **tools** run, **RAG** finds runbooks and past incidents, "
            "and the LLM writes the diagnosis.\n"
            "5. A **human must approve** before anything (simulated) happens."
        )
    st.caption("All records are fictional. No real ETL system is connected.")

st.subheader("Investigate a pipeline failure")
samples = load_samples()
sample_names = ["Choose a sample log..."] + list(samples)
choice = st.selectbox("Load a synthetic example", sample_names)
default_log = samples.get(choice, "")

if "log_text" not in st.session_state:
    st.session_state.log_text = default_log
if choice != st.session_state.get("last_choice"):
    st.session_state.log_text = default_log
    st.session_state.last_choice = choice

raw_log = st.text_area(
    "Paste a fictional ETL failure log",
    key="log_text",
    height=220,
    placeholder="JOB_NAME: CUSTOMER_DAILY_LOAD\nJOB_STATUS: FAILED\nERROR_CODE: DB_CONN_1001\nERROR: Database connection timeout",
)

if st.button("🔎 Analyze incident", type="primary", disabled=len(raw_log.strip()) < 10):
    with st.spinner("Parsing log, running diagnostic tools, retrieving knowledge and asking Ollama..."):
        result = api_request("POST", "/triage", json={"raw_log": raw_log})
    if result:
        st.session_state.active_incident = result

incident = st.session_state.get("active_incident")
if incident:
    st.divider()
    st.subheader(f"Incident {incident['incident_id']}")
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Failure category", incident.get("failure_category", "unknown"))
    col2.metric("Found by", incident.get("classification_method", "none"))
    col3.metric("Job", incident.get("job_name", "UNKNOWN"))
    col4.metric("Error code", incident.get("error_code", "UNKNOWN"))

    route = incident.get("route") or []
    if route:
        st.caption("Path taken through the workflow: " + "  ->  ".join(route))

    st.markdown("### AI investigation")
    st.markdown(incident.get("diagnosis", "No diagnosis returned."))

    with st.expander("Read-only diagnostic tool results", expanded=True):
        st.json(incident.get("tool_evidence", {}))

    with st.expander("Retrieved knowledge and source metadata"):
        for item in incident.get("retrieved_documents", []):
            metadata = item.get("metadata", {})
            st.markdown(
                f"**{metadata.get('document_type', 'document')} · "
                f"{metadata.get('source', 'unknown source')} · "
                f"{metadata.get('failure_category', 'unknown')}**"
            )
            st.write(item.get("text", ""))
            st.caption(f"Chroma distance: {item.get('distance')}")
            st.divider()

    st.markdown("### Proposed next step")
    st.info(incident.get("proposed_action", "No action proposed."))
    if incident.get("status") == "AWAITING_APPROVAL":
        st.warning(
            "Human approval required. Approving only runs a local simulation; "
            "it does not restart a real ETL job."
        )
        left, right = st.columns(2)
        with left:
            if st.button("Approve simulated retry", type="primary", use_container_width=True):
                decision = api_request(
                    "POST",
                    f"/incidents/{incident['incident_id']}/decision",
                    json={"approved": True, "reviewer_note": "Approved for local demo simulation."},
                )
                if decision:
                    incident["status"] = decision["status"]
                    incident["action_result"] = decision.get("action_result", {})
                    st.session_state.active_incident = incident
                    st.rerun()
        with right:
            if st.button("Reject proposed action", use_container_width=True):
                decision = api_request(
                    "POST",
                    f"/incidents/{incident['incident_id']}/decision",
                    json={"approved": False, "reviewer_note": "Rejected by reviewer."},
                )
                if decision:
                    incident["status"] = decision["status"]
                    incident["action_result"] = decision.get("action_result", {})
                    st.session_state.active_incident = incident
                    st.rerun()

    elif incident.get("status") == "APPROVED_SIMULATED":
        st.success("Approval received; local simulated action completed.")
        st.json(incident.get("action_result", {}))
        st.markdown("### Save a human-reviewed resolution to incident memory")
        root_cause = st.text_area("Confirmed root cause", key="confirmed_root_cause")
        resolution = st.text_area("Confirmed resolution", key="confirmed_resolution")
        reviewer = st.text_input("Reviewer name", value="Local demo reviewer")
        if st.button("Save reviewed resolution", disabled=len(root_cause.strip()) < 5 or len(resolution.strip()) < 5):
            saved = api_request(
                "POST",
                f"/incidents/{incident['incident_id']}/resolve",
                json={
                    "confirmed_root_cause": root_cause,
                    "confirmed_resolution": resolution,
                    "reviewer_name": reviewer,
                },
            )
            if saved:
                incident["status"] = "RESOLVED"
                st.session_state.active_incident = incident
                st.success("Human-reviewed resolution saved to SQLite and ChromaDB.")

    elif incident.get("status") == "ESCALATED":
        st.error(
            "The copilot could not classify this failure, so it did not guess. "
            "Please hand it to the on-call engineer. No action was proposed."
        )
    elif incident.get("status") == "REJECTED":
        st.warning("The proposed simulated action was rejected. No action was run.")
    elif incident.get("status") == "RESOLVED":
        st.success("This incident has a human-reviewed resolution in local memory.")

st.divider()
with st.expander("Recent incident history"):
    history = api_request("GET", "/incidents?limit=20")
    if history and history.get("incidents"):
        st.dataframe(
            [
                {
                    "Incident": item["incident_id"],
                    "Job": item.get("job_name"),
                    "Category": item.get("failure_category"),
                    "Status": item.get("status"),
                    "Created": item.get("created_at"),
                }
                for item in history["incidents"]
            ],
            use_container_width=True,
            hide_index=True,
        )
    else:
        st.caption("No triage incidents have been submitted yet.")
