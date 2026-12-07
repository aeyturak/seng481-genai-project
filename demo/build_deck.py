"""Generate the SENG 481 final-presentation deck (13 slides, <=15 required).

Run from the repo root:
    python demo/build_deck.py
Produces: demo/PubMedQA_Presentation.pptx
All numbers are taken from the committed benchmark artifacts (verified).
"""
from __future__ import annotations

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR

HERE = Path(__file__).resolve().parent
OUT = HERE / "PubMedQA_Presentation.pptx"
ASSETS = HERE / "_assets"
ASSETS.mkdir(exist_ok=True)

# ---- Palette -------------------------------------------------------------
NAVY = RGBColor(0x1F, 0x2A, 0x44)
ACCENT = RGBColor(0x2E, 0x6F, 0xB5)
GREEN = RGBColor(0x1A, 0x7F, 0x37)
RED = RGBColor(0xCF, 0x22, 0x2E)
AMBER = RGBColor(0x9A, 0x67, 0x00)
GREY = RGBColor(0x57, 0x60, 0x6A)
LIGHT = RGBColor(0xF6, 0xF8, 0xFA)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)

SETUPS = ["Baseline", "RAG", "LoRA", "RAFT"]
ACC = [37.4, 70.0, 55.6, 78.4]
F1 = [0.323, 0.575, 0.399, 0.556]
MAYBE_RECALL = [37.5, 30.0, 2.5, 2.5]  # percent

# ---- Chart 1: accuracy + macro-F1 --------------------------------------- #
def make_chart() -> Path:
    fig, ax = plt.subplots(figsize=(9, 4.6), dpi=200)
    x = np.arange(len(SETUPS))
    w = 0.38
    b1 = ax.bar(x - w/2, ACC, w, label="Accuracy (%)", color="#2E6FB5")
    b2 = ax.bar(x + w/2, [f*100 for f in F1], w, label="Macro-F1 (×100)", color="#9AC1E5")
    ax.set_xticks(x); ax.set_xticklabels(SETUPS, fontsize=12)
    ax.set_ylabel("Score", fontsize=12)
    ax.set_ylim(0, 90)
    ax.axhline(58.4, ls="--", color="#CF222E", lw=1.2)
    ax.text(3.42, 59.5, 'always-"yes" 58.4%', color="#CF222E", fontsize=9, ha="right")
    ax.legend(frameon=False, fontsize=11, loc="upper left")
    for bars, vals in ((b1, ACC), (b2, [f*100 for f in F1])):
        for r, v in zip(bars, vals):
            ax.text(r.get_x()+r.get_width()/2, v+1.2, f"{v:.1f}", ha="center", fontsize=9)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    ax.grid(axis="y", color="#E0E4E8"); ax.set_axisbelow(True)
    plt.tight_layout()
    p = ASSETS / "chart_results.png"; fig.savefig(p); plt.close(fig)
    return p

# ---- Chart 2: per-class recall ("maybe" collapse) ---------------------- #
def make_recall_chart() -> Path:
    data = {
        "Baseline": [43.8, 26.2, 37.5],
        "RAG": [77.1, 67.3, 30.0],
        "LoRA": [55.8, 67.9, 2.5],
        "RAFT": [86.3, 82.7, 2.5],
    }
    classes = ["yes", "no", "maybe"]
    fig, ax = plt.subplots(figsize=(9, 4.2), dpi=200)
    x = np.arange(len(SETUPS)); w = 0.26
    colors = ["#2E6FB5", "#57A773", "#E0A100"]
    for j, c in enumerate(classes):
        vals = [data[s][j] for s in SETUPS]
        bars = ax.bar(x + (j-1)*w, vals, w, label=c, color=colors[j])
        for r, v in zip(bars, vals):
            ax.text(r.get_x()+r.get_width()/2, v+1, f"{v:.0f}", ha="center", fontsize=8)
    ax.set_xticks(x); ax.set_xticklabels(SETUPS, fontsize=12)
    ax.set_ylabel("Recall (%)", fontsize=12); ax.set_ylim(0, 100)
    ax.legend(title="Gold class", frameon=False, fontsize=10, ncol=3, loc="upper center")
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    ax.grid(axis="y", color="#E0E4E8"); ax.set_axisbelow(True)
    plt.tight_layout()
    p = ASSETS / "chart_recall.png"; fig.savefig(p); plt.close(fig)
    return p

