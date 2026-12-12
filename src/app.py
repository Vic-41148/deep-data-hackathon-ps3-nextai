"""PS3 Fraud Console - Streamlit dashboard.

Reads ONLY the artifacts written by ps3_fraud_pipeline.py (out/artifacts).
It never retrains and never touches the raw CSVs.

Run:  streamlit run app.py
"""
import json
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import networkx as nx
import numpy as np
import pandas as pd
import streamlit as st
from sklearn.metrics import (average_precision_score, confusion_matrix,
                             precision_recall_curve, roc_auc_score, roc_curve)

ART = os.environ.get("ARTIFACTS", "")
if not ART or not os.path.exists(f"{ART}/metrics.json"):
    for _c in ["out/artifacts", "/content/ps3_out/artifacts", "artifacts", "/kaggle/working/artifacts"]:
        if os.path.exists(f"{_c}/metrics.json"):
            ART = _c
            break
USD_INR = 83.0          # assumption, stated in the UI
DEFAULT_REVIEW_COST = 5.0  # USD per manual review, stated in the UI

st.set_page_config(page_title="PS3 Fraud Console", layout="wide",
                   initial_sidebar_state="expanded")

if not ART or not os.path.exists(f"{ART}/metrics.json"):
    st.error("Artifacts not found. Unzip artifacts.zip into out/ or set ARTIFACTS=<dir>.")
    st.stop()


# ----------------------------------------------------------------------------- data
@st.cache_data(show_spinner=False)
def load():
    m = json.load(open(f"{ART}/metrics.json"))
    hold = pd.read_parquet(f"{ART}/holdout_preds.parquet")
    test = pd.read_parquet(f"{ART}/test_preds.parquet")
    fi = pd.read_csv(f"{ART}/feature_importance.csv", index_col=0)["gain"]
    shap_h = pd.read_parquet(f"{ART}/shap_holdout.parquet")
    cost = pd.read_csv(f"{ART}/cost_curve.csv")
    weekly = pd.read_csv(f"{ART}/weekly_metrics.csv")
    Xt = pd.read_parquet(f"{ART}/X_test.parquet")
    return m, hold, test, fi, shap_h, cost, weekly, Xt


@st.cache_resource(show_spinner=False)
def load_booster():
    import lightgbm as lgb
    return lgb.Booster(model_file=f"{ART}/lgb_final.txt")


@st.cache_data(show_spinner=False)
def lgb_test_scores():
    b = load_booster()
    return b.predict(Xt.reindex(columns=b.feature_name()))


m, hold, test, fi, shap_h, cost, weekly, Xt = load()

y = hold["y"].values.astype(int)
p = hold["p"].values

st.title("PS3 · Transaction Fraud Console")
st.caption(
    f"Model: {m['strategy']} · {m['n_features']} features · trained on {m['train_rows']:,} rows · "
    f"evaluated on a time-ordered holdout (last 20% of train time, {len(hold):,} rows; "
    f"also used for model selection, so scores are an upper bound)"
)

tabs = st.tabs(["Overview", "Model", "Alert console", "Explain", "Rescore", "Fraud rings"])

# ----------------------------------------------------------------------------- 1 overview
with tabs[0]:
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Transactions (holdout)", f"{len(hold):,}")
    c2.metric("Fraud rate", f"{y.mean()*100:.2f}%")
    c3.metric("Fraud cases", f"{int(y.sum()):,}")
    c4.metric("Fraud value", f"${hold.loc[hold.y == 1, 'TransactionAmt'].sum():,.0f}")

    left, right = st.columns(2)
    with left:
        st.subheader("Volume and fraud by hour")
        g = hold.groupby("hour").agg(n=("y", "size"), frauds=("y", "sum"))
        g["rate"] = g.frauds / g.n
        fig, ax = plt.subplots(figsize=(7, 3.6))
        ax.bar(g.index, g.n, color="#c9d6e3", label="transactions")
        ax.set_ylabel("transactions")
        ax2 = ax.twinx()
        ax2.plot(g.index, g.rate * 100, color="#c0392b", marker="o", ms=3, label="fraud rate %")
        ax2.set_ylabel("fraud rate %", color="#c0392b")
        ax.set_xlabel("hour of day")
        ax.set_xticks(range(0, 24, 3))
        fig.tight_layout()
        st.pyplot(fig)
        plt.close(fig)
    with right:
        st.subheader("Amount distribution (fraud vs legit)")
        fig, ax = plt.subplots(figsize=(7, 3.6))
        bins = np.logspace(0, np.log10(max(hold.TransactionAmt.max(), 10)), 40)
        ax.hist(hold.loc[hold.y == 0, "TransactionAmt"], bins=bins, alpha=.6, label="legit", color="#7f8c8d")
        ax.hist(hold.loc[hold.y == 1, "TransactionAmt"], bins=bins, alpha=.8, label="fraud", color="#c0392b")
        ax.set_xscale("log"); ax.set_xlabel("TransactionAmt (USD, log)"); ax.set_ylabel("count")
        ax.legend(); fig.tight_layout(); st.pyplot(fig); plt.close(fig)

    st.subheader("Where the fraud sits")
    col = st.selectbox("Break down by", ["ProductCD", "card6", "DeviceType", "P_emaildomain"], index=0)
    if col in hold:
        t = (hold.groupby(col, dropna=False)
             .agg(transactions=("y", "size"), frauds=("y", "sum"), fraud_rate=("y", "mean"),
                  value_usd=("TransactionAmt", "sum"))
             .sort_values("frauds", ascending=False).head(12))
        t["fraud_rate"] = (t.fraud_rate * 100).round(2)
        st.dataframe(t.style.format({"value_usd": "{:,.0f}"}), use_container_width=True)
    else:
        st.info(f"{col} not in artifacts")

