# PubMedQA — 4-Setup Study

Systematic comparison of four answer-generation setups on the **PubMedQA** biomedical
QA benchmark, with a single locked base model and a shared evaluation script.

## Setups

| # | Setup | Notebook | Owner |
|---|-------|----------|-------|
| 1 | **Baseline** — zero-shot / few-shot prompting | `notebooks/01_data_and_baseline.ipynb` | Role 1 |
| 2 | **RAG** — retrieval-augmented generation over the corpus | `notebooks/02_rag.ipynb` | Role 2 |
| 3 | **LoRA** — parameter-efficient fine-tuning | `notebooks/03_lora.ipynb` | Role 3 |
| 4 | **RAFT** — Retrieval-Augmented Fine-Tuning | `notebooks/04_raft.ipynb` | Role 4 |

Evaluation is shared across all setups: `eval/eval.py` (Role 5).

## Locked model

All four setups use the same base model and system prompt, defined in
`configs/config.json`:

- **Model ID:** `Qwen/Qwen3-4B-Instruct-2507`
- **Output contract:** strict JSON with `reasoning` (1–2 sentences) and
  `decision` (`"yes"` | `"no"` | `"maybe"`).

## Data

Large datasets are **not** tracked in Git (see `.gitignore`). They live in the shared
Google Drive:

> https://drive.google.com/drive/folders/15ZWNNUrVpkxBkmnFKhBxIPbWefp7mRFf?usp=sharing

Expected local layout under `data/`:

```
data/
├── corpus.jsonl      # PubMed abstracts / context passages
├── train.jsonl       # training split (questions + gold answers)
└── test.jsonl        # evaluation split
```

## Repository layout

```
pubmedqa-4setup/
├── README.md                  # This file
├── .gitignore                 # Ignores large datasets, ChromaDB, LoRA weights
├── configs/
│   └── config.json            # Locked model ID + JSON system prompt
├── data/                      # (git-ignored) corpus / train / test
├── docs/
│   └── PubMedQA_Project_Plan.pdf
├── notebooks/
│   ├── 01_data_and_baseline.ipynb
│   ├── 02_rag.ipynb
│   ├── 03_lora.ipynb
│   └── 04_raft.ipynb
├── predictions/
│   └── pred_baseline.jsonl    # Small (~220 KB) — tracked in Git
└── eval/
    └── eval.py                # Shared evaluation script
```

## Predictions format

Each setup writes `predictions/pred_<setup>.jsonl`, one JSON object per line:

```json
{"pubid": "10922093", "raw_output": "{\"reasoning\": \"...\", \"decision\": \"no\"}", "decision": "no"}
```

- **`pubid`** — the PubMedQA record id (matches `data/test.jsonl`).
- **`decision`** — parsed label (`yes` | `no` | `maybe`).
- **`raw_output`** — the model's raw JSON string (`reasoning` + `decision`).

Gold labels live in `data/test.jsonl` under **`final_decision`**; `eval/eval.py`
matches predictions to gold by `pubid`. `pred_baseline.jsonl` is small enough to
commit; larger prediction files should be git-ignored or archived to Drive.

## Running evaluation

```bash
python eval/eval.py --predictions predictions/pred_baseline.jsonl --gold data/test.jsonl
```

`--gold` is required when prediction files don't embed a `gold` field (the baseline
file does not — gold is matched by `pubid` from `data/test.jsonl`). Repeat
`--predictions` to compare several setups at once.