# ---- Helpers ------------------------------------------------------------- #
prs = Presentation()
prs.slide_width = Inches(13.333)
prs.slide_height = Inches(7.5)
BLANK = prs.slide_layouts[6]
SW, SH = prs.slide_width, prs.slide_height


def add_slide():
    return prs.slides.add_slide(BLANK)


def box(slide, l, t, w, h, fill=None, line=None):
    from pptx.enum.shapes import MSO_SHAPE
    shp = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, l, t, w, h)
    if fill is None:
        shp.fill.background()
    else:
        shp.fill.solid(); shp.fill.fore_color.rgb = fill
    if line is None:
        shp.line.fill.background()
    else:
        shp.line.color.rgb = line
    shp.shadow.inherit = False
    return shp


def text(slide, l, t, w, h, s, size=18, bold=False, color=NAVY,
         align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP, font="Calibri"):
    tb = slide.shapes.add_textbox(l, t, w, h)
    tf = tb.text_frame; tf.word_wrap = True
    tf.vertical_anchor = anchor
    tf.margin_left = Pt(4); tf.margin_right = Pt(4)
    lines = s.split("\n")
    for i, line in enumerate(lines):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        r = p.add_run(); r.text = line
        r.font.size = Pt(size); r.font.bold = bold
        r.font.color.rgb = color; r.font.name = font
    return tb


def bullets(slide, l, t, w, h, items, size=18, color=NAVY, gap=6):
    tb = slide.shapes.add_textbox(l, t, w, h)
    tf = tb.text_frame; tf.word_wrap = True
    for i, it in enumerate(items):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.space_after = Pt(gap)
        r = p.add_run(); r.text = f"•  {it}"
        r.font.size = Pt(size); r.font.color.rgb = color; r.font.name = "Calibri"
    return tb


def header(slide, title, kicker=None):
    box(slide, 0, 0, SW, Inches(0.12), fill=ACCENT)
    if kicker:
        text(slide, Inches(0.55), Inches(0.42), Inches(12), Inches(0.4),
             kicker.upper(), size=12, bold=True, color=ACCENT)
        text(slide, Inches(0.55), Inches(0.78), Inches(12.2), Inches(0.8),
             title, size=30, bold=True, color=NAVY)
    else:
        text(slide, Inches(0.55), Inches(0.5), Inches(12.2), Inches(0.9),
             title, size=30, bold=True, color=NAVY)


def footer(slide, n):
    text(slide, Inches(11.9), Inches(7.05), Inches(1.2), Inches(0.35),
         f"{n} / 13", size=10, color=GREY, align=PP_ALIGN.RIGHT)
    text(slide, Inches(0.55), Inches(7.05), Inches(8), Inches(0.35),
         "SENG 481 · Team P06 · RAG vs. Fine-Tuning on PubMedQA", size=9, color=GREY)


def kpi(slide, l, t, w, h, big, label, color):
    """A KPI card: filled background + big value stacked above a small label.

    Text boxes are sized to fit *inside* the card and never bleed into neighbours.
    """
    box(slide, l, t, w, h, fill=LIGHT)
    # big number: top ~60% of the card
    text(slide, l, t + Inches(0.06), w, Inches(h.inches * 0.55), big,
         size=30, bold=True, color=color, align=PP_ALIGN.CENTER,
         anchor=MSO_ANCHOR.MIDDLE)
    # label: bottom ~40% of the card
    text(slide, l, t + Inches(h.inches * 0.58), w, Inches(h.inches * 0.36), label,
         size=11, color=GREY, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.TOP)


# ==========================================================================
# SLIDE 1 — Title
# ==========================================================================
s = add_slide()
box(s, 0, 0, SW, SH, fill=NAVY)
box(s, 0, Inches(2.2), Inches(0.18), Inches(3.2), fill=ACCENT)
text(s, Inches(0.9), Inches(1.7), Inches(11.6), Inches(0.5),
     "SENG 481 · INTRODUCTION TO GENERATIVE AI · FINAL PROJECT", size=14, bold=True,
     color=RGBColor(0x9A, 0xC1, 0xE5))
