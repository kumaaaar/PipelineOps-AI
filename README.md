# PipelineOps AI: ETL Incident Triage Copilot

A local, human-in-the-loop AI workflow that reads a failed ETL job log, works out what kind of failure it is, gathers read-only evidence, finds the right runbook and similar past incidents (RAG), and writes a diagnosis. **It never acts on its own**: a human must approve before even a *simulated* retry runs.

Built by an ETL/SQL engineer, so the failure types, runbooks and safety rules come from real pipeline operations. All data is synthetic. Everything runs locally (Ollama, ChromaDB, SQLite).

**Stack:** Python · LangGraph · FastAPI · Streamlit · ChromaDB · Ollama (llama3.2:1b, nomic-embed-text) · SQLite · Docker · pytest · GitHub Actions

## How it works

```mermaid
flowchart TD
    A[Paste log] --> B[parse_incident<br/>rules: error code, then keywords]
    B -->|category found| D[run_diagnostic_tools<br/>read-only]
    B -->|unsure| C[llm_classify<br/>one label from a fixed list]
    C -->|label found| D
    C -->|still unsure| X[escalate to a human<br/>no guess, no action]
    D -->|partial load| R[reconcile_counts<br/>how many rows are missing?]
    D --> E[retrieve_knowledge<br/>RAG over runbooks + past incidents]
    R --> E
    E --> F[generate_diagnosis<br/>LLM writes the analysis]
    F --> G{{approval_gate<br/>workflow PAUSES}}
    G -->|approve| H[simulated retry]
    G -->|reject| I[nothing runs]
    H --> J[human confirms root cause<br/>saved to memory for next time]
```

The idea in one line: **cheap rules first, the LLM only when rules are unsure, a human whenever it matters.**

| Design choice | Why |
|---|---|
| Rules classify first | Free, instant and predictable. Most logs carry an error code. |
| LLM only picks from 9 labels, and its answer is validated | A small model rambles; anything that is not exactly one known label counts as "unknown". |
| Unknown means **escalate**, not guess | A wrong confident answer is worse than "ask a human". |
| Proposed actions come from a fixed table (`policy.py`) | The LLM explains; it does not decide what a human is asked to approve. Risky types (partial load, duplicates, permissions) never propose a blind retry. |
| LangGraph `interrupt` + SQLite checkpoint | The workflow really pauses, and survives an API restart. |
| Runbooks are split by section, every chunk names its runbook | A chunk like "Safety Checks" still says which runbook it belongs to. |
| Only human-confirmed resolutions enter memory | The model's own guesses never become "knowledge". |

## Run it

See **[RUN_LOCALLY.md](RUN_LOCALLY.md)** (Windows and Mac/Linux, about 15 minutes). Short version:

```bash
ollama pull llama3.2:1b && ollama pull nomic-embed-text
pip install -r requirements.txt && cp .env.example .env
python scripts/index_knowledge.py
uvicorn app.api.main:app --port 8000        # terminal 1
streamlit run app/ui/streamlit_app.py        # terminal 2
```

## Project map

```
app/agent/    logic.py (rules)  classifier.py (rules then LLM)  routing.py (branch decisions)
              policy.py (allowed actions)  graph.py (LangGraph wiring)  state.py
app/tools/    read-only tools + the simulated restart
app/rag/      ingestion, chunking, ChromaDB search
app/core/     config.py, llm.py (the only file that talks to Ollama)
app/api/      FastAPI endpoints          app/ui/   Streamlit screen
data/         9 runbooks, 36 incidents, 12 sample logs
evaluation/   41 test cases              scripts/  index, evaluate, smoke test
tests/        unit tests + API tests with the LLM faked
```

## Evaluation (small, honest)

`python scripts/run_evaluation.py [--llm] [--retrieval]` runs 41 hand-written cases in four groups: logs with an error code, natural logs without one, hard logs that use none of the usual wording, and out-of-scope failures that should be escalated.

Rules only (measured, no Ollama needed):

| Group | Correct | Note |
|---|---|---|
| coded | 9 / 9 | the rules just look up the code |
| no_code_clear | 18 / 18 | wording the keyword list was written for |
| no_code_hard | 0 / 9 | by design: no usual wording, so the rules cannot know |
| out_of_scope | 5 / 5 | correctly left as unknown |
| **all** | **32 / 41** | |

With the LLM fallback and retrieval (**fill in after you run it on your machine**):

| Measure | Result |
|---|---|
| Accuracy, rules + LLM (`--llm`) | _run it_ |
| no_code_hard group with LLM | _run it_ |
| Recall@3, semantic search only (`--retrieval`) | _run it_ |
| Recall@3, with category filter | _run it_ |

Read these numbers with care: the cases were written by the project author, the set is small, and the "clear" group shares wording with the keyword list. It shows where each layer helps. It is not a benchmark.

## Limitations

- Synthetic data only; no real scheduler, database or ETL tool is connected, and nothing is ever executed.
- This is a workflow with LLM-assisted routing, not an autonomous agent: the LLM does not choose tools. That is deliberate, for safety.
- `llama3.2:1b` is small and can give weak diagnoses; try `llama3.2:3b` through `CHAT_MODEL` if your RAM allows.
- 9 failure types. Anything else is escalated.
- No authentication on the API (local demo).

## Tests and CI

`python -m pytest -q` covers classification, routing, chunking, tools, data consistency and the full API flow (approve, reject, double decision, escalation, resolution rules, a prompt-injection attempt) with the LLM faked. GitHub Actions runs them on every push.
