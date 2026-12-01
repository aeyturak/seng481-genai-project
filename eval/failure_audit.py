"""Failure audit for the PubMedQA 4-setup study (Role 5).

Puts every WRONG answer of each setup into one of four categories:

  Format Error     - the model gave no valid yes/no/maybe decision.
  Retrieval Miss   - (RAG / RAFT only) the ground-truth abstract was NOT in the top-5
                     retrieved abstracts, so the model could not see the evidence.
  Ignored Context  - (RAG / RAFT only) the ground-truth abstract WAS retrieved,
                     but the model still answered wrong.
  Hallucination    - (Baseline / LoRA only) no context was given and the model
                     answered wrong from its own (parametric) knowledge.

It also flags "hedged" errors: the model said "maybe" although the gold answer
was yes or no. This is reported next to the four categories.

A setup counts as retrieval-based if its file name contains "rag" or "raft"
(e.g. pred_rag.jsonl, pred_raft.jsonl). Override with --retrieval-setups.

Usage:
    python eval/failure_audit.py --gold data/test.jsonl \
        --retrieved data/test_retrieved.jsonl \
        --predictions predictions/pred_baseline.jsonl \
        --predictions predictions/pred_rag.jsonl \
        --out results/audit

Outputs (in --out):
    audit_summary.csv     one row per setup: counts of each error category
    audit_details.csv     one row per wrong answer (for manual checking)
    audit_examples.md     a few example errors per setup and category (for the report)
    retrieval_hit_rate    printed: % of questions whose gold abstract is in the top-5
"""

from __future__ import annotations

import argparse
import csv
import json
import re
from collections import Counter, defaultdict
from pathlib import Path

LABELS = ("yes", "no", "maybe")
CATEGORIES = ("Format Error", "Retrieval Miss", "Ignored Context", "Hallucination")


# ---------- loading (same rules as eval.py) ----------
def load_jsonl(path: Path) -> list[dict]:
    with path.open("r", encoding="utf-8") as fh:
        return [json.loads(line) for line in fh if line.strip()]


def row_id(row: dict) -> str:
    for key in ("pubid", "id", "qid"):
        value = row.get(key)
        if value is not None and str(value).strip() != "":
            return str(value).strip()
    return ""


def normalize(value) -> str | None:
    if value is None:
        return None
    v = str(value).strip().strip('"').strip("'").strip().rstrip(".").lower()
    return v if v in LABELS else None


def parse_raw(raw) -> tuple[str | None, str]:
    """Return (decision, reasoning) from the model's raw JSON string."""
    if not raw:
        return None, ""
    text = str(raw)
    try:
        obj = json.loads(text)
        if isinstance(obj, dict):
            return normalize(obj.get("decision")), str(obj.get("reasoning", ""))
    except (json.JSONDecodeError, TypeError):
        pass
    m = re.search(r'"decision"\s*:\s*"(yes|no|maybe)"', text, flags=re.IGNORECASE)
    return (m.group(1).lower() if m else None), text[:300]