text(s, Inches(0.9), Inches(2.35), Inches(11.6), Inches(1.9),
     "RAG vs. Fine-Tuning:\nAn Experimental Comparison on PubMedQA",
     size=42, bold=True, color=WHITE)
text(s, Inches(0.9), Inches(4.55), Inches(11.6), Inches(0.6),
     "A controlled 2 × 2 benchmark of retrieval and parameter-efficient fine-tuning",
     size=18, color=RGBColor(0xC9, 0xD6, 0xE3))
text(s, Inches(0.9), Inches(5.65), Inches(11.6), Inches(0.5),
     "Team P06  ·  Ankara Science University  ·  December 2026",
     size=15, bold=True, color=WHITE)
text(s, Inches(0.9), Inches(6.12), Inches(11.6), Inches(0.9),
     "Danya Özdil  ·  Hani Al-Shalal  ·  Sema Şahin\n"
     "Yuşa Alperen Turak  ·  Emmanuel Alabi  ·  Ratib Mosleh",
     size=13, color=RGBColor(0x9A, 0xC1, 0xE5))
footer(s, 1)

# ==========================================================================
# SLIDE 2 — The problem / motivation
# ==========================================================================
s = add_slide()
header(s, "The problem: knowledge-dependent questions",
       "Why this matters")
text(s, Inches(0.55), Inches(1.75), Inches(12), Inches(0.5),
     "A 4B model cannot answer “Does open access endoscopy close the door to an "
     "adequately informed patient?” from memory.", size=18, color=GREY)
bullets(s, Inches(0.55), Inches(2.5), Inches(7.4), Inches(3.8), [
    "Biomedical answers live in one specific study, not in general knowledge.",
    "Without evidence the model guesses — or avoids committing by answering “maybe”.",
    "Two common fixes: retrieval (RAG) and fine-tuning (LoRA).",
    "Do they help, and does combining them (RAFT) help more?",
], size=18)
# side card
box(s, Inches(8.3), Inches(2.5), Inches(4.5), Inches(3.6), fill=LIGHT)
text(s, Inches(8.55), Inches(2.7), Inches(4.0), Inches(3.3),
     "Our research questions\n\n"
     "RQ1  How much does retrieval help?\n\n"
     "RQ2  How much does fine-tuning help?\n\n"
     "RQ3  Does combining both add more?",
     size=14, color=NAVY)
footer(s, 2)

# ==========================================================================
# SLIDE 3 — Approach: controlled 2x2 design
# ==========================================================================
s = add_slide()
header(s, "A controlled 2 × 2 design", "Method")
text(s, Inches(0.55), Inches(1.7), Inches(12), Inches(0.5),
     "Everything held constant except the method: model, prompt, test set, seeds, decoding, evaluator.",
     size=17, color=GREY)
