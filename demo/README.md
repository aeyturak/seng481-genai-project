# Demo application

Interactive, presentation-safe demonstration of the four PubMedQA setups
(**Baseline · RAG · LoRA · RAFT**).

The app serves the **committed** benchmark predictions and the **frozen** top-5
retrieval output, so it needs **no GPU and loads no model at runtime** — it cannot
fail on stage. Retrieval evidence shown is the real output of the RAG stack
(ChromaDB + `bge-small-en-v1.5`, `top_k = 5`, hit@5 = 98.2%).

## Run

Double-click **`start_demo.bat`** (Windows), or from the repo root:

```bash
pip install -r demo/requirements.txt
streamlit run demo/app.py
```

Stop with **`stop_demo.bat`** (frees port 8501) or by closing the server window.

## What it shows

- Pick any of the 500 test questions from the sidebar.
- See its **gold label** and the study conclusion.
- Four tabs (Baseline / RAG / LoRA / RAFT) with each setup's **decision** and
  **model reasoning** (long reasoning is truncated with a "show full" expander).
- For RAG and RAFT, the **five retrieved abstracts** (the gold one is highlighted).
- A one-line **story callout** explaining the outcome for the selected question.
- A side-by-side summary of all four decisions.

## Data

| File | Location | Tracked in Git? |
|---|---|---|
| `pred_{baseline,rag,lora,raft}.jsonl` | `demo/demo_data/` | **Yes** (small, committed) |
| `test.jsonl` | `data/` (repo) or `demo/demo_data/` | No — Google Drive |
| `test_retrieved.jsonl` | `data/` (repo) or `demo/demo_data/` | No — Google Drive |

The demo searches `demo/demo_data/` first, then `../predictions` and `../data`.
If the test split is missing, copy `test.jsonl` and `test_retrieved.jsonl` from the
shared Drive folder into `data/` (see the top-level README).

## Files

| File | Purpose |
|---|---|
| `app.py` | the Streamlit application |
| `build_deck.py` | regenerates `PubMedQA_Presentation.pptx` and the charts |
| `REHEARSAL.md` | 13-minute presentation run-of-show |
| `start_demo.bat` / `stop_demo.bat` | one-click launch / stop on Windows |
