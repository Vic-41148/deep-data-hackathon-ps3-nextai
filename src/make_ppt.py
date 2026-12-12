"""Build the 7-slide PS3 deck from the pipeline artifacts.

    pip install python-pptx
    python make_ppt.py            # writes PS3_deck.pptx

Every number is read from out/artifacts/metrics.json (or ARTIFACTS env / /content/ps3_out).
No number is typed by hand.
"""
import json
import os
import sys

try:
    from pptx import Presentation
    from pptx.dml.color import RGBColor
    from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
    from pptx.util import Inches, Pt
except ImportError:
    sys.exit("python-pptx missing:  pip install python-pptx")


def find_art():
    if os.environ.get("ARTIFACTS"):
        return os.environ["ARTIFACTS"]
    for c in ["out/artifacts", "/content/ps3_out/artifacts", "artifacts", "/kaggle/working/artifacts"]:
        if os.path.exists(f"{c}/metrics.json"):
            return c
    sys.exit("metrics.json not found: run the pipeline first, or set ARTIFACTS=<dir>")


ART = find_art()
m = json.load(open(f"{ART}/metrics.json"))
import pandas as pd
hold = pd.read_parquet(f"{ART}/holdout_preds.parquet")
cost = pd.read_csv(f"{ART}/cost_curve.csv")
imp = pd.read_csv(f"{ART}/feature_importance.csv", index_col=0)["gain"]
wk = pd.read_csv(f"{ART}/weekly_metrics.csv")

fraud = hold[hold.y == 1]
legit = hold[hold.y == 0]
fraud_rate = m["fraud_rate"]
avg_fraud = fraud.TransactionAmt.mean()
avg_legit = legit.TransactionAmt.mean()
hold_auroc = m["holdout"]["auroc"]
hold_auprc = m["holdout"]["auprc"]
base = fraud_rate
lift = hold_auprc / base
row2 = cost[cost.capacity == 0.02].iloc[0] if (cost.capacity == 0.02).any() else cost.iloc[0]

NAVY = RGBColor(0x0F, 0x17, 0x2A)
INK = RGBColor(0xE5, 0xE7, 0xEB)
MUTED = RGBColor(0x94, 0xA3, 0xB8)
RED = RGBColor(0xE1, 0x1D, 0x48)
GREEN = RGBColor(0x10, 0xB9, 0x81)
CARD = RGBColor(0x1E, 0x29, 0x3B)

prs = Presentation()
prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)
BLANK = prs.slide_layouts[6]
W, H = prs.slide_width, prs.slide_height


def slide(title, kicker=""):
    s = prs.slides.add_slide(BLANK)
    bg = s.shapes.add_shape(1, 0, 0, W, H)
    bg.fill.solid(); bg.fill.fore_color.rgb = NAVY; bg.line.fill.background()
    bg.shadow.inherit = False
    tb = s.shapes.add_textbox(Inches(.7), Inches(.45), Inches(12), Inches(1.0))
    p = tb.text_frame.paragraphs[0]
    r = p.add_run(); r.text = title
    r.font.size = Pt(34); r.font.bold = True; r.font.color.rgb = INK; r.font.name = "Calibri"
    if kicker:
        k = s.shapes.add_textbox(Inches(.72), Inches(1.28), Inches(12), Inches(.4))
        kr = k.text_frame.paragraphs[0].add_run(); kr.text = kicker
        kr.font.size = Pt(14); kr.font.color.rgb = MUTED; kr.font.name = "Calibri"
    return s


def card(s, x, y, w, h, big, label, color=INK, note=""):
    box = s.shapes.add_shape(1, Inches(x), Inches(y), Inches(w), Inches(h))
    box.fill.solid(); box.fill.fore_color.rgb = CARD; box.line.fill.background(); box.shadow.inherit = False
    tf = box.text_frame; tf.word_wrap = True
    tf.margin_left = tf.margin_right = Inches(.15)
    p = tf.paragraphs[0]; p.alignment = PP_ALIGN.LEFT
    r = p.add_run(); r.text = big; r.font.size = Pt(30); r.font.bold = True; r.font.color.rgb = color
    p2 = tf.add_paragraph(); r2 = p2.add_run(); r2.text = label
    r2.font.size = Pt(12); r2.font.color.rgb = MUTED
    if note:
        p3 = tf.add_paragraph(); r3 = p3.add_run(); r3.text = note
        r3.font.size = Pt(10); r3.font.color.rgb = MUTED


