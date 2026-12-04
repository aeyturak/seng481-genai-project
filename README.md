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

Expected layout under `data/`:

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
│   ├── config.json            # Locked model ID and JSON system prompt
│   └── qlora.json             # Shared LoRA and RAFT training settings
├── data/                      # (git-ignored) corpus / train / test
├── docs/
│   └── PubMedQA 5-Person Project Plan.pdf
├── notebooks/
│   ├── 01_data_and_baseline.ipynb
│   ├── 02_rag.ipynb
│   ├── 03_lora.ipynb
│   └── 04_raft.ipynb
├── predictions/               # Benchmark predictions and run metadata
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

The evaluator matches predictions to `final_decision` in `data/test.jsonl` by `pubid`.

## Running LoRA on Colab

Open `notebooks/03_lora.ipynb` in a Colab GPU runtime and clone the same repository revision into `/content/seng481-genai-project`. Mount Drive when prompted. The notebook expects the frozen `data/train.jsonl` and `data/test.jsonl` under `/content/drive/MyDrive/PubMedQA_Project`. For a different project path, set `PUBMEDQA_PROJECT_DIR` before the first code cell.

| Run | Colab settings before the first code cell | Output |
|-----|-------------------------------------------|--------|
| Two-epoch benchmark | Use the defaults and run all cells | `predictions/pred_lora.jsonl` on Drive |
| Five-epoch pilot | Set `%env LORA_PILOT_STAGE=validation` and run all cells | An adapter for each epoch, `epoch_comparison.csv`, and `selected_epoch.json` |
| Selected checkpoint test | Set `%env LORA_PILOT_STAGE=test` and rerun with the same project path, epoch budget, and precision | Frozen test predictions and `test/metrics.json` in the pilot run directory |

Pilot outputs are under `outputs/lora/epoch_pilot/<run-id>/` on Drive. The notebook selects the highest validation macro-F1, breaking ties by accuracy and then by the earliest epoch.

## Running RAFT on Colab

Open `notebooks/04_raft.ipynb` in a Colab GPU runtime. It needs Role 1's frozen `data/train.jsonl`, `data/test.jsonl`, `data/corpus.jsonl` and Role 2's frozen `data/test_retrieved.jsonl` in the shared `PubMedQA_Project` folder; run `02_rag.ipynb` first if the retrieval file is missing. For a different project path, set `%env PUBMEDQA_PROJECT_DIR=...` before the first code cell.

| Run | Colab settings before the first code cell | Output |
|-----|-------------------------------------------|--------|
| Benchmark | Use the defaults and run all cells | `predictions/pred_raft.jsonl`, comparison CSV and run manifests on Drive |
| Smoke test | Set `%env RAFT_SMOKE_TEST=1` and run all cells | One training step and three retrieval-augmented training examples; no test predictions |

The notebook retrieves top-5 abstracts for the 2,500 training questions with the same bge-small / ChromaDB stack as RAG and freezes them in `data/train_retrieved.jsonl`. Each RAFT example packs the question's `oracle_context` abstract from `train.jsonl` with four corpus distractors, shuffled; 15% of examples drop the oracle and use a fifth distractor instead. Training uses the shared `configs/qlora.json` settings (identical to LoRA). Inference reloads the adapter in 16-bit, uses the **frozen** `data/test_retrieved.jsonl` with RAG's context prompt, greedy decoding and a 256-token cap, then scores all available setups with `eval/eval.py`.

Run outputs live under `outputs/raft/<run-id>/` on Drive: `adapter_raft/`, `comparison-<id>.csv`, and `inference-<id>.json` with metrics, hashes and package versions. The completed test results are in the benchmark table below. [Run manifests and metrics](predictions/raft_run.json)

## Benchmark results

The shared evaluator scored one prediction per question for each setup on the same 500 frozen test IDs.

| Setup | Correct | Accuracy | Macro-F1 |
|-------|--------:|---------:|---------:|
| Baseline | 187 | 37.4% | 0.3233 |
| RAG | 350 | 70.0% | 0.5755 |
| LoRA | 278 | 55.6% | 0.3986 |
| RAFT | 392 | 78.4% | 0.5563 |

RAFT had the highest exact accuracy of the four setups, gaining 8.4 percentage points over RAG and +41.0 points over the question-only baseline. Its macro-F1 (0.5563) is below RAG's 0.5755, so RAG remains stronger on the rarer `maybe` class. All 500 RAFT outputs were valid JSON. On the 491 questions whose own abstract was in the frozen top-5, accuracy was 79.02%; on the 9 retrieval misses it was 44.44%. [Run manifests and metrics](predictions/raft_run.json)

LoRA gained 18.2 percentage points of accuracy over the question-only baseline. All 500 LoRA outputs were valid JSON. LoRA predicted `maybe` four times and correctly identified 1 of the 40 gold `maybe` examples.

The LoRA benchmark used **Colab training and Colab GPU inference** on a Tesla T4. Unsloth trained a 4-bit QLoRA adapter on all 2,500 frozen training examples for two epochs, with rank 16, alpha 32, and a learning rate of `2e-4`. Training completed 314 optimizer steps in 32.9 minutes. The adapter was reloaded for FP16 question-only inference with greedy decoding and a 160-token generation cap. [Run manifests and checksums](predictions/lora_run.json)

Mean logged training loss fell from 1.711 in epoch 1 to 1.449 in epoch 2, averaged over 15 ten-step windows within each epoch. Only the final benchmark adapter was evaluated on the test set.

### Five-epoch LoRA pilot results

The pilot trained on 2,000 questions and scored each epoch on the same 500 stratified validation questions held out from the training data. Epoch 5 had the highest validation macro-F1 (0.4762), the prespecified selection metric. Epoch 3 had the highest validation accuracy (70.0%). Only epoch 5 correctly classified any of the 14 validation `maybe` examples (1/14). [Validation scores for all five epochs](predictions/lora_pilot/epoch_comparison.csv)

The selected epoch 5 adapter (`checkpoint-625`) underwent one frozen test evaluation using FP16 inference on a Google Colab Tesla T4. It answered **291/500 correctly (58.2% accuracy, 0.4276 macro-F1)**. It predicted `maybe` 20 times and identified 2 of 40 gold `maybe` answers (5.0% recall). All 500 questions had a scorable decision, and 499 outputs met the strict JSON contract. [Test predictions](predictions/lora_pilot/predictions-2f08675b4c32b18a.jsonl) · [Test metrics and checksums](predictions/lora_pilot/metrics.json)

The pilot answered 13 more test questions correctly than the two-epoch LoRA benchmark (+2.6 percentage points in accuracy, +0.0290 macro-F1). The runs also used different training sets (2,000 versus 2,500 questions), so this comparison cannot isolate the effect of additional epochs.

## Running evaluation

```bash
python eval/eval.py --gold data/test.jsonl \
  --predictions predictions/pred_baseline.jsonl \
  --predictions predictions/pred_rag.jsonl \
  --predictions predictions/pred_lora.jsonl \
  --predictions predictions/pred_raft.jsonl
```

`--gold` is required when prediction files don't embed a `gold` field (the baseline
file does not — gold is matched by `pubid` from `data/test.jsonl`). Repeat
`--predictions` to compare several setups at once.
