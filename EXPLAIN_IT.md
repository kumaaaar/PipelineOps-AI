# How to explain this project (for you, not for GitHub)

## The 30-second version

"I work on ETL pipelines, and when a job fails, someone reads the log, finds the right runbook and checks similar past incidents. I built a local tool that does that first pass. It classifies the failure with rules, and asks a small LLM only when the rules are unsure. If it still cannot tell, it escalates instead of guessing. Then it retrieves runbooks and past incidents with RAG, writes a diagnosis, and pauses for a human to approve before even a simulated retry. I also measured it on 41 test cases, including logs with no error codes, so I know where it is weak."

## The idea in plain words

Think of a careful junior engineer with a checklist:
1. Look for an error code. If there is one, done.
2. No code? Look for familiar wording.
3. Still not sure? Ask a colleague (the LLM) to pick from a fixed list.
4. Still not sure? Do not guess. Call the on-call engineer.
5. If sure: gather facts, open the right runbook, write notes, and **ask the manager before touching anything**.

That is the whole project. Everything else is plumbing.

## What happens to one log (use the Partial Data Load sample)

1. `logic.py` reads `ERROR_CODE: PARTIAL_5001` and looks it up: `partial_data_load`. No AI used.
2. `routing.after_parse` says "category known", so the LLM classifier is skipped.
3. `run_diagnostic_tools` extracts the error lines, reads a fake job-status file and finds similar past incidents.
4. `routing.after_tools` says "partial load", so `reconcile_counts` runs: 7500 of 10000, so 2500 missing, and a blind rerun may duplicate the 7500 already loaded.
5. `retrieve_knowledge` turns the log into a vector and asks ChromaDB for the 3 closest chunks, only from the same category.
6. `generate_diagnosis` gives the LLM the log, the tool results and those chunks, and asks for a short analysis. The proposed action comes from `policy.py`, not from the LLM.
7. `approval_gate` calls `interrupt()`. The workflow stops and its state is saved in SQLite. The API answers "AWAITING_APPROVAL".
8. You click Approve. FastAPI resumes the workflow with `Command(resume=...)`, and `simulate_restart` records a simulation. Nothing real is called.
9. You enter the confirmed root cause. It is saved in SQLite and embedded into Chroma, so the next similar incident can retrieve it.

## Words you must be able to define

- **RAG**: before the LLM answers, search your own documents and put the best matches in the prompt, so it answers from them and not from memory.
- **Embedding**: a list of numbers that represents the meaning of a text. Similar meaning, similar numbers.
- **Vector database (Chroma)**: stores those lists and quickly finds the closest ones to a query.
- **Chunking**: cutting documents into pieces small enough to embed and retrieve. Mine split runbooks by section and put the runbook name in every chunk.
- **Metadata filter**: restrict the search to chunks whose `failure_category` matches the classification.
- **Recall@3**: out of all test cases, how often does the right runbook appear in the top 3 results?
- **LangGraph**: a way to write a workflow as nodes (steps) and edges (what comes next), with a shared state, branching and pauses.
- **Checkpoint / interrupt**: saving the workflow's state so it can stop at the approval step and continue later, even after a restart.
- **Human in the loop**: a person must approve risky steps.
- **Prompt injection**: text inside a log trying to give the LLM orders. Mine is mitigated by the system prompt, and, more importantly, the LLM cannot trigger anything. Actions come from a fixed table and need a human click. There is a test for it.

## Questions you will probably get

**Why not just give the log to an LLM?**
It would be slower, costlier and less predictable. Most logs have an error code, and a dictionary lookup is always right on those. I use the LLM only for the cases the rules cannot handle, and I measured that gap (0 of 9 hard cases with rules alone).

**Is this an agent?**
It is a workflow with LLM-assisted routing. The LLM does not choose tools or actions. I made that choice for safety, since the domain is production operations. Adding LLM tool-selection is a natural next step, behind the same approval gate.

**What does the LLM actually do here?**
Two things: pick one label when rules are unsure, and write the diagnosis from retrieved evidence.

**How do you stop it from restarting a production job?**
It cannot. No scheduler is connected. The only "action" is a function that returns a message, and it runs only after an approval decision. The API also refuses a second decision (409) and refuses to save a resolution before approval.

**What if the LLM gives a nonsense label?**
`validate_llm_category` accepts only an answer that contains exactly one known label. Anything else becomes "unknown", which escalates.

**How did you evaluate it, and what are the weak points?**
41 cases I wrote, split into four groups. Rules alone get the coded and clear ones but none of the hard ones. The LLM fallback recovers some of the hard ones (quote your own measured number). The set is small and written by me, so it shows where each layer helps; it is not a benchmark. A 1B model also sometimes forces a label onto out-of-scope logs.

**Why a category filter in retrieval, and what is the risk?**
With only a few chunks per category, plain similarity can return the wrong type of failure. The filter fixes that when the classification is right, but if the classification is wrong, the filter hides the right runbook. That is why the evaluation reports both with and without the filter.

**Why did you split the runbooks by section?**
A fixed-size cut can separate a heading from its text, and a chunk like "Never rerun blindly" does not say which runbook it is from. Splitting by section and prefixing the runbook name and category keeps each chunk self-explanatory.

**Why SQLite for the checkpoint and the incident table?**
Local, zero setup, and enough for a demo. In production I would use Postgres.

**What would you do next?**
More real log formats, an LLM-chosen tool step behind the approval gate, an answer-quality evaluation (LLM-as-judge or human rating), authentication on the API, and a larger test set.

**Which part was hardest?**
Be ready to talk about one real thing you hit while running it, such as the checkpoint pause and resume, or why a hard log was misclassified.

## Do not claim

- "Autonomous agent", "LLM tool calling", "production-ready".
- Any accuracy number you did not measure yourself with `run_evaluation.py`.
- That it works on real company logs. It is synthetic data.

## Resume bullets (fill the numbers after you run the evaluation)

- Built a local AI incident-triage workflow for ETL failures using LangGraph, FastAPI, Streamlit, ChromaDB and Ollama: rule-based classification with an LLM fallback, conditional routing, and a safe escalation path for unclassifiable logs.
- Implemented RAG over 9 runbooks and 36 past incidents with section-aware chunking and category-filtered retrieval; measured Recall@3 of **X%** (with filter) vs **Y%** (without) on 41 hand-labelled cases.
- Added human-in-the-loop approval with LangGraph interrupts and SQLite checkpoints, so no action, even a simulated one, runs without sign-off; wrote API tests (faked LLM) and a GitHub Actions pipeline.

## Homework that proves you understand it

1. Add a tenth failure type (for example `timezone_error`): one runbook, three incidents, one error code, one keyword entry, one policy line, one eval case. Run the tests; a test will tell you what you forgot.
2. Change `RETRIEVAL_TOP_K` to 1 and 6, rerun `--retrieval`, and write down what changes.
3. Turn the keyword list off for one category and watch which eval cases move to the LLM.
4. Paste a log with a hidden instruction and confirm nothing runs without a click.
