# Deep Data Hack 3.0 — PS3 Transaction Fraud Console

**🏆 1st place · Problem Statement 3: E-commerce Transaction Fraud Detection**
Deep Data Hack 3.0, K.R. Mangalam University, 23 October 2026.

**Team NextAI**

| Member | Role |
|---|---|
| Aditya Shibu | Team lead — ML pipeline, dashboard, repository |
| Kshitij | EDA and dataset work |
| Lakshya | Presentation |
| Akash | Research |

> We don't just score transactions — we build the **review queue**, so analysts only look at the riskiest 2% of traffic.

📹 **Explanation video:** [GitHub Release v1.0.0](https://github.com/Vic-41148/deep-data-hackathon-ps3-nextai/releases/tag/v1.0.0) (13 min walkthrough, `Team_NextAI_PS3_Explanation.mp4`)
🎞️ **Final deck:** [`presentation/Team_NextAI_PS3_Transaction_Fraud_Console.pdf`](presentation/Team_NextAI_PS3_Transaction_Fraud_Console.pdf) · [PPTX](presentation/Team_NextAI_PS3_Transaction_Fraud_Console.pptx)

---

## Results

Presented numbers (final deck / video):

| Metric | Value |
|---|---|
| AUROC | **0.927** |
| AUPRC | **0.648** |
| At 2% review capacity (320 of 16,000 holdout rows) | **235 of 420 frauds caught** |
| Precision at that operating point | ~73% |
| Recall | ~56% |
| Threshold | 0.150 (a capacity quantile — not 0.5) |

The archived full-pipeline run in [`results/`](results/) reproduced essentially the same holdout performance (AUROC 0.9308, AUPRC 0.6475; 231 of 420 caught at 2%, precision 0.72 — see [`results/PROOF.md`](results/PROOF.md) and [`results/metrics.json`](results/metrics.json)). Small differences are run/seed variance.

Accuracy is the trap here: predicting "legit" for everything already scores 97.4%, and the model scores 98.3% at the 2% operating point. The honest numbers are precision/recall at the review capacity analysts can actually staff.

## Approach

- **Data:** IEEE-CIS fraud dataset (Vesta), as provided for the hackathon — 80,000 labelled train rows, 20,000 test rows, 2.66% fraud. Only ~38% of rows carry identity (device/browser/OS) data; missing identity is a signal, never dropped.
- **Validation on time, never random folds:** three expanding time folds (`0.50–0.65`, `0.65–0.80`, `0.80–1.00`). The last fold doubles as a time-ordered holdout, so its scores are **upper-bound estimates**, not a sealed test.
- **Features (labels never leak):** 432 raw columns → frequency encodings (`freq`), client aggregates over a `card1 + addr1 + day − D1` UID proxy with smoothing (`uid_agg`), and a trimmed V-block (`vred`) — **281 features** chosen by ablation on the future holdout. Strictly past-only behaviour features (time gap, running count, amount vs. client's past) are computed causally. Frequency/aggregate encodings use train+test *features* only.
- **Model:** LightGBM gradient boosting with early stopping per fold (XGBoost/CatBoost blend is only adopted if it beats the best single model on mean fold AUPRC). Final models are refit on all train rows. `src/ps3_simple_pipeline.py` is the 3-seed bagged LightGBM port of the final Kaggle notebook.
- **Threshold = staffing capacity:** the alert cut-off is the (1 − capacity) quantile of test scores at 2% review capacity, with a cost table (`results/cost_curve.csv`) trading review cost against caught fraud value — not an arbitrary 0.5.
- **Dashboard (`src/app.py`, Streamlit):** overview, model, alert console, SHAP explain, rescore what-if, and fraud-ring graph. It reads saved artifacts only — it never retrains. A zero-dependency static export is in [`assets/dashboard.html`](assets/dashboard.html).

## Dashboard

| Overview | Alert console |
|---|---|
| ![Overview](assets/screenshots/01_overview.png) | ![Alert console](assets/screenshots/03_alert_console.png) |

| Model | Explain (SHAP) |
|---|---|
| ![Model](assets/screenshots/02_model.png) | ![Explain](assets/screenshots/04_explain.png) |

Full set (overview, model, alert console, explain, rescore, fraud rings) is in [`assets/screenshots/`](assets/screenshots/); explainer diagrams are in [`assets/explanation/`](assets/explanation/).

## Repository layout

```
src/            pipeline, dashboard, and deck/dashboard generators
notebooks/      final Kaggle notebook, generated pipeline notebook, Colab notebook, EDA
results/        metrics.json, PROOF.md, submission.csv, feature importance, cost curve
presentation/   final 11-slide deck (PPTX + PDF) and the generated 7-slide deck
assets/         dashboard screenshots, explainer SVGs, static dashboard, socials
docs/           problem statement, RUNBOOK, PITCH, DECK outline, video script + design
data/PS3/       competition CSVs (gitignored — see Data below; present in the local clone)
media/          explanation video (gitignored — distributed via GitHub Releases)
archive/        local-only earlier deck versions, variants, raw media, bundles (gitignored)
```

## Quickstart

Download the dataset first (see [Data](#data)), then:

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# full pipeline (~3 min on GPU, ~15–35 min CPU): features -> ablation -> time-fold CV -> refit -> submission + artifacts
DATA_DIR=data/PS3 OUT=out python src/ps3_fraud_pipeline.py
python src/validate.py            # checks submission.csv + artifacts (OUT env supported)

# dashboard (reads out/artifacts only)
streamlit run src/app.py

# regenerate the 7-slide deck from metrics (numbers cannot drift)
python src/make_ppt.py
```

Or run end-to-end with `./run_pipeline.sh`, or open [`notebooks/ps3_fraud_colab.ipynb`](notebooks/ps3_fraud_colab.ipynb) in Colab (see [`docs/RUNBOOK.md`](docs/RUNBOOK.md) for timings and the on-the-day clock plan). The exact notebook submitted at the hackathon is [`notebooks/final_kaggle_notebook.ipynb`](notebooks/final_kaggle_notebook.ipynb).

## Data

The five CSVs (`train_transaction`, `train_identity`, `test_transaction`, `test_identity`, `sample_submission`) are the IEEE-CIS Fraud Detection dataset from Kaggle, in the 80k/20k split provided for Deep Data Hack 3.0. They are **not redistributed in this repo** (gitignored `data/`); download them from Kaggle and place them in `data/PS3/` (or point `DATA_DIR` at them).

## Honest limits

- The time holdout also drives feature/model selection, so holdout scores are optimistic upper bounds.
- Frequency/client aggregates use train+test features (label-free, but not strictly past-only).
- Rupee/dollar savings on the dashboard are an explicit assumption (caught ticket value minus a review cost you set), not measured loss.
- The anonymised V/C/D columns are used as-is; no external data was added.

## Docs

- [`docs/problem-statement/DDH_3.0_PS.pdf`](docs/problem-statement/DDH_3.0_PS.pdf) — all three problem statements (PS3 is ours)
- [`docs/RUNBOOK.md`](docs/RUNBOOK.md) — Colab runbook and hackathon-day clock plan
- [`docs/PITCH.md`](docs/PITCH.md) — 3-minute pitch, 90-second demo, judge Q&A
- [`docs/video/`](docs/video/) — explanation-video script, visual design/timeline, production prompt
- [`results/PROOF.md`](results/PROOF.md) — run proof generated by the pipeline (env, ablation, CV, cost table, submission sha256)

## License

MIT for the code in this repository (see [`LICENSE`](LICENSE)). Dataset and problem-statement documents remain under their respective owners' terms.
