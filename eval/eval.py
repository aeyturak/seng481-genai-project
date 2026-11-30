"""Shared evaluation script for the PubMedQA 4-setup study (Role 5).

Compares prediction files from any of the four setups (baseline / rag / lora /
raft) against the gold labels and reports accuracy / macro-F1 over the three
decision classes: yes, no, maybe.

Expected prediction format (JSONL, one object per line):
    {"id": "...", "question": "...", "decision": "yes", "reasoning": "...", "gold": "yes"}

If the `gold` field is absent from predictions, pass --gold with the test split
and gold labels are matched by `id`.

Usage:
    python eval/eval.py --predictions predictions/pred_baseline.jsonl \
                        --gold data/test.jsonl
    python eval/eval.py --predictions predictions/pred_rag.jsonl \
                        --predictions predictions/pred_lora.jsonl  # compare several
"""

from __future__ import annotations

import argparse
import json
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


def _load_gold(path: Path) -> dict[str, str]:
    """Map id -> gold decision. Accepts common PubMedQA field names."""
    gold: dict[str, str] = {}
    for row in _load_jsonl(path):
        rid = str(row.get("id") or row.get("pubid") or row.get("qid") or "")
        label = row.get("gold") or row.get("final_decision") or row.get("label")
        if rid and label is not None:
            gold[rid] = str(label).strip().lower()
    return gold


def _normalize(value: str | None) -> str | None:
    if value is None:
        return None
    v = str(value).strip().strip('"').strip("'").lower()
    return v if v in LABELS else None


def evaluate(pred_path: Path, gold_map: dict[str, str] | None) -> dict:
    rows = _load_jsonl(pred_path)
    correct = 0
    total = 0
    missing = 0
    per_class: dict[str, Counter] = defaultdict(Counter)  # gold -> pred counts

    for row in rows:
        rid = str(row.get("id") or row.get("pubid") or row.get("qid") or "")
        pred = _normalize(row.get("decision") or row.get("prediction"))
        gold = _normalize(row.get("gold")) or (
            gold_map.get(rid) if gold_map else None
        )
        if gold is None:
            missing += 1
            continue
        if pred is None:
            pred = "invalid"
        total += 1
        per_class[gold][pred] += 1
        if pred == gold:
            correct += 1

    accuracy = correct / total if total else 0.0

    # Macro-F1 over the three valid classes.
    f1s = []
    for label in LABELS:
        tp = per_class[label][label]
        fp = sum(per_class[g][label] for g in LABELS if g != label)
        fn = sum(per_class[label][p] for p in per_class[label] if p != label)
        precision = tp / (tp + fp) if (tp + fp) else 0.0
        recall = tp / (tp + fn) if (tp + fn) else 0.0
        f1 = (2 * precision * recall / (precision + recall)) if (precision + recall) else 0.0
        f1s.append(f1)
    macro_f1 = sum(f1s) / len(f1s) if f1s else 0.0

    return {
        "file": str(pred_path),
        "n_scored": total,
        "n_missing_gold": missing,
        "accuracy": round(accuracy, 4),
        "macro_f1": round(macro_f1, 4),
        "per_class": {label: dict(per_class[label]) for label in LABELS},
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="PubMedQA shared evaluation")
    parser.add_argument(
        "--predictions",
        action="append",
        required=True,
        type=Path,
        help="Prediction JSONL file(s); repeat to compare multiple setups.",
    )
    parser.add_argument(
        "--gold",
        type=Path,
        default=None,
        help="Gold test split JSONL (needed if predictions lack a 'gold' field).",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Emit machine-readable JSON instead of text.",
    )
    args = parser.parse_args(argv)

    gold_map = _load_gold(args.gold) if args.gold else None
    results = [evaluate(p, gold_map) for p in args.predictions]

    if args.json:
        print(json.dumps(results, indent=2))
        return 0

    for r in results:
        print(f"\n== {r['file']} ==")
        print(f"  scored        : {r['n_scored']}")
        print(f"  missing gold  : {r['n_missing_gold']}")
        print(f"  accuracy      : {r['accuracy']}")
        print(f"  macro-F1      : {r['macro_f1']}")
        print(f"  per-class     : {r['per_class']}")

    return 0


if __name__ == "__main__":
    sys.exit(main())