# ----------------------------------------------------------------------------- 2 model
with tabs[1]:
    auroc = roc_auc_score(y, p)
    auprc = average_precision_score(y, p)
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("AUROC (time holdout)", f"{auroc:.4f}")
    c2.metric("AUPRC (time holdout)", f"{auprc:.4f}")
    c3.metric("Baseline AUPRC", f"{y.mean():.4f}", help="Random classifier on this holdout")
    c4.metric("Lift", f"{auprc / y.mean():.1f}x")

    left, right = st.columns(2)
    with left:
        st.subheader("ROC")
        fpr, tpr, _ = roc_curve(y, p)
        fig, ax = plt.subplots(figsize=(5.4, 4))
        ax.plot(fpr, tpr, color="#2c3e50", lw=2, label=f"model ({auroc:.4f})")
        ax.plot([0, 1], [0, 1], "--", color="#95a5a6", label="random")
        ax.set_xlabel("false positive rate"); ax.set_ylabel("true positive rate")
        ax.legend(loc="lower right"); fig.tight_layout(); st.pyplot(fig); plt.close(fig)
    with right:
        st.subheader("Precision-recall")
        pr, rc, _ = precision_recall_curve(y, p)
        fig, ax = plt.subplots(figsize=(5.4, 4))
        ax.plot(rc, pr, color="#c0392b", lw=2, label=f"model ({auprc:.4f})")
        ax.axhline(y.mean(), ls="--", color="#95a5a6", label=f"random ({y.mean():.4f})")
        ax.set_xlabel("recall"); ax.set_ylabel("precision")
        ax.legend(); fig.tight_layout(); st.pyplot(fig); plt.close(fig)

    st.subheader("Drift view - metrics by week on the holdout")
    fig, ax = plt.subplots(figsize=(11, 3.2))
    ax.plot(weekly.week, weekly.auroc, marker="o", label="AUROC", color="#2c3e50")
    ax.plot(weekly.week, weekly.auprc, marker="s", label="AUPRC", color="#c0392b")
    ax.set_xlabel("week index"); ax.set_ylabel("score"); ax.set_ylim(0, 1)
    ax.legend(); ax.grid(alpha=.3); fig.tight_layout(); st.pyplot(fig); plt.close(fig)
    st.dataframe(weekly, use_container_width=True)

    with st.expander("Per-model holdout scores"):
        cols = [c for c in hold.columns if c.startswith("p_")]
        rows = []
        for c in cols:
            q = hold[c].dropna()
            if len(q):
                rows.append({"model": c[2:], "AUROC": round(roc_auc_score(y[hold[c].notna()], q), 4),
                             "AUPRC": round(average_precision_score(y[hold[c].notna()], q), 4)})
        st.dataframe(pd.DataFrame(rows), use_container_width=True)

