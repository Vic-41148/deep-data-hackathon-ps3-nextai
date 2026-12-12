"""Port of the Kaggle/Colab notebook (notebook227d2e39b5.ipynb) into a local pipeline
that writes the same artifact schema the dashboard reads.

    DATA_DIR=$PWD/PS3 .venv/bin/python -u ps3_simple_pipeline.py

Writes out_simple/artifacts/* and out_simple/submission.csv. Nothing here overwrites out/.
"""
import glob
import json
import os
import time

import lightgbm as lgb
import numpy as np
import pandas as pd
from sklearn.metrics import (average_precision_score, precision_recall_curve,
                             roc_auc_score)

T0 = time.time()
SEED = 42
SEEDS = [42, 7, 2026]
REVIEW_CAPACITY = 0.02
REVIEW_COST = 5.0
OUT = os.environ.get("OUT_DIR", "out_simple")
ART = f"{OUT}/artifacts"
os.makedirs(ART, exist_ok=True)

DIR = os.environ.get("DATA_DIR") or next(
    (os.path.dirname(p) + "/" for p in (
        glob.glob("/kaggle/input/**/train_transaction.csv", recursive=True)
        or glob.glob("/content/**/train_transaction.csv", recursive=True)
        or glob.glob("./**/train_transaction.csv", recursive=True))), None)
if not DIR:
    raise SystemExit("train_transaction.csv not found: set DATA_DIR")
DIR = DIR.rstrip("/") + "/"


def log(msg):
    print(f"[{time.time() - T0:6.1f}s] {msg}", flush=True)


# ------------------------------------------------------------------ 1 load
tr = pd.read_csv(DIR + "train_transaction.csv").merge(
    pd.read_csv(DIR + "train_identity.csv"), on="TransactionID", how="left")
te = pd.read_csv(DIR + "test_transaction.csv").merge(
    pd.read_csv(DIR + "test_identity.csv"), on="TransactionID", how="left")
sub = pd.read_csv(DIR + "sample_submission.csv")
tr = tr.sort_values("TransactionDT").reset_index(drop=True)
te = te.sort_values("TransactionDT").reset_index(drop=True)
y = tr["isFraud"].values
n = len(tr)
n_raw = tr.shape[1] - 1
ident = [c for c in tr.columns if c.startswith(("id_", "Device"))]
identity_coverage = float(tr[ident].notna().any(axis=1).mean())
log(f"train {n} rows | test {len(te)} rows | fraud {y.mean():.2%} | raw cols {n_raw}")