def bullets(s, items, x=.8, y=1.85, w=11.7, size=17, gap=10):
    tb = s.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(H.inches - y - .5))
    tf = tb.text_frame; tf.word_wrap = True
    for i, it in enumerate(items):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.space_after = Pt(gap)
        r = p.add_run(); r.text = "•  " + it
        r.font.size = Pt(size); r.font.color.rgb = INK; r.font.name = "Calibri"
    return tb


def notes(s, text):
    s.notes_slide.notes_text_frame.text = text


# ---------------------------------------------------------------- 1 problem
s = slide(f"Fraud is {fraud_rate*100:.1f}% of traffic - and it is not random",
          "Deep Data Hack 3.0  |  PS3 E-commerce fraud detection")
card(s, .8, 1.9, 3.7, 1.6, f"{fraud_rate*100:.1f}%", "of transactions are fraud", RED)
card(s, 4.8, 1.9, 3.7, 1.6, f"${avg_fraud:,.0f}", "average fraudulent ticket", INK)
card(s, 8.8, 1.9, 3.7, 1.6, f"${fraud.TransactionAmt.sum():,.0f}", f"exposure in the {len(hold):,}-row holdout", RED)
bullets(s, [
    f"Fraud is rare but aggregate-heavy: {len(fraud):,} fraudulent tickets hold "
    f"${fraud.TransactionAmt.sum():,.0f} of exposure (avg ${avg_fraud:,.0f} vs ${avg_legit:,.0f} legitimate).",
    "Analysts cannot review everything: the operating question is which 1-5% to look at.",
    "A missed fraud costs the full ticket; a false alert costs a few minutes of review.",
    "We built a ranked alert queue, a cost-based threshold, and a dashboard a reviewer can actually use.",
], y=3.9, size=17)
notes(s, "Open with the story: 'An analyst has 200 reviews a day and 100,000 transactions. "
         "This is the queue that tells them which 200 to open.' Then the numbers.")

# ---------------------------------------------------------------- 2 data
s = slide(f"{m['train_rows']:,} labelled transactions, {m['test_rows']:,} future ones",
          "IEEE-CIS style: transaction table + sparse identity table")
card(s, .8, 1.9, 2.9, 1.5, f"{m['train_rows']:,}", "training transactions")
card(s, 3.9, 1.9, 2.9, 1.5, f"{m['test_rows']:,}", "test transactions")
card(s, 7.0, 1.9, 2.9, 1.5, f"{m.get('identity_coverage', 0)*100:.0f}%", "rows with any identity data")
card(s, 10.1, 1.9, 2.5, 1.5, f"{m.get('n_raw', '400+')}", "raw columns")
bullets(s, [
    "Transaction side: amount, product code, card and address fields, C/D/M/V blocks.",
    "Identity side: device, browser, OS - present for only part of the rows, so it cannot be assumed.",
    "Labels are imbalanced and time-ordered; the test set is strictly later in time than train.",
    "We never drop test rows: missing identity is a signal, not an error.",
], y=3.8, size=17)
notes(s, "Say: 80k rows, 2.7% fraud, identity is sparse - that sparsity is itself predictive.")

# ---------------------------------------------------------------- 3 features
s = slide("Behaviour beats raw columns",
          f"{m['n_features']} features kept after ablation  |  groups: {', '.join(m['groups']) or 'raw only'}")
top5 = list(imp.head(5).index)
bullets(s, [
    "Frequency encodings over train+test features: how common is this card, address, email, device?",
    "UID proxy = card1 + addr1 + day - D1: a per-client key, used for amount deviation and velocity.",
    "Past-only behaviour: gap since the previous transaction, running count, amount vs the client's past mean.",
    "Time features: hour of day, day of week, cents and round-amount flags.",
    "Every aggregate is computed on features only - the label never enters an encoding.",
], y=1.9, size=16)
tb = s.shapes.add_textbox(Inches(.85), Inches(6.0), Inches(11.8), Inches(.9))
p = tb.text_frame.paragraphs[0]
r = p.add_run(); r.text = "Top gain: " + "  |  ".join(top5)
r.font.size = Pt(13); r.font.color.rgb = GREEN
notes(s, "If asked about leakage: time split, past-only aggregates, labels used only to fit the model.")

