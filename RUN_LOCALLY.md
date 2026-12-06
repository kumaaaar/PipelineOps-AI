# Run PipelineOps AI on your computer

Time: about 15 minutes (most of it downloading the models). You need Python 3.11 or newer, about 4 GB of free RAM, and about 2 GB of disk.

## 1. Install Ollama and download the two models

1. Install Ollama from https://ollama.com/download and start it (on Windows and Mac it runs in the background after install).
2. Open a terminal (PowerShell on Windows) and run:

```
ollama pull llama3.2:1b
ollama pull nomic-embed-text
ollama list
```

`ollama list` should show both models. The first one writes text, the second turns text into numbers for search.

## 2. Set up the project

Unzip the project, open a terminal **inside the project folder**, then:

**Windows (PowerShell)**
```
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env
```
If PowerShell blocks the activate script, run `Set-ExecutionPolicy -Scope Process Bypass` once and try again.

**Mac / Linux**
```
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

## 3. Check that the code works (no Ollama needed)

```
python -m pytest -q
python scripts/run_evaluation.py
```
All tests should pass, and the evaluation prints the rules-only table.

## 4. Build the knowledge base (needs Ollama)

```
python scripts/index_knowledge.py
```
It reads the 9 runbooks and 36 past incidents, cuts them into chunks, turns each chunk into a vector with `nomic-embed-text`, and stores them in ChromaDB. Run it again whenever you change a runbook or incident.

## 5. Start the app (two terminals, both with the venv activated)

Terminal 1, the backend:
```
uvicorn app.api.main:app --port 8000
```
Terminal 2, the screen:
```
streamlit run app/ui/streamlit_app.py
```
Open http://localhost:8501. The sidebar should show "FastAPI connected" and "Ollama: connected".

## 6. Try these six demos

Pick them from the "Load a synthetic example" box, then press **Analyze incident**.

| Sample | What you should see |
|---|---|
| Database Connection | Found by `error_code`. Path has no `llm_classify`. Waits for approval. |
| Partial Data Load | Path includes `reconcile_counts`: 2,500 records missing, HIGH duplicate risk. Proposed action says "Do not blindly retry". |
| No Code Oracle Timeout | No error code, found by `keyword` (ORA-12170). |
| No Code Vendor Feed Late | Rules are unsure, so the path includes `llm_classify`. Found by `llm` if the model answers `missing_source_file`. |
| Unknown Out Of Memory | Escalated. No runbook, no action proposed. (A 1B model may sometimes force a label; that is a real limitation.) |
| Any one | Press **Approve**, then fill in a confirmed root cause and **Save**. Analyze a similar log again and the saved resolution can appear in the retrieved knowledge. |

## 7. Measure it and write the numbers down

With the backend not required, but Ollama running and the knowledge base indexed:
```
python scripts/run_evaluation.py --llm --retrieval
```
Copy the numbers into the "Evaluation" table in README.md. Then, with the backend running:
```
python scripts/smoke_test.py
```

## 8. Put it on GitHub

```
git init
git add .
git commit -m "PipelineOps AI incident triage copilot"
git branch -M main
git remote add origin https://github.com/<your-username>/pipelineops-ai.git
git push -u origin main
```
`.env` and the databases are ignored by `.gitignore`, so they are not uploaded. After the push, check the **Actions** tab: the tests should turn green. Add a short screen recording or screenshot of the app to the README.

## Optional: Docker

With Ollama running on your computer: `docker compose up --build`, then open http://localhost:8501. Index the knowledge base first with the button in the sidebar.

## Optional: LangSmith tracing

Create a free account at https://smith.langchain.com, uncomment the three `LANGSMITH_*` lines in `.env`, restart the backend, and every workflow step shows up as a trace you can screenshot.

## If something goes wrong

| Problem | Fix |
|---|---|
| Sidebar says Ollama unavailable | Start Ollama. Check `ollama list`. Check `OLLAMA_HOST` in `.env`. |
| `Could not reach the backend` | Terminal 1 is not running, or is on a different port. |
| `Indexed chunks` is 0 | Run step 4, or press the index button in the sidebar. |
| Analysis is very slow | The first call loads the model. A 1B model on CPU can take 30 to 60 seconds. |
| Diagnosis text is weak | Use `CHAT_MODEL=llama3.2:3b` in `.env` (run `ollama pull llama3.2:3b`) if you have 8 GB RAM or more. |
| `pip install` fails on chromadb (Windows) | Install "Microsoft C++ Build Tools", or use Python 3.12. |
| Port already in use | Add `--port 8001` to uvicorn and set `API_BASE_URL=http://127.0.0.1:8001` in `.env`. |
| Want a clean slate | Stop both terminals and delete the `data/chroma_db` folder and `data/*.sqlite3` files. |