# ---------- audit ----------
def audit_setup(name, preds_rows, gold, retrieval_rank, uses_retrieval):
    preds = {}
    for row in preds_rows:
        rid = row_id(row)
        if rid and rid not in preds:
            raw_dec, reasoning = parse_raw(row.get("raw_output"))
            dec = normalize(row.get("decision") or row.get("prediction")) or raw_dec
            preds[rid] = (dec, reasoning)

    counts = Counter()
    details = []
    for rid, g in gold.items():
        dec, reasoning = preds.get(rid, (None, "(no prediction)"))
        if dec == g["label"]:
            counts["correct"] += 1
            continue
        rank = retrieval_rank.get(rid)  # 1..5 or None
        if dec is None:
            cat = "Format Error"
        elif uses_retrieval:
            cat = "Retrieval Miss" if rank is None else "Ignored Context"
        else:
            cat = "Hallucination"
        hedged = dec == "maybe" and g["label"] in ("yes", "no")
        counts[cat] += 1
        counts["hedged"] += int(hedged)
        details.append({
            "setup": name, "pubid": rid, "question": g["question"],
            "gold": g["label"], "prediction": dec or "invalid", "category": cat,
            "hedged": "yes" if hedged else "no",
            "gold_abstract_rank": (rank if rank else "not in top-5") if uses_retrieval else "n/a (no context)",
            "model_reasoning": reasoning,
            "gold_conclusion": g["long_answer"],
        })
    counts["total"] = len(gold)
    counts["errors"] = len(details)
    return counts, details


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="PubMedQA failure audit")
    ap.add_argument("--gold", type=Path, required=True)
    ap.add_argument("--retrieved", type=Path, required=True,
                    help="Frozen top-5 retrieval results (data/test_retrieved.jsonl)")
    ap.add_argument("--predictions", type=Path, action="append", required=True)
    ap.add_argument("--retrieval-setups", nargs="*", default=None,
                    help="Setup names that use retrieval (default: names containing rag/raft)")
    ap.add_argument("--out", type=Path, default=Path("results/audit"))
    ap.add_argument("--examples", type=int, default=3, help="Examples per category in the .md file")
    args = ap.parse_args(argv)

    gold = {}
    for row in load_jsonl(args.gold):
        label = normalize(row.get("final_decision") or row.get("gold") or row.get("label"))
        if label:
            gold[row_id(row)] = {"label": label, "question": row.get("question", ""),
                                 "long_answer": row.get("long_answer", "")}

    retrieval_rank = {}
    hits = 0
    for row in load_jsonl(args.retrieved):
        rid = row_id(row)
        ids = [str(r.get("pubid")) for r in sorted(row.get("retrieved", []), key=lambda r: int(r.get("rank", 0)))]
        if rid in ids:
            retrieval_rank[rid] = ids.index(rid) + 1
            hits += 1
    print(f"Retrieval hit-rate (gold abstract in top-5): {hits}/{len(gold)} = {hits / len(gold):.1%}")

    args.out.mkdir(parents=True, exist_ok=True)
    summary_rows, all_details = [], []
    for path in args.predictions:
        name = path.stem.replace("pred_", "")
        if args.retrieval_setups is not None:
            uses_retrieval = name in args.retrieval_setups
        else:
            uses_retrieval = "rag" in name.lower() or "raft" in name.lower()
        counts, details = audit_setup(name, load_jsonl(path), gold, retrieval_rank, uses_retrieval)
        all_details += details
        summary_rows.append({
            "setup": name, "uses_retrieval": "yes" if uses_retrieval else "no",
            "total": counts["total"], "correct": counts["correct"], "errors": counts["errors"],
            **{c: counts[c] for c in CATEGORIES}, "hedged_maybe": counts["hedged"],
        })

    fields = list(summary_rows[0].keys())
    with (args.out / "audit_summary.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=fields)
        w.writeheader()
        w.writerows(summary_rows)
    if all_details:
        with (args.out / "audit_details.csv").open("w", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, fieldnames=list(all_details[0].keys()))
            w.writeheader()
            w.writerows(all_details)

    by = defaultdict(list)
    for d in all_details:
        by[(d["setup"], d["category"])].append(d)
    lines = ["# Failure audit examples\n"]
    for s in summary_rows:
        lines.append(f"## {s['setup']}\n")
        for cat in CATEGORIES:
            items = by.get((s["setup"], cat), [])
            if not items:
                continue
            lines.append(f"### {cat} ({len(items)})\n")
            for d in items[: args.examples]:
                lines += [f"- **Q:** {d['question']}",
                          f"  - Gold: {d['gold']} | Predicted: {d['prediction']} | Gold abstract rank: {d['gold_abstract_rank']}",
                          f"  - Model reasoning: {d['model_reasoning'][:300]}",
                          f"  - Study conclusion: {d['gold_conclusion'][:300]}", ""]
    (args.out / "audit_examples.md").write_text("\n".join(lines), encoding="utf-8")

    print(f"\n{'setup':<12}{'correct':>8}{'errors':>8}" + "".join(f"{c:>17}" for c in CATEGORIES) + f"{'hedged':>8}")
    for s in summary_rows:
        print(f"{s['setup']:<12}{s['correct']:>8}{s['errors']:>8}" + "".join(f"{s[c]:>17}" for c in CATEGORIES)
              + f"{s['hedged_maybe']:>8}")
    print(f"\nSaved: {args.out}/audit_summary.csv, audit_details.csv, audit_examples.md")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