# 2x2 grid — geometry matched to the hand-tuned deck (see dump_slide3)
gx, gy = Inches(1.2), Inches(2.55)
col_gap = Inches(5.6)          # second column x-offset
cw, ch = Inches(4.6), Inches(1.35)
box(s, gx, gy, col_gap, Inches(0.5), fill=LIGHT)
text(s, gx, gy + Inches(0.03), col_gap, Inches(0.45), "No retrieval", size=13, bold=True, color=GREY, align=PP_ALIGN.CENTER)
box(s, gx + col_gap, gy, col_gap, Inches(0.5), fill=LIGHT)
text(s, gx + col_gap, gy + Inches(0.03), col_gap, Inches(0.45), "Top-5 retrieval", size=13, bold=True, color=GREY, align=PP_ALIGN.CENTER)
# body cells row 1 (no fine-tune)
box(s, gx, gy + Inches(0.55), cw, ch, fill=LIGHT, line=RGBColor(0xD0, 0xD7, 0xDE))
text(s, gx, gy + Inches(0.7), cw, Inches(0.6), "1 · Baseline", size=20, bold=True, color=NAVY, align=PP_ALIGN.CENTER)
text(s, gx, gy + Inches(1.3), cw, Inches(0.5), "question only", size=13, color=GREY, align=PP_ALIGN.CENTER)
box(s, gx + col_gap, gy + Inches(0.55), cw, ch, fill=LIGHT, line=RGBColor(0xD0, 0xD7, 0xDE))
text(s, gx + col_gap, gy + Inches(0.7), cw, Inches(0.6), "2 · RAG", size=20, bold=True, color=ACCENT, align=PP_ALIGN.CENTER)
text(s, gx + col_gap, gy + Inches(1.3), cw, Inches(0.5), "question + 5 abstracts", size=13, color=GREY, align=PP_ALIGN.CENTER)
# row 2 (fine-tune)
box(s, gx, gy + Inches(2.05), cw, ch, fill=LIGHT, line=RGBColor(0xD0, 0xD7, 0xDE))
text(s, gx, gy + Inches(2.2), cw, Inches(0.6), "3 · LoRA", size=20, bold=True, color=NAVY, align=PP_ALIGN.CENTER)
text(s, gx, gy + Inches(2.8), cw, Inches(0.5), "QLoRA fine-tuned, question only", size=13, color=GREY, align=PP_ALIGN.CENTER)
box(s, gx + col_gap, gy + Inches(2.05), cw, ch, fill=RGBColor(0xE8, 0xF1, 0xFA), line=ACCENT)
text(s, gx + col_gap, gy + Inches(2.2), cw, Inches(0.6), "4 · RAFT", size=20, bold=True, color=ACCENT, align=PP_ALIGN.CENTER)
text(s, gx + col_gap, gy + Inches(2.8), cw, Inches(0.5), "fine-tuned + retrieved abstracts", size=13, color=GREY, align=PP_ALIGN.CENTER)
# row labels — aligned to the two body rows
text(s, Inches(0.35), gy + Inches(0.7), Inches(0.9), Inches(0.5), "no\nFT", size=12, bold=True, color=GREY, align=PP_ALIGN.CENTER)
text(s, Inches(0.35), gy + Inches(2.2), Inches(0.9), Inches(0.5), "FT", size=12, bold=True, color=GREY, align=PP_ALIGN.CENTER)
footer(s, 3)

# ==========================================================================
# SLIDE 4 — Data
# ==========================================================================
s = add_slide()
header(s, "Data: PubMedQA, frozen and leak-free", "Method")
# table — aligned columns, numeric columns centred
rows = [
    ("Split", "Source", "Size", "yes / no / maybe"),
    ("Test", "PQA-L (expert)", "500", "292 / 168 / 40"),
    ("Train", "PubMedQA, rebalanced", "2,500", "1,260 / 1,170 / 70"),
    ("Corpus", "PubMed abstracts", "10,000", "—"),
]
ty = Inches(1.95)
row_h = Inches(0.62)
# explicit column geometry: x-start and width for each of the 4 columns, summed to 12.2"
colx = [Inches(0.55), Inches(2.05), Inches(6.55), Inches(8.85)]
colw = [Inches(1.50), Inches(4.50), Inches(2.30), Inches(3.90)]
# which columns are numeric / centre-aligned (Size and the label distribution)
centre = [False, False, True, True]
for ri, row in enumerate(rows):
    y = ty + row_h * ri
    fill = NAVY if ri == 0 else (LIGHT if ri % 2 == 0 else WHITE)
    box(s, Inches(0.55), y, Inches(12.2), row_h, fill=fill)
    for ci, val in enumerate(row):
        text(s, colx[ci] + Inches(0.12), y + Inches(0.12), colw[ci] - Inches(0.24), Inches(0.4),
             val, size=15, bold=(ri == 0),
             color=WHITE if ri == 0 else NAVY,
             align=PP_ALIGN.CENTER if centre[ci] else PP_ALIGN.LEFT)
bullets(s, Inches(0.55), Inches(4.75), Inches(12), Inches(2.0), [
    "Zero PubMed-ID overlap between train and test (verified).",
    "Training set rebalanced: an initial PQA-A sample was 93% “yes” with no “maybe”.",
    "Only 2.8% of training labels are “maybe” vs. 8.0% in the test set — a challenge we return to.",
    'Reference point: always answering “yes” gives 58.4% accuracy.',
], size=15, gap=4)
footer(s, 4)

