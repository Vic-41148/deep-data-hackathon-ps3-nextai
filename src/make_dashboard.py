"""Build dashboard.html - a zero-dependency, off-line view of out/artifacts.

    python make_dashboard.py     # writes dashboard.html, open it in any browser

Uses only pandas/sklearn/lightgbm (already needed for the run). Charts are inline SVG,
the capacity slider is plain JS, so there is no Streamlit, no server, no network.
"""
import json
import os

import numpy as np
import pandas as pd
from sklearn.metrics import precision_recall_curve, roc_curve, roc_auc_score, average_precision_score

ART = os.environ.get("ARTIFACTS") or next(
    (c for c in ["out/artifacts", "/content/ps3_out/artifacts", "artifacts"] if os.path.exists(f"{c}/metrics.json")), None)
if not ART:
    raise SystemExit("metrics.json not found: run the pipeline first")
m = json.load(open(f"{ART}/metrics.json"))
hold = pd.read_parquet(f"{ART}/holdout_preds.parquet")
test = pd.read_parquet(f"{ART}/test_preds.parquet")
fi = pd.read_csv(f"{ART}/feature_importance.csv", index_col=0)["gain"]
shap = pd.read_parquet(f"{ART}/shap_holdout.parquet")
Xt = pd.read_parquet(f"{ART}/X_test.parquet")
cost = pd.read_csv(f"{ART}/cost_curve.csv")

y = hold.y.values.astype(int)
p = hold.p.values
auro = roc_auc_score(y, p); aupr = average_precision_score(y, p)
amt = hold.TransactionAmt.values

# ---------- SVG helpers
def poly(vals, w=560, h=200, pad=8, color="#c0392b", ymin=0, ymax=1, xmax=None):
    xs = np.linspace(pad, w - pad, len(vals)) if xmax is None else np.linspace(pad, w - pad, len(vals))
    ys = h - pad - (np.asarray(vals) - ymin) / max(ymax - ymin, 1e-9) * (h - 2 * pad)
    pts = " ".join(f"{x:.1f},{yy:.1f}" for x, yy in zip(xs, ys))
    return f'<polyline fill="none" stroke="{color}" stroke-width="2" points="{pts}"/>'

def rects(vals, labels, w=560, h=190, color="#3b5570", pad=6):
    n = len(vals); bw = (w - 2 * pad) / max(n, 1); mx = max(vals) or 1
    out = []
    for i, (v, lb) in enumerate(zip(vals, labels)):
        bh = (v / mx) * (h - 30)
        out.append(f'<rect x="{pad + i*bw:.1f}" y="{h - 18 - bh:.1f}" width="{bw*0.8:.1f}" height="{bh:.1f}" fill="{color}"/>')
        if i % 3 == 0:
            out.append(f'<text x="{pad + i*bw + bw*0.4:.1f}" y="{h-4}" font-size="9" fill="#8fa3b8" text-anchor="middle">{lb}</text>')
    return "".join(out)

def hbars(items, w=560, row=20, color="#c0392b"):
    mx = max(abs(v) for _, v in items) or 1
    out = []
    for i, (name, v) in enumerate(items):
        bw = abs(v) / mx * (w - 200)
        x = 190 if v >= 0 else 190 - bw
        out.append(f'<rect x="{x:.0f}" y="{i*row+4}" width="{bw:.0f}" height="{row-7}" fill="{color if v>=0 else "#2f6fb0"}"/>')
        out.append(f'<text x="4" y="{i*row+15}" font-size="10" fill="#c9d6e3">{name[:26]}</text>')
        out.append(f'<text x="{190 + (bw+6 if v>=0 else -bw-6):.0f}" y="{i*row+15}" font-size="9" fill="#8fa3b8" text-anchor="{"start" if v>=0 else "end"}">{v:+.2f}</text>')
    return f'<svg viewBox="0 0 {w} {len(items)*row+8}" width="100%">{"".join(out)}</svg>'

