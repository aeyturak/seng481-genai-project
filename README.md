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

The evaluator matches predictions to `final_decision` in `data/test.jsonl` by `pubid`. Keep the benchmark predictions and run metadata in `predictions/` and store model weights and checkpoints on Drive.

## Running LoRA on Colab

1. Open `notebooks/03_lora.ipynb` in Colab and clone the same repository revision into `/content/seng481-genai-project` before running its cells. The notebook reads the configs, evaluator, and reference predictions from that checkout. If you already have the portable `PubMedQA_LoRA_Colab.ipynb`, you can upload it directly.
2. Select a GPU under **Runtime → Change runtime type**. A T4 is suitable. Mount Drive when prompted and point the notebook at a writable copy of `MyDrive/PubMedQA_Project` containing the frozen `data/train.jsonl` and `data/test.jsonl`. The portable notebook exposes this path in its first cell. The source notebook reads `PUBMEDQA_PROJECT_DIR`.
3. Select `smoke` in the portable notebook and run all cells. This performs one optimizer step on four examples and generates three outputs. Select `benchmark` and rerun for the two-epoch QLoRA protocol and 16-bit inference on all 500 test IDs. In the source notebook, the `LORA_SMOKE_TEST` environment variable controls smoke mode.

Use `configs/qlora.json` for the matched LoRA and RAFT training settings. Checkpoints and generation progress live under `outputs/lora/` on Drive. If Colab disconnects, reconnect with the same training precision and rerun with the same project path and benchmark settings. Set `RUN_TRAINING = False` in the source notebook to evaluate an existing adapter for the same data and settings.

### Integrating the LoRA benchmark

Copy the completed Drive file `predictions/pred_lora.jsonl` into the repository's `predictions/` folder. The notebook requires one prediction for each frozen test ID and writes the shared evaluator's Baseline, RAG, and LoRA results to `outputs/lora/<run-id>/comparison-*.csv`. Keep `adapters/adapter_lora/run.json` and `outputs/lora/<run-id>/inference-*.json` with the results to record the training and inference environments, precision, and adapter checksum. The adapter weights and checkpoints can stay on Drive.

Use the CSV's accuracy and macro-F1 in the benchmark table. The inference manifest also records strict JSON compliance, the Colab GPU, and the inference precision.

## Benchmark results

The shared evaluator scored one prediction per question for each setup on the same 500 frozen test IDs.

| Setup | Correct | Accuracy | Macro-F1 |
|-------|--------:|---------:|---------:|
| Baseline | 187 | 37.4% | 0.3233 |
| RAG | 350 | 70.0% | 0.5755 |
| LoRA | 278 | 55.6% | 0.3986 |

LoRA gained 18.2 percentage points of accuracy over the question-only baseline. All 500 LoRA outputs were valid JSON. LoRA predicted `maybe` four times and correctly identified 1 of the 40 gold `maybe` examples.

The LoRA benchmark used **Colab training and Colab GPU inference** on a Tesla T4. Unsloth trained a 4-bit QLoRA adapter on all 2,500 frozen training examples for two epochs, with rank 16, alpha 32, and a learning rate of `2e-4`. Training completed 314 optimizer steps in 32.9 minutes. The adapter was reloaded for FP16 question-only inference with greedy decoding and a 160-token generation cap. [Run manifests and checksums](predictions/lora_run.json)

### Epoch comparison

Mean logged training loss fell from **1.711** in epoch 1 to **1.449** in epoch 2. Each average covers 15 ten-step log windows wholly within that epoch. The archive contains the final test evaluation and checkpoints at steps 300 and 314, both in epoch 2. Held-out accuracy is available for the final adapter, so the accuracy gain from epoch 1 to epoch 2 is unknown.

### Five-epoch LoRA pilot results

The pilot trained on 2,000 questions and scored each epoch on the same 500 stratified validation questions held out from the training data. Epoch 5 had the highest validation macro-F1 (0.4762), the prespecified selection metric. Epoch 3 had the highest validation accuracy (70.0%). Only epoch 5 correctly classified any of the 14 validation `maybe` examples (1/14). [Validation scores for all five epochs](predictions/lora_pilot/epoch_comparison.csv)