# ----------------------------------------------------------------------------- 3 alert console
with tabs[2]:
    st.subheader("Alert console")
    st.markdown(
        "Set the review capacity. The threshold is the quantile that flags exactly that share "
        "of transactions - it is **not** 0.5."
    )
    c1, c2 = st.columns([2, 1])
    cap = c1.slider("Review capacity (% of transactions flagged)", 1.0, 5.0, 2.0, 0.5) / 100.0
    review_cost = c2.number_input("Review cost per alert (USD, assumption)", 1.0, 50.0, DEFAULT_REVIEW_COST, 1.0)

    thr = float(np.quantile(p, 1 - cap))
    flagged = p >= thr
    hit = flagged & (y == 1)
    n_flag, n_hit = int(flagged.sum()), int(hit.sum())
    precision = n_hit / max(n_flag, 1)
    recall_n = n_hit / max(y.sum(), 1)
    amt = hold.TransactionAmt.values
    value_caught = float(amt[hit].sum())
    value_all_fraud = float(amt[y == 1].sum())
    net = value_caught - review_cost * n_flag

    k1, k2, k3, k4, k5 = st.columns(5)
    k1.metric("Threshold", f"{thr:.3f}")
    k2.metric("Alerts", f"{n_flag:,}", f"{cap*100:.1f}% of traffic")
    k3.metric("Fraud caught", f"{n_hit:,} / {int(y.sum()):,}", f"{recall_n*100:.1f}% recall")
    k4.metric("Precision", f"{precision*100:.1f}%", f"{precision*100/max(y.mean()*100,1e-9):.1f}x base rate")
    k5.metric("Net saving", f"${net:,.0f}", f"Rs {net*USD_INR:,.0f}")

    st.caption(
        f"Loss proxy = sum(TransactionAmt of caught frauds) - review_cost x alerts, "
        f"converted at Rs {USD_INR:.0f}/USD. It is an **assumption**, not observed loss: "
        f"it assumes a caught fraud would otherwise have been lost in full."
    )
    share_val = value_caught / max(value_all_fraud, 1)
    st.progress(min(share_val, 1.0), text=f"Share of fraud value caught: {share_val*100:.1f}%")

    st.subheader("Capacity trade-off on the holdout")
    rows = []
    for c in [0.005, 0.01, 0.02, 0.03, 0.05]:
        t = np.quantile(p, 1 - c); f = p >= t; h = f & (y == 1)
        rows.append({"capacity": f"{c*100:.1f}%", "threshold": round(float(t), 4),
                     "flagged": int(f.sum()), "fraud_caught": int(h.sum()),
                     "precision": round(h.sum() / max(f.sum(), 1), 3),
                     "recall": round(h.sum() / max(y.sum(), 1), 3),
                     "value_caught_usd": round(float(amt[h].sum()), 0),
                     "net_usd": round(float(amt[h].sum() - review_cost * f.sum()), 0)})
    st.dataframe(pd.DataFrame(rows), use_container_width=True)

# ----------------------------------------------------------------------------- 4 explain
with tabs[3]:
    st.subheader("What drives the score")
    top = fi.head(20)[::-1]
    fig, ax = plt.subplots(figsize=(8, 5.5))
    ax.barh(top.index, top.values, color="#34495e")
    ax.set_xlabel("gain"); fig.tight_layout(); st.pyplot(fig); plt.close(fig)

    st.subheader("Why is this transaction an alert?")
    alerts = hold[hold.p >= np.quantile(p, 1 - 0.02)].sort_values("p", ascending=False)
    pick = st.selectbox("Pick an alert (highest scores first)", alerts.index[:200],
                        format_func=lambda i: f"#{i}  p={hold.loc[i,'p']:.3f} (lgb {hold.loc[i,'p_lgb']:.3f})  "
                                              f"${hold.loc[i,'TransactionAmt']:,.0f}  "
                                              f"{hold.loc[i,'ProductCD']}  actual={'FRAUD' if hold.loc[i,'y']==1 else 'legit'}")
    row = shap_h.loc[pick]
    fields = [c[3:] for c in shap_h.columns if c.startswith("c__")]
    contrib = np.array([row[f"c__{f}"] for f in fields])
    order = np.argsort(-np.abs(contrib))[:12][::-1]
    fig, ax = plt.subplots(figsize=(8, 4.6))
    ax.barh([fields[i] for i in order], contrib[order],
            color=["#c0392b" if v > 0 else "#2980b9" for v in contrib[order]])
    ax.axvline(0, color="k", lw=.8)
    ax.set_xlabel("SHAP contribution to log-odds (red = pushes toward fraud)")
    fig.tight_layout(); st.pyplot(fig); plt.close(fig)
    st.caption(f"Explains the LightGBM component (lgb p = {hold.loc[pick,'p_lgb']:.3f}). "
               f"Bias = {row['bias']:.3f} log-odds. Only the top 12 of 25 saved contributions are drawn; "
               f"the rest are omitted, so bars + bias will not sum exactly to the log-odds.")