# ==========================================================================
# SLIDE 5 — Setup: model, prompt, retrieval, fine-tuning
# ==========================================================================
s = add_slide()
header(s, "Setup: locked model, prompt and stack", "Method")
cards = [
    ("Model", "Qwen/Qwen3-4B-Instruct-2507\nfrozen across all four setups", ACCENT),
    ("Prompt", "strict JSON: {reasoning, decision}\ndecision ∈ {yes, no, maybe}", ACCENT),
    ("Retrieval", "bge-small-en-v1.5 + ChromaDB\ntop-5, frozen once, shared by RAG & RAFT", ACCENT),
    ("Fine-tuning", "4-bit QLoRA (Unsloth)\nr=16, α=32, lr 2e-4, 2 epochs", ACCENT),
]
cw2 = Inches(5.9); ch2 = Inches(1.55)
positions = [(Inches(0.55), Inches(1.85)), (Inches(6.85), Inches(1.85)),
             (Inches(0.55), Inches(3.65)), (Inches(6.85), Inches(3.65))]
for (title, body, c), (x, y) in zip(cards, positions):
    box(s, x, y, cw2, ch2, fill=LIGHT)
    box(s, x, y, Inches(0.12), ch2, fill=c)
    text(s, x+Inches(0.3), y+Inches(0.12), cw2-Inches(0.4), Inches(0.4), title, size=16, bold=True, color=NAVY)
    text(s, x+Inches(0.3), y+Inches(0.6), cw2-Inches(0.4), Inches(0.8), body, size=13, color=GREY)
text(s, Inches(0.55), Inches(5.6), Inches(12.2), Inches(1.0),
     "Evaluated on the same 500 questions with a shared script; greedy decoding (temp 0).\n"
     "Missing prediction or out-of-label answer counts as wrong — no credit for skipping.",
     size=15, color=GREY)
footer(s, 5)

# ==========================================================================
# SLIDE 6 — Results (chart + KPIs)
# ==========================================================================
s = add_slide()
header(s, "Results: RAFT most accurate, RAG best macro-F1", "Results")
chart = make_chart()
# Chart aspect is ~1.96:1. Place it left, bounded so it never reaches the KPI column.
chart_w = Inches(8.35)
chart_h = Inches(8.35 / 1.959)
s.shapes.add_picture(str(chart), Inches(0.45), Inches(1.75), width=chart_w, height=chart_h)
# KPI column — 4 cards, evenly spaced with gaps, all inside the slide
kx = Inches(9.15); kw = Inches(3.75); kh = Inches(1.02); gap = Inches(0.16)
start_top = Inches(1.78)
kpis = [
    ("78.4%", "RAFT accuracy (best)", GREEN),
    ("0.575", "RAG macro-F1 (best)", ACCENT),
    ("98.2%", "retrieval hit-rate (top-5)", ACCENT),
    ("37.4%", "baseline (worst)", RED),
]
for i, (big, label, color) in enumerate(kpis):
    kpi(s, kx, start_top + i * (kh + gap), kw, kh, big, label, color)
footer(s, 6)

# ==========================================================================
# SLIDE 7 — The surprise: "maybe" collapse
# ==========================================================================
s = add_slide()
header(s, "The surprise: fine-tuning erases “maybe”", "Results")
chart = make_recall_chart()
s.shapes.add_picture(str(chart), Inches(0.4), Inches(1.7), width=Inches(8.3))
box(s, Inches(8.95), Inches(1.8), Inches(3.95), Inches(4.6), fill=LIGHT)
text(s, Inches(9.15), Inches(2.0), Inches(3.6), Inches(4.3),
     "Why the ranking flips\n\n"
     "RAFT wins on accuracy but loses on macro-F1.\n\n"
     "Fine-tuned models call “maybe” almost never "
     "(LoRA 4×, RAFT 8×), yet 40 test items are “maybe”.\n\n"
     "Cause: only 2.8% of training labels are “maybe”.\n\n"
     "RAG keeps saying “maybe” (88×) and finds 30% of them.",
     size=13, color=NAVY)
footer(s, 7)