# ---------- capacity table (all slider stops precomputed)
caps = np.round(np.arange(0.005, 0.0501, 0.005), 3)
cap_rows = []
for c in caps:
    thr = float(np.quantile(p, 1 - c)); fl = p >= thr; hit = fl & (y == 1)
    cap_rows.append(dict(cap=float(c), thr=round(thr, 4), flagged=int(fl.sum()), caught=int(hit.sum()),
                         precision=round(float(hit.sum() / max(fl.sum(), 1)), 3),
                         recall=round(float(hit.sum() / max(y.sum(), 1)), 3),
                         value=round(float(amt[hit].sum()), 0),
                         net=round(float(amt[hit].sum() - 5.0 * fl.sum()), 0)))

# ---------- hourly
hh = hold.groupby("hour").agg(n=("y", "size"), f=("y", "sum"))
hh["rate"] = hh.f / hh.n

# ---------- ROC / PR
fpr, tpr, _ = roc_curve(y, p)
pr, rc, _ = precision_recall_curve(y, p)
step = max(1, len(fpr) // 300)

# ---------- SHAP waterfall for the highest-scoring true fraud
alerts = hold[(hold.p >= np.quantile(p, .98)) & (hold.y == 1)].sort_values("p", ascending=False)
pick = alerts.index[0] if len(alerts) else hold.p.idxmax()
if pick not in shap.index:
    pick = shap.index[0] if len(shap) else hold.p.idxmax()
row = shap.loc[pick]
fields = [c[3:] for c in shap.columns if c.startswith("c__")]
contrib = [(f, float(row[f"c__{f}"])) for f in fields]
contrib.sort(key=lambda t: -abs(t[1]))
shap_html = hbars(contrib[:12], w=560)

# ---------- rings (no networkx: group by shared key, hub-capped)
tt = test.copy(); tt["flag"] = tt.p >= np.quantile(tt.p, 1 - 0.02)
fl = tt[tt.flag].copy()
fl["card1_addr1"] = [f"{a:.0f}|{b:.0f}" if pd.notna(a) and pd.notna(b) else None for a, b in zip(fl.card1, fl.addr1)]
rings = []
for col in ["card1_addr1", "DeviceInfo"]:
    vc = fl[col].dropna().value_counts()
    vc = vc[(vc >= 3) & (vc <= 15)]
    for k, n in vc.items():
        sub = fl[fl[col] == k]
        rings.append(dict(key=f"{col}={str(k)[:24]}", n=int(n), value=float(sub.TransactionAmt.sum()),
                          meanp=float(sub.p.mean()), fraud_note=""))
rings = sorted(rings, key=lambda r: -r["n"])[:12]

# ---------- rescore grid (real booster, amount multipliers)
import lightgbm as lgb
b = lgb.Booster(model_file=f"{ART}/lgb_final.txt")
names = b.feature_name()
X = Xt.reindex(columns=names)
rows = [0, 5, 17, 42, 99]
grid = []
for i in rows:
    base = X.iloc[[i]].copy(); rown = base.index[0]
    a0 = float(base.at[rown, "TransactionAmt"])
    out = []
    for mult in [0.5, 1, 2, 5, 10]:
        f = base.copy(); a = a0 * mult
        def put(k, v):
            if k in f.columns:
                try: f.at[rown, k] = v
                except (TypeError, ValueError): pass
        put("TransactionAmt", a)
        # amount-derived features, whichever names this model uses
        put("logamt", float(np.log1p(a))); put("amt_log", float(np.log1p(a)))
        put("dollars", float(np.floor(a))); put("cents", float(round((a - np.floor(a)) * 100)))
        put("amt_cents", float(round((a - np.floor(a)) * 100)))
        for mean_c, z_c, dev_c, std_c in [
                ("TransactionAmt_uid_mean", "amt_z", "amt_dev", "TransactionAmt_uid_std"),
                ("uid_amt_mean", "amt_zscore", "amt_vs_uid_mean", "uid_amt_std")]:
            if mean_c in f.columns:
                mu = float(f.at[rown, mean_c])
                sd = float(f.at[rown, std_c]) if std_c in f.columns else np.nan
                put(dev_c, a / mu if mu else np.nan)
                put(z_c, (a - mu) / (sd + 1e-3))
        out.append(round(float(b.predict(f)[0]), 4))
    grid.append(dict(row=int(i), amt=round(a0, 2), scores=out))

# ---------- ablation rows
abl = sorted(m["ablation"], key=lambda r: -r["auprc"])
abl_html = "".join(f"<tr><td>{r['config']}</td><td>{r['n_feat']}</td><td>{r['auroc']:.4f}</td><td>{r['auprc']:.4f}</td></tr>" for r in abl)

hook = f"""
<script>
const CAPS = {json.dumps(cap_rows)};
function upd(i) {{
  const r = CAPS[i];
  document.getElementById('capPct').textContent = (r.cap*100).toFixed(1) + '%';
  document.getElementById('thr').textContent = r.thr.toFixed(3);
  document.getElementById('flag').textContent = r.flagged.toLocaleString();
  document.getElementById('caught').textContent = r.caught + ' / {int(y.sum())}';
  document.getElementById('prec').textContent = (r.precision*100).toFixed(1) + '%';
  document.getElementById('rec').textContent = (r.recall*100).toFixed(1) + '%';
  document.getElementById('net').textContent = '$' + r.net.toLocaleString();
  document.getElementById('rs').textContent = '₹' + Math.round(r.net*83).toLocaleString();
}}
</script>"""

CSS = """
body{background:#0f172a;color:#e5e7eb;font:15px/1.5 system-ui,Segoe UI,Roboto,sans-serif;margin:0}
.wrap{max-width:1180px;margin:0 auto;padding:28px}
h1{font-size:26px;margin:0 0 4px}h3{margin:26px 0 8px;font-size:16px;color:#cbd5e1}
.sub{color:#94a3b8;font-size:13px;margin-bottom:22px}
.grid{display:grid;grid-template-columns:repeat(4,1fr);gap:12px}
.card{background:#1e293b;border-radius:10px;padding:14px}
.big{font-size:26px;font-weight:700}.lbl{color:#94a3b8;font-size:11px;text-transform:uppercase;letter-spacing:.04em}
.panel{background:#16233a;border-radius:10px;padding:16px;margin-top:14px}
table{width:100%;border-collapse:collapse;font-size:13px}th,td{padding:6px 8px;text-align:left;border-bottom:1px solid #26364f}
th{color:#94a3b8;font-weight:600}input[type=range]{width:100%}
.flex{display:grid;grid-template-columns:1fr 1fr;gap:14px}
@media(max-width:800px){.grid{grid-template-columns:repeat(2,1fr)}.flex{grid-template-columns:1fr}}
code{background:#0b1220;padding:1px 5px;border-radius:4px}
"""

html = f"""<!doctype html><html><head><meta charset="utf-8"><title>PS3 Fraud Console</title>
<style>{CSS}</style>{hook}</head><body><div class="wrap">
<h1>PS3 · Transaction Fraud Console</h1>
<div class="sub">{m['strategy']} · {m['n_features']} features · trained on {m['train_rows']:,} rows ·
holdout = last 20% of train time ({len(hold):,} rows), also used for selection → scores are an upper bound</div>

<div class="grid">
 <div class="card"><div class="lbl">AUROC (time holdout)</div><div class="big">{auro:.4f}</div></div>
 <div class="card"><div class="lbl">AUPRC (time holdout)</div><div class="big">{aupr:.4f}</div></div>
 <div class="card"><div class="lbl">Base rate</div><div class="big">{y.mean()*100:.2f}%</div></div>
 <div class="card"><div class="lbl">Lift</div><div class="big">{aupr/y.mean():.1f}x</div></div>
</div>

<h3>Alert console</h3>
<div class="panel">
 <div style="display:flex;justify-content:space-between"><span class="lbl">Review capacity</span><b id="capPct">2.0%</b></div>
 <input type="range" min="0" max="{len(cap_rows)-1}" value="{list(caps).index(0.02) if 0.02 in caps else 3}"
        oninput="upd(this.value)">
 <div class="grid" style="margin-top:14px">
  <div class="card"><div class="lbl">Threshold</div><div class="big" id="thr"></div></div>
  <div class="card"><div class="lbl">Alerts</div><div class="big" id="flag"></div></div>
  <div class="card"><div class="lbl">Fraud caught</div><div class="big" id="caught"></div></div>
  <div class="card"><div class="lbl">Precision</div><div class="big" id="prec"></div></div>
 </div>
 <div class="grid" style="margin-top:12px">
  <div class="card"><div class="lbl">Recall (count)</div><div class="big" id="rec"></div></div>
  <div class="card"><div class="lbl">Net saving (USD)</div><div class="big" id="net"></div></div>
  <div class="card"><div class="lbl">Net saving (₹, assumed 83)</div><div class="big" id="rs"></div></div>
  <div class="card"><div class="lbl">Loss proxy</div><div style="font-size:12px;color:#94a3b8">caught ticket value − $5 × alerts. Assumption, not observed loss.</div></div>
 </div>
</div>

<h3>Fraud by hour (holdout)</h3>
<div class="panel"><svg viewBox="0 0 560 190" width="100%">{rects(hh.n.values, [str(h) for h in hh.index])}
<polyline fill="none" stroke="#e11d48" stroke-width="2" points="{' '.join(f'{6+(560-12)*i/(len(hh)-1):.1f},{190-18-(hh.rate.values[i]/hh.rate.max())*(190-48):.1f}' for i in range(len(hh)))}"/></svg>
<div class="sub" style="margin:4px 0 0">bars = transactions, red line = fraud rate (scaled)</div></div>

<div class="flex">
 <div><h3>ROC</h3><div class="panel"><svg viewBox="0 0 560 210" width="100%">
  <line x1="8" y1="202" x2="552" y2="202" stroke="#26364f"/><line x1="8" y1="8" x2="8" y2="202" stroke="#26364f"/>
  {poly(fpr[::step], color="#2f6fb0", ymax=1)}
  {poly(tpr[::step], color="#e11d48", ymax=1, xmax=1)}
  <text x="470" y="30" font-size="11" fill="#e11d48">AUROC {auro:.3f}</text></svg></div></div>
 <div><h3>Precision–recall</h3><div class="panel"><svg viewBox="0 0 560 210" width="100%">
  <line x1="8" y1="202" x2="552" y2="202" stroke="#26364f"/><line x1="8" y1="8" x2="8" y2="202" stroke="#26364f"/>
  {poly(pr[::step], color="#e11d48")}
  <line x1="8" y1="{202-(y.mean())*(202-16):.0f}" x2="552" y2="{202-(y.mean())*(202-16):.0f}" stroke="#64748b" stroke-dasharray="4"/>
  <text x="430" y="30" font-size="11" fill="#e11d48">AUPRC {aupr:.3f}</text></svg></div></div>
</div>

<h3>Why this alert? (top holdout fraud, highest score)</h3>
<div class="panel">{shap_html}
<div class="sub" style="margin:6px 0 0">LightGBM contributions in log-odds (red pushes toward fraud, blue away). Top 12 of 25 saved.</div></div>

<h3>Rescore: what changing the amount does (real model, 5 test rows)</h3>
<div class="panel"><table>
<tr><th>row</th><th>amount</th><th>×0.5</th><th>×1</th><th>×2</th><th>×5</th><th>×10</th></tr>
{''.join(f"<tr><td>{g['row']}</td><td>${g['amt']:,.2f}</td>" + ''.join(f"<td>{s:.4f}</td>" for s in g['scores']) + "</tr>" for g in grid)}
</table><div class="sub" style="margin:8px 0 0">Same model the Streamlit app calls live; here precomputed so the page needs no server.</div></div>

<h3>Shared-identifier groups at 2% capacity</h3>
<div class="panel"><table>
<tr><th>shared key</th><th>flaggged txns</th><th>value (USD)</th><th>mean score</th></tr>
{''.join(f"<tr><td><code>{r['key']}</code></td><td>{r['n']}</td><td>${r['value']:,.0f}</td><td>{r['meanp']:.3f}</td></tr>" for r in rings)}
</table><div class="sub" style="margin:8px 0 0">Card+address pairs and devices shared by 3–15 flagged transactions. A shared key is a lead, not proof of a ring.</div></div>

<h3>Ablation (AUPRC, time holdout)</h3>
<div class="panel"><table><tr><th>feature set</th><th>n</th><th>AUROC</th><th>AUPRC</th></tr>{abl_html}</table></div>

<div class="sub" style="margin-top:22px">Generated from <code>{ART}</code> · no server, no retraining · sliders and tables are precomputed from the same artifacts.</div>
</div><script>upd({list(caps).index(0.02) if 0.02 in caps else 3});</script></body></html>"""

open("dashboard.html", "w").write(html)
print("wrote dashboard.html", round(len(html) / 1024, 1), "KB")
