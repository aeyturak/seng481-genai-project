# Presentation Rehearsal Script — Team P06

**SENG 481 · RAG vs. Fine-Tuning on PubMedQA**
**Slot:** 10–15 minutes total, *most of it on the live demo*.
**Deadline:** upload `.pptx` to Teams by **Dec 18, 2026, 23:59**.

Target timing below = **13 minutes** (leaves 2 min buffer). Do not exceed 15.

---

## Before you present (5-minute checklist)

- [ ] Laptop charged; **charger packed**.
- [ ] `streamlit` installed: `pip install -r demo/requirements.txt`
- [ ] App launches: `streamlit run demo/app.py` → open `http://localhost:8501`
- [ ] Slides open: `demo/PubMedQA_Presentation.pptx` (Present mode)
- [ ] Fix screen: slides on one side, **app fullscreen on the other**. Close all other tabs.
- [ ] Zoom the browser to ~110% so the sidebar and tabs are readable.
- [ ] Know **two demo questions** by heart (below) so you never fumble the dropdown.
- [ ] Internet OFF is fine — the app needs **no network** (data is local). Good.

---

## Run of show (13 min)

### 0:00–0:30 · Open (Slide 1)
> "Good morning. We compared two ways to give a language model biomedical knowledge:
> retrieval and fine-tuning. We ran a controlled 2×2 benchmark on PubMedQA."

### 0:30–2:00 · Problem & research questions (Slides 2–3)
> "The model can't answer from memory alone. We asked three questions: how much does
> retrieval help, how much does fine-tuning help, and does combining them help more.
> We kept model, prompt, test set, seeds and evaluator fixed — only the method changed."

*Point at the 2×2 grid on Slide 3 — it's the mental model for the whole talk.*

### 2:00–3:30 · Data & setup (Slides 4–5)
> "500 expert questions, zero leakage into the 2,500 training questions. Reference point:
> always answering 'yes' already gives 58.4%. Everything is greedy decoding, one shared
> eval script, missing answers count as wrong."

### 3:30–5:30 · Results (Slides 6–7)
> "RAFT is most accurate at 78.4%. But look at macro-F1 (Slide 7): RAG is best at 0.575,
> and fine-tuning nearly erases the 'maybe' class — LoRA says 'maybe' only 4 times,
> RAFT 8 times, out of 500. Only 2.8% of training labels are 'maybe', so the model learns
> to avoid it."

### 5:30–6:00 · Statistics (Slide 8)
> "All accuracy gaps are significant — McNemar p < 0.001. But the RAG-vs-RAFT macro-F1
> difference is not significant. And LoRA never beat always-yes. We're honest about that."

### 6:00–7:00 · Error analysis (Slide 9)
> "With retrieval, only ~4–5% of errors are retrieval misses (~4% for RAG, 4.6% for RAFT) —
> the abstract is almost always there. The real failure is ignoring the evidence: 144 ignored-context errors for RAG."

### 7:00–7:15 · Transition to demo (Slide 10)
> "Now let's look at it live."

### 🎬 7:15–12:00 · **LIVE DEMO (~4.5 min — the centerpiece)**
Switch to the app. Walk these beats:

1. **Orientation (20s):** "Pick any of the 500 test questions. Left shows the question and
   the gold label; the four tabs are our four setups."
2. **The winning story — question `10922093`** ("Does open access endoscopy…"):
   - Baseline tab → decision **NO**, ❌ vs gold **YES**. "Without evidence it answered wrong."
   - RAG tab → **YES**, ✅. Scroll the retrieved abstracts, point at the 🎯 **gold abstract**.
   - "This is the whole thesis in one click: the evidence was available, and retrieval used it."
3. **Show the `maybe` problem — question `15388567`** ("Are sports medicine journals…"):
   - Baseline → **yes** (❌); RAG → maybe (❌); LoRA → yes (❌); **RAFT → no (✅)**.
   - "Only the fine-tuned-plus-retrieval model gets this one right — and notice LoRA
     never says maybe."
4. **The takeaway:** scroll the four decisions at the bottom. "Best accuracy doesn't mean
   best on every metric — which is exactly what the data showed."

> **If the app ever misbehaves:** it won't (no GPU, local data). But if it does — go to
> Slide 6 and narrate the chart. The demo is a bonus on top of finished results.

### 12:00–12:30 · Findings (Slide 11)
> "In short: retrieval was the biggest single factor; fine-tuning helps but costs the 'maybe'
> class; combining gives the best accuracy but not the best macro-F1."

### 12:30–13:00 · Limitations & close (Slides 12–13)
> "Limits: one 4B model, noisy training labels, an easy corpus, single training run.
> Future work: rebalance 'maybe', test bigger models. Thank you — questions welcome."

---

## Who says what (suggested split — swap as you like)

| Section | Speaker |
|---|---|
| Open, problem, design | Danya or Hani |
| Data, setup | Hani |
| Results, statistics, errors | Sema |
| **Live demo** | Ratib (built the app) or Yuşa |
| Findings, limitations, close | Danya |

*One person drives the laptop. Hand-off cleanly at the demo.*

---

## Backup demo questions (if asked "show another")

| pubid | Question | Why it's good |
|---|---|---|
| `10922093` | open access endoscopy | baseline wrong, others right |
| `15388567` | sports medicine journals | only RAFT right (base yes, RAG maybe, LoRA yes) |
| `21848798` | MiraLAX vs Golytely | only RAFT right (base no, RAG maybe, LoRA no) |
| any | pick live from dropdown | shows it works on unseen picks |

---

## Likely questions & short answers

- **"Do the answers generate live?"** → "The app shows our committed benchmark outputs and
  real retrieval; the generation pipeline is in the notebooks (Colab and Kaggle T4 GPUs, plus Yuşa's laptop GPU for RAG)."
- **"Why does RAFT lose on macro-F1?"** → "It over-predicts yes/no because 'maybe' is rare
  in training; macro-F1 weights 'maybe' equally, so it punishes that."
- **"Why did LoRA lose to always-yes?"** → "It shifts the yes/no boundary and drops 'maybe';
  on these imbalanced 3-class data that nets out below the trivial rule."
- **"Is 500 questions enough?"** → "It's the expert-labeled test set of PubMedQA; we added
  95% CIs and McNemar to quantify uncertainty."

---

## Final pre-flight (night before)

- [ ] Run `streamlit run demo/app.py` twice, confirm both demo questions load.
- [ ] Open the `.pptx` in PowerPoint (not just LibreOffice) — confirm fonts/charts render.
- [ ] Upload **report PDF + pptx** to Teams (one team rep). Deadline **Dec 18, 23:59**.
- [ ] Rehearse out loud once, timed. Aim ≤ 13:00.