# ==========================================================================
# SLIDE 8 — Statistical rigor
# ==========================================================================
s = add_slide()
header(s, "Are the differences real? Statistical checks", "Results")
bullets(s, Inches(0.55), Inches(1.75), Inches(12), Inches(4.5), [
    "95% confidence intervals (Wilson for accuracy, bootstrap for macro-F1) on all 500 questions.",
    "Exact McNemar test for every pair — e.g. RAFT vs. RAG: 70 questions only-RAFT right, 28 only-RAG (p < 0.001).",
    "Every accuracy difference is significant (p < 0.001).",
    "BUT: RAG vs. RAFT macro-F1 (0.575 vs. 0.556) is NOT significant — bootstrap CI includes 0.",
    'LoRA (55.6%) is NOT significantly better than always saying “yes” (58.4%).',
], size=17, gap=10)
box(s, Inches(0.55), Inches(5.7), Inches(12.2), Inches(0.9), fill=RGBColor(0xFF,0xF8,0xC5))
text(s, Inches(0.8), Inches(5.85), Inches(11.8), Inches(0.7),
     "Honest reading: RAFT is the most accurate, but RAG's edge over RAFT on macro-F1 is within noise.",
     size=15, bold=True, color=AMBER)
footer(s, 8)

# ==========================================================================
# SLIDE 9 — Error analysis
# ==========================================================================
s = add_slide()
header(s, "Error analysis: retrieval is not the bottleneck", "Analysis")
# 4 category cards — symmetric row, equal gutters
cats = [
    ("Format errors", "0", "in all four setups", GREEN),
    ("Retrieval miss", "6 / 5", "RAG / RAFT (out of 500)", ACCENT),
    ("Ignored context", "144 / 103", "RAG / RAFT — evidence present, still wrong", RED),
    ("Hallucination", "313 / 222", "baseline / LoRA (no context)", RED),
]
left_margin = Inches(0.55)
total_w = Inches(12.23)
gutter = Inches(0.15)
cw3 = (total_w - gutter * 3) / 4          # four equal cards spanning the content width
ch3 = Inches(1.75)
for i, (t, big, sub, c) in enumerate(cats):
    x = left_margin + i * (cw3 + gutter)
    box(s, x, Inches(1.8), cw3, ch3, fill=LIGHT)
    text(s, x, Inches(1.92), cw3, Inches(0.4), t, size=14, bold=True, color=GREY, align=PP_ALIGN.CENTER)
    text(s, x, Inches(2.30), cw3, Inches(0.7), big, size=28, bold=True, color=c, align=PP_ALIGN.CENTER)
    text(s, x + Inches(0.12), Inches(3.02), cw3 - Inches(0.24), Inches(0.5), sub,
         size=10, color=GREY, align=PP_ALIGN.CENTER)
bullets(s, Inches(0.55), Inches(3.9), Inches(12), Inches(2.6), [
    "Baseline hedges: 180 of its 313 errors are “maybe” where the answer is yes/no.",
    "With retrieval, only ~4–5% of errors are retrieval misses — the abstract is almost always there.",
    "The dominant remaining error is ignored context: the model reads a side finding over the conclusion.",
], size=16, gap=8)
footer(s, 9)

# ==========================================================================
# SLIDE 10 — Demo (the centerpiece; presenters switch to live app)
# ==========================================================================
s = add_slide()
box(s, 0, 0, SW, SH, fill=NAVY)
box(s, 0, Inches(2.3), Inches(0.18), Inches(2.6), fill=ACCENT)
text(s, Inches(0.9), Inches(2.0), Inches(11.6), Inches(0.6),
     "LIVE DEMONSTRATION", size=20, bold=True, color=RGBColor(0x9A,0xC1,0xE5))
text(s, Inches(0.9), Inches(2.6), Inches(11.6), Inches(1.4),
     "Try it yourself: the PubMedQA demo app", size=40, bold=True, color=WHITE)
text(s, Inches(0.9), Inches(4.1), Inches(11.6), Inches(2.2),
     "Pick any of the 500 test questions and compare all four setups side by side:\n"
     "the decision, the model's reasoning, and the abstracts each retrieval setup read.\n\n"
     "Streamlit app  ·  demo/app.py  ·  http://localhost:8501",
     size=18, color=RGBColor(0xC9,0xD6,0xE3))
