"""Shared evaluation script for the PubMedQA 4-setup study (Role 5).

Compares prediction files from any of the four setups (baseline / rag / lora /
raft) against the gold labels and reports accuracy / macro-F1 over the three
decision classes: yes, no, maybe.

Expected prediction format (JSONL, one object per line):
    {"pubid": "12345678", "raw_output": "{\"reasoning\": \"...\", \"decision\": \"yes\"}", "decision": "yes"}

If the `gold` field is absent from predictions, pass --gold with the test split
and gold labels are matched by `pubid`.

Fairness rules (so all four setups are scored on the same 500 questions):
  * With --gold, every test question is scored. A question with no prediction
    counts as wrong ("missing").
  * A prediction that is not yes/no/maybe counts as wrong ("invalid" = format error).
    If `decision` is empty, the script tries to read it from `raw_output` first.
  * If a pubid appears twice in one file, only the first prediction is used.

Usage:
    python eval/eval.py --predictions predictions/pred_baseline.jsonl \
                        --gold data/test.jsonl
    python eval/eval.py --predictions predictions/pred_rag.jsonl \
                        --predictions predictions/pred_lora.jsonl \
                        --gold data/test.jsonl --csv results/summary.csv   # compare several
"""

from __future__ import annotations

import argparse
import csv
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

LABELS = ("yes", "no", "maybe")


def _load_jsonl(path: Path) -> list[dict]:
    rows: list[dict] = []
    with path.open("r", encoding="utf-8") as fh:
        for lineno, line in enumerate(fh, 1):
            line = line.strip()
            if not line:
                continue
            try:
                rows.append(json.loads(line))
            except json.JSONDecodeError as exc:
                raise SystemExit(f"{path}:{lineno}: invalid JSON ({exc})") from exc
    return rows


def _row_id(row: dict) -> str:
    for key in ("pubid", "id", "qid"):
        value = row.get(key)
        if value is not None and str(value).strip() != "":
            return str(value).strip()
    return ""


def _load_gold(path: Path) -> dict[str, str]:
    """Map pubid -> gold decision. Accepts common PubMedQA field names."""
    gold: dict[str, str] = {}
    for row in _load_jsonl(path):
        rid = _row_id(row)
        label = _normalize(row.get("gold") or row.get("final_decision") or row.get("label"))
        if rid and label is not None:
            gold[rid] = label
    return gold


def _normalize(value) -> str | None:
    if value is None:
        return None
    v = str(value).strip().strip('"').strip("'").strip().rstrip(".").lower()
    return v if v in LABELS else None


def _decision_from_raw(raw) -> str | None:
    """Fallback: read the decision from the model's raw JSON string."""
    if not raw:
        return None
    text = str(raw)
    try:
        obj = json.loads(text)
        if isinstance(obj, dict):
            return _normalize(obj.get("decision"))
    except (json.JSONDecodeError, TypeError):
        pass
    m = re.search(r'"decision"\s*:\s*"(yes|no|maybe)"', text, flags=re.IGNORECASE)
    return m.group(1).lower() if m else None


def _prediction(row: dict) -> str | None:
    pred = _normalize(row.get("decision") or row.get("prediction"))
    if pred is None:
        pred = _decision_from_raw(row.get("raw_output"))
    return pred