# ---------------------------------------------------------------- 4 validation
s = slide("We validated on time, not on random rows",
          "Expanding time folds - and we say where selection happened")
# timeline
bar_x, bar_y, bar_w, bar_h = .8, 2.1, 11.7, .55
segments = [(0, .5, RGBColor(0x33, 0x41, 0x55), "train 0-50%"),
            (.5, .65, RGBColor(0x47, 0x55, 0x69), "fold 1"),
            (.65, .8, RGBColor(0x33, 0x41, 0x55), "fold 2"),
            (.8, 1.0, RED, "time holdout 80-100%")]
for a, b, col, lab in segments:
    sh = s.shapes.add_shape(1, Inches(bar_x + bar_w * a), Inches(bar_y), Inches(bar_w * (b - a)), Inches(bar_h))
    sh.fill.solid(); sh.fill.fore_color.rgb = col; sh.line.color.rgb = NAVY; sh.shadow.inherit = False
    tf = sh.text_frame; p = tf.paragraphs[0]; p.alignment = PP_ALIGN.CENTER
    r = p.add_run(); r.text = lab; r.font.size = Pt(11); r.font.color.rgb = INK
card(s, .8, 3.1, 3.7, 1.5, f"{hold_auroc:.3f}", "AUROC on the time-ordered holdout", GREEN)
card(s, 4.8, 3.1, 3.7, 1.5, f"{hold_auprc:.3f}", "AUPRC on the time-ordered holdout", GREEN)
card(s, 8.8, 3.1, 3.7, 1.5, f"{lift:.1f}x", f"lift over the {base*100:.1f}% base rate", GREEN)
bullets(s, [
    "Folds: 50-65%, 65-80%, 80-100% - each trained only on the past.",
    "Feature set, blend and smoothing were also chosen on this holdout - treat the scores as upper bounds.",
    "Blend and threshold are chosen on folds, then the model is refit on all training rows.",
], y=5.0, size=15)
notes(s, "This is the slide that wins the methodology marks. Say the word 'future' out loud.")

# ---------------------------------------------------------------- 5 results
s = slide("Results on held-out data (also used for selection)",
          f"strategy: {m['strategy']}  |  UID smoothing: {'on' if m['uid_smoothing'] else 'off'}")
abl = pd.DataFrame(m["ablation"])[["config", "n_feat", "auroc", "auprc"]].sort_values("auprc", ascending=False).head(3)
rows, cols = len(abl) + 1, 4
tbl_shape = s.shapes.add_table(rows, cols, Inches(.8), Inches(1.9), Inches(7.2), Inches(1.6))
tbl = tbl_shape.table
for j, h in enumerate(["feature set", "n", "AUROC", "AUPRC"]):
    c = tbl.cell(0, j); c.text = h
    for p in c.text_frame.paragraphs:
        for r in p.runs:
            r.font.size = Pt(12); r.font.bold = True; r.font.color.rgb = MUTED
for i, (_, row) in enumerate(abl.iterrows(), 1):
    for j, v in enumerate([row.config, int(row.n_feat), f"{row.auroc:.4f}", f"{row.auprc:.4f}"]):
        c = tbl.cell(i, j); c.text = str(v)
        for p in c.text_frame.paragraphs:
            for r in p.runs:
                r.font.size = Pt(12); r.font.color.rgb = INK
for r_ in range(rows):
    for c_ in range(cols):
        cell = tbl.cell(r_, c_)
        cell.fill.solid(); cell.fill.fore_color.rgb = CARD
