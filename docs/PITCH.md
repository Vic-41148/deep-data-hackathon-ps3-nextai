# Pitch - 3 minutes + 90 second demo

Open with the demo story, not the data.

## 0:00-0:30 - The story

"An analyst gets 200 reviews a day. There are 100,000 transactions. Which 200 do they open?
We built the queue that answers that, and it is scored on later-in-time rows."

## 0:30-1:10 - What we did

- 80,000 labelled transactions, 2.7% fraud, sparse identity data.
- Features are label-free. Behaviour features (gap, running count, amount vs past) are strictly
  past-only; frequency counts and client aggregates use train+test features, so they are not.
- Up to three gradient-boosted models on expanding time folds; the blend is used only if it beats
  the best single model on the folds. Final models refit on all training rows.

## 1:10-1:50 - Why you should believe the number

- We never used a random split. Train is the past, validation is the **later 20% of time**; we
  say plainly that feature set, blend and smoothing were also chosen on it.
- Every encoding uses features from train+test, never the label.
- The threshold is not 0.5. It is the review-capacity quantile; the cost curve sits beside it.

## 1:50-2:30 - Results

Say the notebook's numbers only:

- AUROC / AUPRC on the time-ordered holdout (slide 5).
- At 2% capacity: frauds caught, precision, net saving.
- The rupee figure is an assumption: caught ticket value minus review cost.

## 2:30-3:00 - Limits and next

- 80k subsample, anonymised V/C/D columns, UID proxy may weaken as cards change.
- The holdout also guided selection, so scores are an upper bound; the test set is not measured.
- The saving is shown in USD (Rs on the dashboard) and is an assumption.
- Next: stream into the same feature code, feed analyst decisions back as labels, recalibrate weekly.

## Live demo - 90 seconds

1. **Alert console (30s).** Drag capacity 2% -> 5%. Point at fraud caught, precision, net saving.
   "This is the reviewer's queue."
2. **Rescore (30s).** Pick a test row, change the amount to something 10x larger, hit rescore.
   "The score moves with the behaviour, live."
3. **Rings (30s).** Show one component: "these eight tickets share a card and a device -
   one analyst action closes all eight."

If the app stalls: play the 60-second recording, keep talking.

## Q&A - short answers

**Why GBM and not a deep net?**
Tabular, sparse, 80k rows. GBMs win here, train in seconds, and give per-feature contributions
for the reviewer. A neural net adds tuning cost with no accuracy gain at this size.

**How do you know there is no leakage?**
Time split and label-free encodings. Behaviour features are past-only; frequency counts use
train+test features but never the label. Strict real-time deployment would need those counts to
be cumulative.

**What is the UID proxy?**
`card1 + addr1 + day - D1`, the standard client key for this dataset. It is an approximation,
validated on the time fold, and it weakens when a client changes cards.

**Why is the threshold 0.5 not used?**
0.5 answers "is this more likely fraud than not". The business question is "how many can we
review". We set the threshold at the capacity quantile and report the cost curve.

**What are the limits?**
80k subsample, anonymised columns, no true loss labels, and the rupee saving is an assumption
stated on the slide.

**What would you do with more time?**
Calibrate probabilities to a rupee budget, add graph features from the rings, and retrain weekly
with analyst feedback.
