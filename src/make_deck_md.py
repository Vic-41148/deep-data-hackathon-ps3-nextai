"""Emit DECK.md - the same 7 slides as make_ppt.py, as markdown, from the artifacts.

    python make_deck_md.py
"""
import json
import os

import pandas as pd

ART = os.environ.get("ARTIFACTS") or next(
    (c for c in ["out/artifacts", "/content/ps3_out/artifacts", "artifacts"] if os.path.exists(f"{c}/metrics.json")),
    None)
if not ART:
    raise SystemExit("metrics.json not found: run the pipeline first")

m = json.load(open(f"{ART}/metrics.json"))
hold = pd.read_parquet(f"{ART}/holdout_preds.parquet")
cost = pd.read_csv(f"{ART}/cost_curve.csv")
imp = pd.read_csv(f"{ART}/feature_importance.csv", index_col=0)["gain"]
wk = pd.read_csv(f"{ART}/weekly_metrics.csv")

fraud, legit = hold[hold.y == 1], hold[hold.y == 0]
row2 = cost[cost.capacity == 0.02].iloc[0]
base = m["fraud_rate"]

md = f"""# PS3 deck (markdown fallback)

Generated from `{ART}/metrics.json`. Paste into PowerPoint/Canva if `python-pptx` is unavailable.

---

## Slide 1 - Fraud is {base*100:.1f}% of traffic, and it is not random

- Fraud rate: **{base*100:.2f}%**
- {len(fraud):,} fraudulent tickets hold **${fraud.TransactionAmt.sum():,.0f}** of exposure in a {len(hold):,}-row holdout
- Average ticket: **${fraud.TransactionAmt.mean():,.0f}** fraudulent vs **${legit.TransactionAmt.mean():,.0f}** legitimate
- Story: an analyst has 200 reviews a day and 100,000 transactions. This is the queue that says which 200.
- Note: fraudulent tickets are not larger on average here - the loss is in the count, not one big ticket.

## Slide 2 - {m['train_rows']:,} labelled transactions, {m['test_rows']:,} later ones

- Train **{m['train_rows']:,}** / test **{m['test_rows']:,}**, fraud **{base*100:.2f}%**
- **{m.get('identity_coverage', 0)*100:.0f}%** of rows carry any identity data (device/browser/OS)
- **{m.get('n_raw', '400+')}** raw columns; V/C/D blocks are anonymised
- Missing identity is a signal, not an error; test rows are never dropped

## Slide 3 - Behaviour beats raw columns

- **{m['n_features']}** features kept; groups: `{', '.join(m['groups'])}`
- Top gain: {', '.join(f'{k} ({v:,.0f})' for k, v in imp.head(5).items())}
- Frequency encodings over train+test **features** (label-free, not strictly past-only)
- UID proxy `card1 + addr1 + day - D1`; amount deviation from the client mean
- Strictly past-only behaviour: gap, running count, amount vs past

## Slide 4 - We validated on time, not on random rows

- Folds: 50-65%, 65-80%, 80-100% (expanding, no random KFold)
- **AUROC {m['holdout']['auroc']:.4f}** · **AUPRC {m['holdout']['auprc']:.4f}** on the time-ordered holdout
- {m['holdout']['auprc']/base:.1f}x the {base*100:.1f}% base rate
- The holdout also drove early stopping, feature choice, blend and smoothing: **scores are upper bounds**
- Holdout covers {len(wk)} weekly bucket(s); a drift claim needs a longer window

## Slide 5 - Results on held-out data (also used for selection)

- Strategy: **{m['strategy']}**; UID smoothing **{'on' if m['uid_smoothing'] else 'off'}**
- Threshold **{m['threshold']:.3f}** = the capacity quantile, not 0.5
- At **{row2.capacity*100:.0f}%** capacity: **{int(row2.fraud_caught)}** frauds caught, precision **{row2.precision*100:.0f}%**,
  recall **{row2.recall_count*100:.0f}%** of frauds, net **${row2.net_saving_usd:,.0f}**
- Ablation (AUPRC): {', '.join(f"{r['config']} {r['auprc']:.3f}" for r in m['ablation'])}

## Slide 6 - Live demo (90 seconds)

1. **Alert console** - drag capacity 2% -> 5%; fraud caught, precision, net saving
2. **Rescore** - edit amount / email / product, score moves live
3. **Fraud rings** - flagged transactions sharing a card+address key or a device

Fallback: 60-second screen recording.

## Slide 7 - Impact, limits, next

- Net saving at {row2.capacity*100:.0f}% capacity: **${row2.net_saving_usd:,.0f}** (assumption: caught value minus review cost)
- Limits: 80k subsample, anonymised columns, holdout guided selection, UID proxy may weaken
- Next: streaming features, analyst feedback as labels, weekly recalibration
"""
open("DECK.md", "w").write(md)
print("wrote DECK.md")