footer(s, 10)

# ==========================================================================
# SLIDE 11 — Discussion / findings
# ==========================================================================
s = add_slide()
header(s, "Findings", "Discussion")
findings = [
    ("RQ1 — Retrieval", "Largest single gain: +32.6 pts. Grounding beats memory.", ACCENT),
    ("RQ2 — Fine-tuning", "Helps (+18.2 pts) but changes behaviour: stops hedging, loses “maybe”.", ACCENT),
    ("RQ3 — Combined (RAFT)", "Best accuracy (78.4%), but not additive (+41 vs. +51 expected).", GREEN),
    ("Metric matters", "On macro-F1, RAG (0.575) matches or beats RAFT (0.556).", AMBER),
]
y = Inches(1.75)
for t, body, c in findings:
    box(s, Inches(0.55), y, Inches(12.2), Inches(1.1), fill=LIGHT)
    box(s, Inches(0.55), y, Inches(0.12), Inches(1.1), fill=c)
    text(s, Inches(0.85), y+Inches(0.12), Inches(3.4), Inches(0.8), t, size=16, bold=True, color=NAVY)
    text(s, Inches(4.3), y+Inches(0.18), Inches(8.2), Inches(0.8), body, size=15, color=GREY)
    y += Inches(1.25)
text(s, Inches(0.55), Inches(6.75), Inches(12), Inches(0.4),
     "Consistent with Ovadia et al. (2024) and Soudani et al. (2024): retrieval often wins for knowledge-dependent questions.",
     size=12, color=GREY)
footer(s, 11)

# ==========================================================================
# SLIDE 12 — Limitations & future work
# ==========================================================================
s = add_slide()
header(s, "Limitations and future work", "Discussion")
bullets(s, Inches(0.55), Inches(1.8), Inches(6.2), Inches(4.8), [
    "Single 4B model — larger models may differ.",
    "Train labels partially auto-generated (noisier than test).",
    "Only 2.8% “maybe” in training → minority class lost.",
    "Corpus contains every test abstract → retrieval easier than real search.",
    "One training run per setup (seed variance not measured).",
], size=16, gap=8)
box(s, Inches(7.05), Inches(1.85), Inches(5.7), Inches(4.6), fill=LIGHT)
text(s, Inches(7.3), Inches(2.05), Inches(5.2), Inches(4.2),
     "Future work\n\n"
     "•  Upsample / reweight the “maybe” class.\n"
     "•  Test 7B–14B models.\n"
     "•  Evaluate on other biomedical QA sets.\n"
     "•  Multiple seeds for variance estimates.\n"
     "•  Manual review of the rule-based error labels.",
     size=15, color=NAVY)
footer(s, 12)

# ==========================================================================
# SLIDE 13 — Conclusion + thank you
# ==========================================================================
s = add_slide()
box(s, 0, 0, SW, SH, fill=NAVY)
text(s, Inches(0.9), Inches(0.8), Inches(11.6), Inches(0.9),
     "Conclusion", size=32, bold=True, color=WHITE)
text(s, Inches(0.9), Inches(2.0), Inches(11.6), Inches(3.0),
     "Retrieval gave the biggest improvement (70.0%).\n"
     "Fine-tuning alone helped less (55.6%).\n"
     "Combining both (RAFT) gave the best accuracy (78.4%).\n\n"
     "But fine-tuning costs the model its ability to say “maybe” — "
     "so RAG remains the strongest on macro-F1.",
     size=21, color=RGBColor(0xC9,0xD6,0xE3))
box(s, Inches(0.9), Inches(5.5), Inches(11.5), Inches(0.06), fill=ACCENT)
text(s, Inches(0.9), Inches(5.75), Inches(11.6), Inches(0.8),
     "Thank you — questions welcome.", size=24, bold=True, color=WHITE)
text(s, Inches(0.9), Inches(6.5), Inches(11.6), Inches(0.5),
     "Team P06  ·  github.com/aeyturak/seng481-genai-project",
     size=12, color=RGBColor(0x9A,0xC1,0xE5))
footer(s, 13)

prs.save(OUT)
print(f"Saved {OUT}  ({len(prs.slides)} slides)")
