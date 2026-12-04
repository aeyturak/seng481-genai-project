"""PubMedQA 4-Setup Demo — Streamlit application.

Live, presentation-safe demo of the four setups compared in the SENG 481 project:
  1. Baseline  (question only, no context)
  2. RAG       (question + top-5 retrieved abstracts)
  3. LoRA      (QLoRA fine-tuned, question only)
  4. RAFT      (fine-tuned + retrieved abstracts)

Design notes
------------
The answers shown come from the *committed* predictions (predictions/pred_*.jsonl),
and the retrieved abstracts come from the *frozen* retrieval file (data/test_retrieved.jsonl).
This means the demo needs NO GPU and NO model loading at runtime — it cannot fail
on stage. Retrieval evidence shown is the real output of the RAG stack
(ChromaDB + bge-small-en-v1.5, top_k = 5, hit@5 = 98.2%).

Run:
    pip install streamlit
    streamlit run demo/app.py
"""

from __future__ import annotations

import json
from pathlib import Path

import streamlit as st

# --------------------------------------------------------------------------- #
# Paths — work both from demo/ and from the repo root
# --------------------------------------------------------------------------- #
HERE = Path(__file__).resolve().parent
CANDIDATES = [HERE / "demo_data", HERE.parent / "predictions", HERE.parent / "data"]

def _find(name: str) -> Path | None:
    for base in CANDIDATES:
        p = base / name
        if p.is_file():
            return p
    return None

PRED_FILES = {s: _find(f"pred_{s}.jsonl") for s in ("baseline", "rag", "lora", "raft")}
TEST_FILE = _find("test.jsonl")
RETRIEVED_FILE = _find("test_retrieved.jsonl")

