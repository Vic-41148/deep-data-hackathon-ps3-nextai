# PS3 deck (markdown fallback)

Generated from `out/artifacts/metrics.json`. Paste into PowerPoint/Canva if `python-pptx` is unavailable.

---

## Slide 1 - Fraud is 2.7% of traffic, and it is not random

- Fraud rate: **2.66%**
- 420 fraudulent tickets hold **$48,063** of exposure in a 16,000-row holdout
- Average ticket: **$114** fraudulent vs **$127** legitimate
- Story: an analyst has 200 reviews a day and 100,000 transactions. This is the queue that says which 200.
- Note: fraudulent tickets are not larger on average here - the loss is in the count, not one big ticket.

## Slide 2 - 80,000 labelled transactions, 20,000 later ones

- Train **80,000** / test **20,000**, fraud **2.66%**
- **38%** of rows carry any identity data (device/browser/OS)
- **432** raw columns; V/C/D blocks are anonymised
- Missing identity is a signal, not an error; test rows are never dropped

## Slide 3 - Behaviour beats raw columns

- **281** features kept; groups: `freq, uid_agg, vred`
- Top gain: V189 (4,448), C8 (3,577), C7 (3,448), card2_fq (3,092), C12 (2,990)
- Frequency encodings over train+test **features** (label-free, not strictly past-only)
- UID proxy `card1 + addr1 + day - D1`; amount deviation from the client mean
- Strictly past-only behaviour: gap, running count, amount vs past

## Slide 4 - We validated on time, not on random rows

- Folds: 50-65%, 65-80%, 80-100% (expanding, no random KFold)
- **AUROC 0.9308** · **AUPRC 0.6475** on the time-ordered holdout
- 24.4x the 2.7% base rate
- The holdout also drove early stopping, feature choice, blend and smoothing: **scores are upper bounds**
- Holdout covers 1 weekly bucket(s); a drift claim needs a longer window

## Slide 5 - Results on held-out data (also used for selection)

- Strategy: **lgb**; UID smoothing **on**
- Threshold **0.102** = the capacity quantile, not 0.5
- At **2%** capacity: **231** frauds caught, precision **72%**,
  recall **55%** of frauds, net **$20,898**
- Ablation (AUPRC): raw 0.609, +freq 0.616, +uid_agg 0.636, +causal 0.638, +vred 0.644, +causal+vred 0.642

## Slide 6 - Live demo (90 seconds)

1. **Alert console** - drag capacity 2% -> 5%; fraud caught, precision, net saving
2. **Rescore** - edit amount / email / product, score moves live
3. **Fraud rings** - flagged transactions sharing a card+address key or a device

Fallback: 60-second screen recording.

## Slide 7 - Impact, limits, next

- Net saving at 2% capacity: **$20,898** (assumption: caught value minus review cost)
- Limits: 80k subsample, anonymised columns, holdout guided selection, UID proxy may weaken
- Next: streaming features, analyst feedback as labels, weekly recalibration