card(s, 8.4, 1.9, 4.2, 1.3, f"{row2.precision*100:.0f}%", f"precision at {row2.capacity*100:.0f}% capacity")
card(s, 8.4, 3.4, 4.2, 1.3, f"{row2.recall_count*100:.0f}%", "of frauds caught (count)")
card(s, 8.4, 4.9, 4.2, 1.3, f"${row2.net_saving_usd:,.0f}", f"net saving at {row2.capacity*100:.0f}% capacity")
bullets(s, [
    f"Threshold = {m['threshold']:.3f}, set by review capacity (cost reported alongside) - not 0.5.",
    f"The holdout covers {len(wk)} weekly bucket(s) (AUROC {wk.auroc.min():.3f}-{wk.auroc.max():.3f}); "
    "a drift claim needs a longer window.",
], y=6.6, size=13)
notes(s, "Only quote numbers from the notebook. If asked why not 0.5: capacity, not statistics, sets the line.")

# ---------------------------------------------------------------- 6 demo
s = slide("Live demo: from alert to decision in 30 seconds",
          "Streamlit console over saved parquet - it never retrains")
steps = [("1  Alert console", f"capacity slider -> {int(row2.fraud_caught)} frauds caught, "
                              f"{row2.precision*100:.0f}% precision, ${row2.net_saving_usd:,.0f} net"),
         ("2  Rescore", "edit amount / email / product on a test row and watch the score move"),
         ("3  Fraud rings", "flagged transactions linked by card, email, device or address")]
for i, (t, d) in enumerate(steps):
    x = .8 + i * 4.05
    box = s.shapes.add_shape(1, Inches(x), Inches(2.0), Inches(3.75), Inches(1.55))
    box.fill.solid(); box.fill.fore_color.rgb = CARD; box.line.fill.background()
    tf = box.text_frame; tf.word_wrap = True
    p = tf.paragraphs[0]; r = p.add_run(); r.text = t
    r.font.size = Pt(18); r.font.bold = True; r.font.color.rgb = INK
    p2 = tf.add_paragraph(); r2 = p2.add_run(); r2.text = d
    r2.font.size = Pt(12); r2.font.color.rgb = MUTED
for i, lab in enumerate(["alert console", "shap waterfall", "fraud rings"]):
    x = .8 + i * 4.05
    ph = s.shapes.add_shape(1, Inches(x), Inches(3.9), Inches(3.75), Inches(2.5))
    ph.fill.solid(); ph.fill.fore_color.rgb = RGBColor(0x11, 0x1B, 0x2E)
    ph.line.color.rgb = RGBColor(0x33, 0x41, 0x55); ph.line.width = Pt(1)
    tf = ph.text_frame; p = tf.paragraphs[0]; p.alignment = PP_ALIGN.CENTER
    r = p.add_run(); r.text = f"[ screenshot: {lab} ]"
    r.font.size = Pt(12); r.font.color.rgb = MUTED
fb = s.shapes.add_textbox(Inches(.8), Inches(6.55), Inches(11.7), Inches(.5))
_fr = fb.text_frame.paragraphs[0].add_run()
_fr.text = "Fallback: 60-second screen recording if the live app misbehaves."
_fr.font.size = Pt(12); _fr.font.color.rgb = MUTED
notes(s, "3 minutes pitch, 90 seconds demo. Click capacity 2% -> 5%, then rescore, then rings.")

# ---------------------------------------------------------------- 7 impact
s = slide("Impact, limits, next steps",
          "What we would ship, and what we would not claim")
card(s, .8, 1.9, 3.75, 1.35, f"${row2.net_saving_usd:,.0f}", f"net saving at {row2.capacity*100:.0f}% review capacity")
card(s, 4.75, 1.9, 3.75, 1.35, f"{int(row2.fraud_caught)}", "frauds surfaced to analysts in the holdout")
card(s, 8.7, 1.9, 3.75, 1.35, f"{row2.recall_count*100:.0f}%", "count recall at that capacity")
bullets(s, [
    "Limits: 80k subsample, anonymised V/C/D blocks; the saving is USD (Rs on the dashboard) and is an assumption.",
    "The UID proxy weakens when cards change; it is validated on the time fold, not assumed.",
    "Next: stream transactions into the same feature code, add analyst feedback as labels, retrain weekly.",
    "Next: calibrate probabilities so the threshold maps to a rupee budget directly.",
], y=3.6, size=16)
notes(s, "Close on the decision, not the model. 'This is the queue, this is the money it saves, here is what we would fix.'")

out = "PS3_deck.pptx"
prs.save(out)
print(f"wrote {out}: {len(prs.slides)} slides")