# ------------------------------------------------------------------ 2 features
A = pd.concat([tr.drop(columns="isFraud"), te], ignore_index=True)
A["day"] = A.TransactionDT // 86400
A["hour"] = (A.TransactionDT // 3600) % 24
A["dow"] = A["day"] % 7
A["amt_log"] = np.log1p(A.TransactionAmt)
A["amt_cents"] = ((A.TransactionAmt % 1) * 100).round()
A["email_match"] = (A.P_emaildomain == A.R_emaildomain).astype(int)
A["uid"] = (A.card1.astype(str) + "_" + A.addr1.astype(str) + "_"
            + np.floor(A["day"] - A.D1.fillna(-999)).astype(str))
for c in ["card1", "card2", "card3", "card5", "addr1", "addr2", "P_emaildomain",
          "R_emaildomain", "DeviceInfo", "id_30", "id_31", "id_33", "uid"]:
    A[c + "_count"] = A[c].map(A[c].value_counts(dropna=False))
g = A.groupby("uid")
A["uid_amt_mean"] = g.TransactionAmt.transform("mean")
A["uid_amt_std"] = g.TransactionAmt.transform("std")
A["amt_vs_uid_mean"] = A.TransactionAmt / A.uid_amt_mean
A["amt_zscore"] = (A.TransactionAmt - A.uid_amt_mean) / (A.uid_amt_std + 1e-3)
A["uid_gap"] = A.TransactionDT - g.TransactionDT.shift(1)
A["uid_txn_no"] = g.cumcount()
cat_cols = [c for c in A.columns if A[c].dtype == "object" or str(A[c].dtype).startswith("str")]
for c in cat_cols + ["uid"]:
    A[c] = A[c].astype("category")
FEATURES = [c for c in A.columns if c not in ["TransactionID", "TransactionDT", "day", "uid"]]
X_all = A.iloc[:n][FEATURES]
X_all_test = A.iloc[n:][FEATURES]
log(f"{len(FEATURES)} features | {len(cat_cols)} text columns as categories")

# ------------------------------------------------------------------ 3 V trim
V = [c for c in FEATURES if c[0] == "V" and c[1:].isdigit()]
blank_count = A[V].isna().sum()
keep = []
for _, cols in blank_count.groupby(blank_count):
    cols = list(cols.index)
    if len(cols) == 1:
        keep += cols
        continue
    corr = A[cols].corr().abs()
    uniq = A[cols].nunique()
    left = set(cols)
    for c in sorted(cols, key=lambda c: -uniq[c]):
        if c in left:
            keep.append(c)
            left -= set(corr.index[corr[c] > 0.75])
FEATURES = [c for c in FEATURES if c not in V or c in keep]
X_train, X_test = X_all[FEATURES], X_all_test[FEATURES]
log(f"V columns: {len(V)} -> {len(keep)} | features now {len(FEATURES)}")

# ------------------------------------------------------------------ 4 time split + model
cut = int(n * 0.8)
Xa, ya = X_train.iloc[:cut], y[:cut]
Xb, yb = X_train.iloc[cut:], y[cut:]
params = dict(n_estimators=2000, learning_rate=0.03, num_leaves=48, min_child_samples=40,
              colsample_bytree=0.3, subsample=0.8, subsample_freq=1, reg_lambda=5,
              random_state=SEED, n_jobs=-1, verbose=-1)
model = lgb.LGBMClassifier(**params)
model.fit(Xa, ya, eval_set=[(Xb, yb)], eval_metric="average_precision",
          callbacks=[lgb.early_stopping(100, verbose=False)])
best_iter = int(model.best_iteration_)
p_val = model.predict_proba(Xb)[:, 1]
log(f"validation model: {best_iter} trees")

auroc = float(roc_auc_score(yb, p_val))
auprc = float(average_precision_score(yb, p_val))
thr = float(np.quantile(p_val, 1 - REVIEW_CAPACITY))
amt_b = Xb.TransactionAmt.values
cal = dict(zip(["0.005", "0.01", "0.02", "0.03", "0.05"], [0.005, 0.01, 0.02, 0.03, 0.05]))
cost_rows = []
for cap in cal.values():
    t = float(np.quantile(p_val, 1 - cap))
    fl = p_val >= t
    hit = fl & (yb == 1)
    cost_rows.append(dict(capacity=cap, threshold=round(t, 4), flagged=int(fl.sum()),
                          fraud_caught=int(hit.sum()),
                          recall_count=round(float(hit.sum() / yb.sum()), 3),
                          recall_value=round(float(amt_b[hit].sum() / amt_b[yb == 1].sum()), 3),
                          precision=round(float(hit.sum() / max(fl.sum(), 1)), 3),
                          net_saving_usd=round(float(amt_b[hit].sum() - REVIEW_COST * fl.sum()), 0)))
cost = pd.DataFrame(cost_rows)
log(f"AUROC {auroc:.4f} | AUPRC {auprc:.4f} | threshold {thr:.4f}")

# ------------------------------------------------------------------ 5 ablation on the V trim
abl = []
try:
    m_all = lgb.LGBMClassifier(**params)
    m_all.fit(X_all.iloc[:cut], ya, eval_set=[(X_all.iloc[cut:], yb)],
              eval_metric="average_precision", callbacks=[lgb.early_stopping(100, verbose=False)])
    pa = m_all.predict_proba(X_all.iloc[cut:])[:, 1]
    abl.append(dict(config="no V-trim", groups=[], n_feat=len(X_all.columns),
                    best_iter=int(m_all.best_iteration_),
                    auroc=round(float(roc_auc_score(yb, pa)), 4),
                    auprc=round(float(average_precision_score(yb, pa)), 4)))
except Exception as e:  # noqa: BLE001
    log(f"!! ablation skipped: {e}")
abl.append(dict(config="+V-trim (chosen)", groups=["freq", "uid_agg", "vred"],
                n_feat=len(FEATURES), best_iter=best_iter,
                auroc=round(auroc, 4), auprc=round(auprc, 4)))

# ------------------------------------------------------------------ 6 explain
alert_idx = pd.Series(p_val).sort_values(ascending=False).index[:500]
Xa_explain = Xb.iloc[alert_idx]
contrib = model.booster_.predict(Xa_explain, pred_contrib=True)   # TreeSHAP, no shap package
sv, bias = contrib[:, :-1], float(np.median(contrib[:, -1]))
gain = pd.Series(model.booster_.feature_importance("gain"), index=FEATURES).sort_values(ascending=False)
top_feats = list(gain.head(25).index)
pos = {f: i for i, f in enumerate(FEATURES)}
shap_df = pd.DataFrame(sv[:, [pos[f] for f in top_feats]], index=alert_idx,
                       columns=[f"c__{c}" for c in top_feats])
shap_df["bias"] = bias
log(f"tree-shap: {shap_df.shape} for top-500 alerts")

# ------------------------------------------------------------------ 7 final fit + submission
final_trees = int(best_iter * 1.15)
preds, fitted = [], []
for s in SEEDS:
    m = lgb.LGBMClassifier(**{**params, "n_estimators": final_trees, "random_state": s})
    m.fit(X_train, y)
    preds.append(m.predict_proba(X_test)[:, 1])
    fitted.append(m)
p_test = np.mean(preds, axis=0)
out = pd.DataFrame({"TransactionID": te.TransactionID.values, "isFraud": p_test})
out = sub[["TransactionID"]].merge(out, on="TransactionID", how="left")
assert len(out) == len(sub) and out.isFraud.notna().all() and out.isFraud.between(0, 1).all()
out.to_csv(f"{OUT}/submission.csv", index=False)
log(f"submission written ({len(out)}, 2) | mean p {out.isFraud.mean():.4f}")

booster = fitted[0].booster_
booster.save_model(f"{ART}/lgb_final.txt")

# ------------------------------------------------------------------ 8 artifacts
hold = pd.DataFrame(dict(y=yb, p=p_val, p_lgb=p_val, TransactionAmt=amt_b,
                         hour=(tr.TransactionDT.values[cut:] // 3600) % 24,
                         card1=tr.card1.values[cut:], addr1=tr.addr1.values[cut:],
                         DeviceInfo=tr.DeviceInfo.values[cut:],
                         P_emaildomain=tr.P_emaildomain.values[cut:],
                         ProductCD=tr.ProductCD.values[cut:]))
hold.to_parquet(f"{ART}/holdout_preds.parquet")
test_df = pd.DataFrame(dict(p=p_test, TransactionAmt=te.TransactionAmt.values,
                            card1=te.card1.values, addr1=te.addr1.values,
                            DeviceInfo=te.DeviceInfo.values,
                            P_emaildomain=te.P_emaildomain.values,
                            ProductCD=te.ProductCD.values), index=te.index)
test_df.to_parquet(f"{ART}/test_preds.parquet")
X_test.to_parquet(f"{ART}/X_test.parquet")
shap_df.to_parquet(f"{ART}/shap_holdout.parquet")
gain.rename("gain").to_csv(f"{ART}/feature_importance.csv")
cost.to_csv(f"{ART}/cost_curve.csv", index=False)
wk = hold.assign(day=(tr.TransactionDT.values[cut:] // 86400), week=lambda d: d.day // 7)
weekly = [dict(week=int(w), n=len(g), frauds=int(g.y.sum()),
               auroc=round(float(roc_auc_score(g.y, g.p)), 4),
               auprc=round(float(average_precision_score(g.y, g.p)), 4))
          for w, g in wk.groupby("week") if g.y.nunique() == 2]
pd.DataFrame(weekly).to_csv(f"{ART}/weekly_metrics.csv", index=False)

metrics = dict(
    groups=["freq", "uid_agg", "vred"], n_features=len(FEATURES), features=FEATURES,
    strategy="lgb-simple (3-seed bag)", uid_smoothing=False, smooth_a=None,
    holdout=dict(auroc=round(auroc, 4), auprc=round(auprc, 4)),
    threshold=thr, review_capacity=REVIEW_CAPACITY, review_cost=REVIEW_COST,
    ablation=abl, cv_log=[dict(model="lgb", fold="0.80-1.00", iters=best_iter,
                               auroc=round(auroc, 4), auprc=round(auprc, 4))],
    train_rows=int(n), test_rows=int(len(te)), fraud_rate=float(y.mean()),
    identity_coverage=identity_coverage, n_raw=int(n_raw),
    versions=dict(python=".".join(map(str, __import__("sys").version_info[:3])),
                  numpy=np.__version__, pandas=pd.__version__,
                  sklearn=__import__("sklearn").__version__,
                  lightgbm=lgb.__version__, shap="builtin pred_contrib",
                  pyarrow=__import__("pyarrow").__version__, gpu=False),
    elapsed_s=round(time.time() - T0, 1),
    source="notebook227d2e39b5.ipynb (ported)")
json.dump(metrics, open(f"{ART}/metrics.json", "w"), indent=1)

log(f"artifacts saved: {', '.join(sorted(os.listdir(ART)))}")
print(f"DONE | holdout AUROC {auroc:.4f} AUPRC {auprc:.4f} | thr {thr:.4f} | "
      f"submission {OUT}/submission.csv")