def evaluate(pred_path: Path, gold_map: dict[str, str] | None) -> dict:
    rows = _load_jsonl(pred_path)

    preds: dict[str, str] = {}
    embedded_gold: dict[str, str] = {}
    duplicates = 0
    no_id = 0
    for row in rows:
        rid = _row_id(row)
        if not rid:
            no_id += 1
            continue
        if rid in preds:
            duplicates += 1
            continue
        preds[rid] = _prediction(row) or "invalid"
        g = _normalize(row.get("gold"))
        if g:
            embedded_gold[rid] = g

    # Which questions are scored: the full gold set if given, else rows with embedded gold.
    if gold_map:
        gold = gold_map
        unknown_ids = sum(1 for rid in preds if rid not in gold_map)
    else:
        gold = embedded_gold
        unknown_ids = sum(1 for rid in preds if rid not in embedded_gold)

    per_class: dict[str, Counter] = defaultdict(Counter)  # gold -> pred counts
    correct = invalid = missing = 0
    for rid, g in gold.items():
        p = preds.get(rid, "missing")
        if p == "missing":
            missing += 1
        elif p == "invalid":
            invalid += 1
        per_class[g][p] += 1
        if p == g:
            correct += 1

    total = len(gold)
    accuracy = correct / total if total else 0.0

    # Macro-F1 over the three valid classes (invalid/missing count as errors).
    f1s = []
    for label in LABELS:
        tp = per_class[label][label]
        fp = sum(per_class[g][label] for g in LABELS if g != label)
        fn = sum(n for p, n in per_class[label].items() if p != label)
        precision = tp / (tp + fp) if (tp + fp) else 0.0
        recall = tp / (tp + fn) if (tp + fn) else 0.0
        f1 = (2 * precision * recall / (precision + recall)) if (precision + recall) else 0.0
        f1s.append(f1)
    macro_f1 = sum(f1s) / len(f1s)

    return {
        "file": str(pred_path),
        "n_scored": total,
        "n_correct": correct,
        "accuracy": round(accuracy, 4),
        "macro_f1": round(macro_f1, 4),
        "n_invalid_format": invalid,
        "n_missing_prediction": missing,
        "n_duplicate_rows": duplicates,
        "n_unknown_ids": unknown_ids,
        "n_rows_without_id": no_id,
        "per_class": {label: dict(per_class[label]) for label in LABELS},
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="PubMedQA shared evaluation")
    parser.add_argument("--predictions", action="append", required=True, type=Path,
                        help="Prediction JSONL file(s); repeat to compare multiple setups.")
    parser.add_argument("--gold", type=Path, default=None,
                        help="Gold test split JSONL (recommended: scores all test questions).")
    parser.add_argument("--json", action="store_true",
                        help="Emit machine-readable JSON instead of text.")
    parser.add_argument("--csv", type=Path, default=None,
                        help="Also save a summary table (one row per setup) as CSV.")
    args = parser.parse_args(argv)

    gold_map = _load_gold(args.gold) if args.gold else None
    if args.gold and not gold_map:
        raise SystemExit(f"{args.gold}: no gold labels found")
    results = [evaluate(p, gold_map) for p in args.predictions]

    if args.csv:
        args.csv.parent.mkdir(parents=True, exist_ok=True)
        keys = ["file", "n_scored", "n_correct", "accuracy", "macro_f1",
                "n_invalid_format", "n_missing_prediction", "n_duplicate_rows"]
        with args.csv.open("w", newline="", encoding="utf-8") as fh:
            writer = csv.DictWriter(fh, fieldnames=keys)
            writer.writeheader()
            for r in results:
                writer.writerow({k: r[k] for k in keys})

    if args.json:
        print(json.dumps(results, indent=2))
        return 0

    for r in results:
        print(f"\n== {r['file']} ==")
        print(f"  scored          : {r['n_scored']}")
        print(f"  correct         : {r['n_correct']}")
        print(f"  accuracy        : {r['accuracy']}")
        print(f"  macro-F1        : {r['macro_f1']}")
        print(f"  format errors   : {r['n_invalid_format']}")
        print(f"  missing preds   : {r['n_missing_prediction']}")
        if r["n_duplicate_rows"] or r["n_unknown_ids"] or r["n_rows_without_id"]:
            print(f"  WARNING         : {r['n_duplicate_rows']} duplicate rows, "
                  f"{r['n_unknown_ids']} ids not in gold, {r['n_rows_without_id']} rows without id")
        print(f"  per-class       : {r['per_class']}")

    return 0


if __name__ == "__main__":
    sys.exit(main())