# ----------------------------------------------------------------------------- 5 rescore
with tabs[4]:
    st.subheader("Rescore a test transaction live")
    st.caption("Pick a row from the 20,000 test transactions, change amount / email domain / product, "
               "and the saved LightGBM model rescores it. Only the model is used - no retraining.")
    booster = load_booster()
    names = booster.feature_name()
    scores = lgb_test_scores()
    thr_lgb = float(np.quantile(scores, 0.98))
    idx = st.selectbox("Test row", test.index[:500],
                       format_func=lambda i: f"#{i}  lgb p={scores[i]:.3f}  "
                                             f"${test.loc[i,'TransactionAmt']:,.0f}  {test.loc[i,'ProductCD']}")

    c1, c2, c3 = st.columns(3)
    amt0 = float(test.loc[idx, "TransactionAmt"])
    new_amt = c1.number_input("TransactionAmt (USD)", 0.5, 20000.0, amt0, 1.0)
    email_opts = sorted([str(v) for v in test.P_emaildomain.dropna().unique() if str(v).lower() != "nan"])
    cur_email = str(test.loc[idx, "P_emaildomain"])
    new_email = c2.selectbox("P_emaildomain", email_opts,
                             index=email_opts.index(cur_email) if cur_email in email_opts else 0)
    prod_opts = sorted([str(v) for v in test.ProductCD.dropna().unique()])
    cur_prod = str(test.loc[idx, "ProductCD"])
    new_prod = c3.selectbox("ProductCD", prod_opts,
                            index=prod_opts.index(cur_prod) if cur_prod in prod_opts else 0)

    if st.button("Rescore", type="primary"):
        frame = Xt.iloc[[idx]].copy().reindex(columns=names)
        row_i = frame.index[0]

        def put(name, val):
            if name in frame.columns:
                try:
                    frame.at[row_i, name] = val
                except (TypeError, ValueError):
                    # categorical column: only accept a value that already exists
                    pass

        put("TransactionAmt", new_amt)
        # amount-derived features, whichever names this model uses
        put("logamt", float(np.log1p(new_amt))); put("amt_log", float(np.log1p(new_amt)))
        put("dollars", float(np.floor(new_amt))); put("amt_cents", float(round((new_amt - np.floor(new_amt)) * 100)))
        put("cents", float(round((new_amt - np.floor(new_amt)) * 100)))
        for mean_c, z_c, dev_c, std_c in [
                ("TransactionAmt_uid_mean", "amt_z", "amt_dev", "TransactionAmt_uid_std"),
                ("uid_amt_mean", "amt_zscore", "amt_vs_uid_mean", "uid_amt_std")]:
            if mean_c in frame.columns:
                mu = float(frame.at[row_i, mean_c])
                sd = float(frame.at[row_i, std_c]) if std_c in frame.columns else np.nan
                put(dev_c, new_amt / mu if mu else np.nan)
                put(z_c, (new_amt - mu) / (sd + 1e-3))
        put("P_emaildomain", new_email)
        if "P_emaildomain_fq" in frame.columns:
            put("P_emaildomain_fq", float((test.P_emaildomain == new_email).sum()))
        put("ProductCD", new_prod)
        if "ProductCD_fq" in frame.columns:
            put("ProductCD_fq", float((test.ProductCD == new_prod).sum()))

        new_p = float(booster.predict(frame)[0])
        old_p = float(scores[idx])
        d1, d2, d3 = st.columns(3)
        d1.metric("Original score (LightGBM)", f"{old_p:.4f}")
        d2.metric("Rescored", f"{new_p:.4f}", f"{(new_p-old_p)*100:+.1f} pts")
        d3.metric("Top-2% test threshold (LightGBM)", f"{thr_lgb:.4f}",
                  "ALERT" if new_p >= thr_lgb else "clear")
        st.caption("Scores here are the LightGBM component alone (no blend, no UID smoothing), "
                   "thresholded at its own top-2% test score. Amount-derived features are recomputed; "
                   "other behavioral features stay as observed.")