# --------------------------------------------------------------------------- #
# Loading (cached so the app is instant after first paint)
# --------------------------------------------------------------------------- #
def _load_jsonl(path: Path | None) -> list[dict]:
    if not path or not path.is_file():
        return []
    rows = []
    with path.open(encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    return rows


@st.cache_data(show_spinner=False)
def load_all():
    test_rows = _load_jsonl(TEST_FILE)
    test_by_id = {r["pubid"]: r for r in test_rows}

    preds: dict[str, dict[str, dict]] = {}
    for setup, path in PRED_FILES.items():
        preds[setup] = {r["pubid"]: r for r in _load_jsonl(path)}

    retrieved = {}
    for row in _load_jsonl(RETRIEVED_FILE):
        retrieved[row["pubid"]] = row.get("retrieved", [])

    return test_rows, test_by_id, preds, retrieved


TEST_ROWS, TEST_BY_ID, PREDS, RETRIEVED = load_all()

SETUPS = [
    ("baseline", "1 · Baseline", "Question only — no context"),
    ("rag", "2 · RAG", "Question + top-5 retrieved abstracts"),
    ("lora", "3 · LoRA", "Fine-tuned (QLoRA), question only"),
    ("raft", "4 · RAFT", "Fine-tuned + retrieved abstracts"),
]

DECISION_COLOR = {"yes": "#1a7f37", "no": "#cf222e", "maybe": "#9a6700"}
DECISION_BG = {"yes": "#dafbe1", "no": "#ffebe9", "maybe": "#fff8c5"}

# polish #1: cap displayed reasoning so long answers don't become a wall of text
REASONING_CAP = 400


def decision_badge(decision: str, big: bool = False) -> str:
    """Coloured pill for a decision. `big=True` for the headline (readable from the back)."""
    d = (decision or "invalid").lower()
    fg = DECISION_COLOR.get(d, "#57606a")
    bg = DECISION_BG.get(d, "#f6f8fa")
    if big:
        return (
            f"<span style='background:{bg};color:{fg};padding:8px 20px;"
            f"border-radius:12px;font-weight:800;font-size:1.5rem;"
            f"letter-spacing:0.5px'>{d.upper()}</span>"
        )
    return (
        f"<span style='background:{bg};color:{fg};padding:4px 14px;"
        f"border-radius:10px;font-weight:700;font-size:1.05rem'>{d.upper()}</span>"
    )


def parse_reasoning(raw: str) -> str:
    """Extract the 'reasoning' field from the model's raw JSON string."""
    if not raw:
        return ""
    try:
        obj = json.loads(raw)
        if isinstance(obj, dict):
            return str(obj.get("reasoning", "")).strip()
    except (json.JSONDecodeError, TypeError):
        pass
    return raw.strip()


def clamp(text: str, cap: int = REASONING_CAP) -> str:
    text = (text or "").strip()
    return text if len(text) <= cap else text[:cap].rstrip() + " …"


def story_line(gold: str) -> str:
    """One-line explanation of *this question's* outcome across the four setups."""
    dec = {s: (PREDS.get(s, {}).get(_current_pubid, {}) or {}).get("decision", "—")
           for s, _, _ in SETUPS}
    right = [name.split(" · ")[1] for (s, name, _) in SETUPS if dec[s] == gold]
    wrong = [name.split(" · ")[1] for (s, name, _) in SETUPS if dec[s] != gold]
    if len(right) == 4:
        return "All four setups answered this one correctly."
    if len(right) == 0:
        return "None of the setups got this one right — a genuine hard case."
    parts = []
    base = dec["baseline"]
    if base == "maybe" and base != gold:
        parts.append("the baseline **hedged** (\"maybe\")")
    elif base != gold:
        parts.append("the baseline answered wrong")
    if dec["rag"] == gold and base != gold:
        parts.append("adding retrieved context fixed it (RAG ✅)")
    if "RAFT" in right:
        parts.append("RAFT also used the evidence correctly")
    lead = "; ".join(parts) if parts else f"correct: {', '.join(right)}"
    return f"{lead[:1].upper() + lead[1:]} — wrong: {', '.join(wrong) if wrong else 'none'}."


# set below once the selection is known; referenced by story_line()
_current_pubid = ""


# --------------------------------------------------------------------------- #
# UI
# --------------------------------------------------------------------------- #
st.set_page_config(page_title="PubMedQA · RAG vs Fine-Tuning", page_icon="🧬", layout="wide")

st.title("🧬 PubMedQA — RAG vs. Fine-Tuning")
st.caption(
    "Four configurations of **Qwen3-4B-Instruct-2507** on the same 500 expert-labeled "
    "test questions. Answers shown are the committed benchmark results; retrieval "
    "evidence is the frozen top-5 output of the RAG stack (ChromaDB + bge-small-en-v1.5)."
)

# --- Sidebar: choose a question ------------------------------------------- #
with st.sidebar:
    st.header("Choose a test question")
    st.caption(f"{len(TEST_ROWS)} questions available. Type to filter.")

    options = [f"{r['pubid']} — {r['question'][:70]}" for r in TEST_ROWS]
    choice = st.selectbox("Question", options, index=0)

    st.divider()
    st.subheader("Benchmark on all 500 questions")
    st.markdown(
        """
| Setup | Accuracy | Macro-F1 |
|---|---|---|
| Baseline | 37.4% | 0.323 |
| RAG | 70.0% | **0.575** |
| LoRA | 55.6% | 0.399 |
| **RAFT** | **78.4%** | 0.556 |

*Always-"yes" reference: 58.4%*
"""
    )
    st.caption("Retrieval hit-rate (gold abstract in top-5): **98.2%**")

if not TEST_ROWS:
    st.error(
        "**No test data found.** The demo needs the frozen split and retrieval files.\n\n"
        "Place `test.jsonl` and `test_retrieved.jsonl` in `data/` — they are **not** "
        "tracked in Git and live in the shared Google Drive folder "
        "(see the project README). The four `pred_*.jsonl` are committed under "
        "`demo/demo_data/`.\n\n"
        f"Searched: {', '.join(str(c) for c in CANDIDATES)}"
    )
    st.stop()

sel_pubid = choice.split(" — ", 1)[0]
_current_pubid = sel_pubid
row = TEST_BY_ID.get(sel_pubid, {})

# --- Question + gold ------------------------------------------------------- #
st.subheader("Question")
st.markdown(f"**{row.get('question', '')}**")

gold = row.get("final_decision", "")
colg, _ = st.columns([1, 4])
with colg:
    st.markdown("**Gold label**")
    st.markdown(decision_badge(gold, big=True), unsafe_allow_html=True)

if row.get("long_answer"):
    with st.expander("Show the study's conclusion (gold answer text)"):
        st.write(row["long_answer"])

# polish #3: one-line story for this specific question
st.info(story_line(gold), icon="🔎")

st.divider()

# --- The four setups ------------------------------------------------------- #
st.subheader("The four setups")
tabs = st.tabs([label for _, label, _ in SETUPS])

for tab, (setup, label, desc) in zip(tabs, SETUPS):
    with tab:
        st.caption(desc)
        pred = PREDS.get(setup, {}).get(sel_pubid)
        if not pred:
            st.info("No prediction stored for this question in this setup.")
            continue

        dec = pred.get("decision", "invalid")
        reasoning = parse_reasoning(pred.get("raw_output", ""))

        c1, c2 = st.columns([1, 5])
        with c1:
            st.markdown(decision_badge(dec, big=True), unsafe_allow_html=True)
        with c2:
            correct = (dec == gold)
            st.markdown(
                "### ✅ **Correct**" if correct else f"### ❌ Incorrect  ·  gold: **{gold}**"
            )

        st.markdown("**Model reasoning**")
        st.write(clamp(reasoning) if reasoning else "*(none)*")
        if len(reasoning) > REASONING_CAP:
            with st.expander("Show full reasoning"):
                st.write(reasoning)

        # RAG / RAFT: show the retrieved evidence (the real frozen retrieval)
        if setup in ("rag", "raft"):
            st.markdown("**Retrieved abstracts (top-5, frozen)**")
            items = RETRIEVED.get(sel_pubid, [])
            for it in sorted(items, key=lambda x: x.get("rank", 0)):
                rank = it.get("rank")
                pid = str(it.get("pubid"))
                score = it.get("score", 0.0)
                text = it.get("text", "")
                is_gold = (pid == sel_pubid)
                tag = " 🎯 *gold abstract*" if is_gold else ""
                header = f"**#{rank}**  ·  pubid {pid}  ·  sim {score:.3f}{tag}"
                with st.expander(header, expanded=is_gold):
                    st.write(text[:1200] + ("…" if len(text) > 1200 else ""))

st.divider()

# --- Quick side-by-side summary ------------------------------------------- #
st.subheader("All setups at a glance")
cols = st.columns(4)
for col, (setup, label, _) in zip(cols, SETUPS):
    pred = PREDS.get(setup, {}).get(sel_pubid, {})
    dec = pred.get("decision", "—")
    ok = "✅" if dec == gold else "❌"
    with col:
        st.markdown(f"**{label.split(' · ')[1]}**")
        st.markdown(decision_badge(dec), unsafe_allow_html=True)
        st.caption(f"{ok} vs gold *{gold}*")

st.caption(
    "Demonstration of committed benchmark artifacts. Full pipeline: "
    "`notebooks/01…04` · evaluation: `eval/eval.py` · error audit: `eval/failure_audit.py`."
)