The selected epoch 5 adapter (`checkpoint-625`) underwent one frozen test evaluation using FP16 inference on a Google Colab Tesla T4. It answered **291/500 correctly (58.2% accuracy, 0.4276 macro-F1)**. It predicted `maybe` 20 times and identified 2 of 40 gold `maybe` answers (5.0% recall). All 500 questions had a scorable decision, and 499 outputs met the strict JSON contract. [Test predictions](predictions/lora_pilot/predictions-2f08675b4c32b18a.jsonl) · [Test metrics and checksums](predictions/lora_pilot/metrics.json)

The pilot answered 13 more test questions correctly than the two-epoch LoRA benchmark (+2.6 percentage points in accuracy, +0.0290 macro-F1). The runs also used different training sets (2,000 versus 2,500 questions), so this comparison cannot isolate the effect of additional epochs.

### Running the epoch pilot

The pilot starts from the pinned pretrained Qwen model with freshly initialized LoRA weights. The completed benchmark adapter has already seen all 2,500 training rows. The pilot holds out a fixed stratified 500 of those rows for validation and fits new adapters on the remaining 2,000. Reconnecting with the same precision resumes the current pilot from its latest saved epoch checkpoint.

1. Select `epoch_pilot`, leave `pilot_epochs` at `5`, and run all cells. Each epoch's adapter is saved and evaluated on the validation split. The comparison CSV is updated after each completed score and reports validation accuracy, macro-F1, and `maybe` recall. The selection uses the highest macro-F1, then accuracy, then the earlier epoch if both scores tie.
2. Review `epoch_comparison.csv` and `selected_epoch.json` under `outputs/lora/epoch_pilot/<run-id>/` on Drive. Then select `pilot_test` and run all cells with the same epoch budget, Drive project path, and compute precision. This evaluates the selected adapter on the frozen 500-question test split and saves its predictions and `test/metrics.json` in the pilot directory.

Five epochs give up to five checkpoints to compare and require 2,500 validation generations. Ten epochs double that work. Set the budget before training so the learning-rate schedule spans the planned run. Restore the original budget to resume an older pilot, such as `pilot_epochs=3` for a run started with the previous notebook.

If scoring stops with a CUDA illegal memory access, restart the Colab session before rerunning `epoch_pilot` with the same Drive path, epoch budget, and compute precision. The notebook reuses the completed adapter, saved epoch metrics, and available prediction progress.

For the source notebook, set `LORA_PILOT_STAGE=validation` for the pilot and `LORA_PILOT_STAGE=test` to evaluate the selected adapter. `LORA_PILOT_EPOCHS` sets the budget and defaults to `5`. Keep `LORA_SMOKE_TEST=0` for both stages.

### What to keep on Drive

- **To rescore the saved predictions**, keep the frozen `data/test.jsonl`. The repository contains the evaluator and both LoRA prediction files. Keep the shared frozen training split and corpus for the project as well.
- **To reuse the trained adapters**, keep the complete benchmark `adapters/adapter_lora/` directory. For the completed pilot, keep `outputs/lora/epoch_pilot/17d92e07b4aec496/` if you want to rerun the notebook as written. Its test stage reads the pilot adapter manifest, `selected_epoch.json`, and all five checkpoint directories before loading the selected `checkpoints/float16/checkpoint-625/`.
- **To free space**, smoke-run outputs, regenerated `train_lora.jsonl` files, and duplicate downloads can be cleared once the retained files are backed up. Executed notebook copies are optional unless you need their cell outputs for submission. The source notebook in Git is sufficient for a fresh run.

## Running evaluation

```bash
python eval/eval.py --gold data/test.jsonl \
  --predictions predictions/pred_baseline.jsonl \
  --predictions predictions/pred_rag.jsonl \
  --predictions predictions/pred_lora.jsonl
```

`--gold` is required when prediction files don't embed a `gold` field (the baseline
file does not — gold is matched by `pubid` from `data/test.jsonl`). Repeat
`--predictions` to compare several setups at once.