# ----------------------------------------------------------------------------- 6 rings
with tabs[5]:
    st.subheader("Fraud rings - flagged transactions sharing an identifier")
    cap6 = st.slider("Flag top % of test transactions", 1.0, 5.0, 2.0, 0.5) / 100.0
    tt = test.copy()
    tt["flag"] = tt.p >= np.quantile(tt.p, 1 - cap6)
    flagged = tt[tt.flag].copy()

    def _ok(v):
        return not (pd.isna(v) or str(v).lower() in ("nan", "none", ""))

    # Identifying keys only: low-cardinality fields (card4, card6, email domain) join everyone.
    flagged["card1_addr1"] = [f"{a}|{b}" if _ok(a) and _ok(b) else None
                              for a, b in zip(flagged.card1, flagged.addr1)]
    link_cols = [c for c in ["card1_addr1", "DeviceInfo"] if c in flagged]
    MAX_HUB = 15   # a value shared by more flagged txns than this is a hub, not a ring

    G = nx.Graph()
    for i, r in flagged.iterrows():
        G.add_node(i, p=float(r.p), amt=float(r.TransactionAmt))
    for c in link_cols:
        vc = flagged[c].map(lambda v: v if _ok(v) else None).value_counts()
        keep = set(vc[(vc >= 2) & (vc <= MAX_HUB)].index)
        for i, v in flagged[c].items():
            if v in keep:
                G.add_node(f"{c}={v}", kind="attr")
                G.add_edge(i, f"{c}={v}")

    txn_nodes = [n for n in G.nodes if isinstance(n, (int, np.integer))]
    comps = sorted(nx.connected_components(G), key=len, reverse=True)
    rings = []
    for comp in comps:
        tx = [n for n in comp if n in txn_nodes]
        if len(tx) >= 3:
            rings.append(tx)
    rings = rings[:30]

    k1, k2, k3 = st.columns(3)
    k1.metric("Flagged", f"{len(flagged):,}")
    k2.metric("Rings found (>=3 txns)", f"{len([c for c in comps if len([n for n in c if n in txn_nodes])>=3])}")
    k3.metric("Value in top rings", f"${sum(flagged.loc[r,'TransactionAmt'].sum() for r in rings):,.0f}")

    if rings:
        biggest = rings[:8]
        fig, ax = plt.subplots(figsize=(11, 6))
        pos = {}
        for k, ring in enumerate(biggest):
            sub = G.subgraph(set(ring) | {n for t in ring for n in G.neighbors(t)})
            pp = nx.spring_layout(sub, seed=42 + k, k=.6)
            xoff = (k % 4) * 3.0; yoff = -(k // 4) * 3.0
            for n, (x, yy) in pp.items():
                pos[n] = (x + xoff, yy + yoff)
        px = [pos[n][0] for n in pos]; py = [pos[n][1] for n in pos]
        tn = [n for n in pos if n in txn_nodes]
        an = [n for n in pos if n not in txn_nodes]
        nx.draw_networkx_edges(G.subgraph(pos), pos, alpha=.25, ax=ax)
        nx.draw_networkx_nodes(G.subgraph(pos), pos, nodelist=tn, node_size=45,
                               node_color=[G.nodes[n]["p"] for n in tn], cmap="YlOrRd", ax=ax)
        nx.draw_networkx_nodes(G.subgraph(pos), pos, nodelist=an, node_size=25,
                               node_color="#95a5a6", node_shape="s", ax=ax)
        ax.set_axis_off(); fig.tight_layout(); st.pyplot(fig); plt.close(fig)

        rows = []
        for k, ring in enumerate(rings[:15], 1):
            sub = flagged.loc[ring]
            rows.append({"ring": k, "transactions": len(ring), "value_usd": round(sub.TransactionAmt.sum(), 0),
                         "mean_score": round(sub.p.mean(), 3),
                         "cards": sub.card1.nunique(), "emails": sub.P_emaildomain.nunique(),
                         "devices": sub.DeviceInfo.replace("nan", np.nan).nunique() if "DeviceInfo" in sub else 0})
        st.dataframe(pd.DataFrame(rows), use_container_width=True)
    else:
        st.info("No ring with 3+ linked flagged transactions at this capacity.")

    with st.expander("Largest connected component detail"):
        if len(comps) and comps[0]:
            comp = comps[0]
            tx = [n for n in comp if n in txn_nodes]
            st.write(f"{len(tx)} transactions, {len(comp)-len(tx)} shared attributes")
            st.dataframe(flagged.loc[tx].sort_values("p", ascending=False).head(40), use_container_width=True)

st.sidebar.header("Run facts")
st.sidebar.json({k: m[k] for k in ["strategy", "groups", "n_features", "train_rows", "test_rows",
                                   "fraud_rate", "threshold", "review_capacity", "uid_smoothing"]})
st.sidebar.caption(f"Holdout AUROC {m['holdout']['auroc']} · AUPRC {m['holdout']['auprc']}")
st.sidebar.caption("Dashboard is read-only: all numbers come from out/artifacts.")
