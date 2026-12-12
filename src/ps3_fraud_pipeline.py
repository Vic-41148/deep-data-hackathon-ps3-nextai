# %% [markdown]
# # Deep Data Hack 3.0 | PS3: E-commerce Transaction Fraud Detection
# **Run top to bottom.** ~25-35 min on a 2-core Colab CPU; ~8-15 min on a 20-core box or T4 GPU.
#
# | Step | Cell | Output |
# |---|---|---|
# | 0 | config | paths, flags |
# | 1 | load | merged train / test |
# | 2 | features | 4 feature groups (freq, uid_agg, causal, vred) |
# | 3 | ablation | picks the best feature set on the future-holdout |
# | 4 | v0 safety submission | `submission.csv` (submit this early) |
# | 5 | time-fold CV | LGBM + XGB + CatBoost, out-of-fold preds |
# | 6 | blend + UID smoothing decision | chosen on folds, not on test |
# | 7 | cost / alert threshold | review-capacity table |
# | 8 | final fit + `submission.csv` | probabilities for all test rows |
# | 9 | dashboard artifacts | `/artifacts/*` for Streamlit |
#
# **Validation rule:** train on the earlier part of time, validate on the later part (test is later than train).
# **Label rule:** `isFraud` is only used from train rows. Frequency/aggregate features use train+test *features* only (label-free).

# %% 0. config
import os, glob, json, time, warnings, subprocess
warnings.filterwarnings('ignore')
import numpy as np, pandas as pd, lightgbm as lgb
from sklearn.metrics import roc_auc_score, average_precision_score

FAST = bool(int(os.environ.get('FAST', '0')))      # FAST=1 only for smoke tests
STOP_AFTER = os.environ.get('STOP_AFTER', '')      # smoke-test helper, leave empty on Kaggle
SEED = 42
SEEDS_FINAL = [42] if FAST else [42, 7, 2026]
FOLDS = [(0.50, 0.65), (0.65, 0.80), (0.80, 1.00)]   # expanding time windows; last fold = time-ordered holdout (also used for selection)
REVIEW_CAPACITY = 0.02      # alert budget: share of transactions analysts can review
REVIEW_COST = 5.0           # assumed cost per manual review (USD) - state it as an assumption
FORCE_GROUPS = None         # e.g. ['freq','uid_agg'] to skip the ablation choice
def pick_out():
    if os.environ.get('OUT'): return os.environ['OUT']
    if os.path.isdir('/content'): return '/content/ps3_out'      # Colab
    if os.path.isdir('/kaggle/working'): return '/kaggle/working'  # Kaggle
    return './out'
OUT = pick_out()
ART = f'{OUT}/artifacts'
os.makedirs(ART, exist_ok=True)
T0 = time.time()

def tick(msg): print(f'[{time.time()-T0:6.0f}s] {msg}', flush=True)
def halt(step):
    if STOP_AFTER == step: raise SystemExit(f'stopped after {step}')

def find_data():
    d = os.environ.get('DATA_DIR')
    if d and os.path.exists(f'{d}/train_transaction.csv'): return d
    cands = ['/content/PS3', '/content/drive/MyDrive/PS3', '/content/ps3', './PS3',
             '/kaggle/input/ps3', '/content/data']
    for c in cands:
        if os.path.exists(f'{c}/train_transaction.csv'): return c
    hits = (glob.glob('/kaggle/input/**/train_transaction.csv', recursive=True)
            or glob.glob('/content/**/train_transaction.csv', recursive=True)
            or glob.glob('./**/train_transaction.csv', recursive=True))
    assert hits, 'train_transaction.csv not found: upload PS3/ to /content/PS3 or set DATA_DIR'
    return os.path.dirname(hits[0])

try: GPU = subprocess.run(['nvidia-smi'], capture_output=True).returncode == 0
except Exception: GPU = False
D = find_data(); LOG = []
def log(**kw): LOG.append(kw); print(kw, flush=True)
def met(yt, p): return dict(auroc=round(float(roc_auc_score(yt, p)), 4), auprc=round(float(average_precision_score(yt, p)), 4))
def save_df(df, name):
    df.to_parquet(f'{ART}/{name}.parquet', index=False)
tick(f'data dir: {D} | GPU={GPU} | FAST={FAST}')

# %% 1. load + merge
tt = pd.read_csv(f'{D}/train_transaction.csv'); ti = pd.read_csv(f'{D}/train_identity.csv')
te = pd.read_csv(f'{D}/test_transaction.csv');  tei = pd.read_csv(f'{D}/test_identity.csv')
ss = pd.read_csv(f'{D}/sample_submission.csv')
tr = tt.merge(ti, on='TransactionID', how='left').sort_values('TransactionDT').reset_index(drop=True)
ts = te.merge(tei, on='TransactionID', how='left').sort_values('TransactionDT').reset_index(drop=True)
y = tr.isFraud.values.astype(int); n = len(tr)
ID_COLS = [c for c in tr.columns if c.startswith('id_') or c in ('DeviceType','DeviceInfo')]
ID_COV = float(tr[ID_COLS].notna().any(axis=1).mean())
A = pd.concat([tr.drop(columns='isFraud'), ts], ignore_index=True)
assert A.TransactionDT.is_monotonic_increasing, 'test must be later than train for the causal features'
for c in A.select_dtypes('float64').columns:
    if c != 'TransactionAmt': A[c] = A[c].astype('float32')
RAW = [c for c in A.columns if c != 'TransactionID']
print(f'train {n} | test {len(ts)} | fraud rate {y.mean():.4f} | train DT {tr.TransactionDT.min()}-{tr.TransactionDT.max()} | test DT {ts.TransactionDT.min()}-{ts.TransactionDT.max()}')

# %% 2. feature engineering (label-free)
def code(s): return pd.factorize(s.astype(str))[0]

def fe(A):
    G = {}
    A['day'] = A.TransactionDT / 86400
    A['hour'] = (A.TransactionDT // 3600) % 24
    A['dow'] = (A.TransactionDT // 86400) % 7
    A['dollars'] = np.floor(A.TransactionAmt)
    A['cents'] = ((A.TransactionAmt - A.dollars) * 100).round()
    A['logamt'] = np.log1p(A.TransactionAmt)
    c1a1 = A.card1.astype(str) + '_' + A.addr1.astype(str)
    A['c1a1'] = code(c1a1)
    A['c1a1e'] = code(c1a1 + '_' + A.P_emaildomain.astype(str))
    A['uid'] = code(A.card1.astype(str) + '_' + A.addr1.astype(str) + '_' + np.floor(A.day - A.D1.fillna(-999)).astype(str))  # 1st-place client id
    fq = []
    for c in ['card1','card2','card3','card4','card5','card6','addr1','addr2','P_emaildomain','R_emaildomain',
              'DeviceInfo','id_30','id_31','id_33','ProductCD','c1a1','c1a1e','uid']:
        if c in A:
            A[c + '_fq'] = A[c].map(A[c].value_counts(dropna=False)).astype('float32'); fq.append(c + '_fq')
    G['freq'] = fq + ['hour', 'dow', 'dollars', 'cents', 'logamt']

    agg = []
    for col in ['TransactionAmt','D4','D9','D10','D15','C1','C2','C4','C5','C6','C7','C8','C9','C10','C11','C12','C13','C14']:
        if col not in A: continue
        g = A.groupby('uid')[col]
        A[col + '_uid_mean'] = g.transform('mean').astype('float32'); agg.append(col + '_uid_mean')
        if col in ('TransactionAmt','D4','D9','D10','D15'):
            A[col + '_uid_std'] = g.transform('std').astype('float32'); agg.append(col + '_uid_std')
    A['amt_dev'] = (A.TransactionAmt / A.TransactionAmt_uid_mean).astype('float32')
    A['amt_z'] = ((A.TransactionAmt - A.TransactionAmt_uid_mean) / (A.TransactionAmt_uid_std + 1e-3)).astype('float32')
    g = A.groupby('c1a1e').TransactionAmt
    A['amt_c1a1e_mean'] = g.transform('mean').astype('float32'); A['amt_c1a1e_std'] = g.transform('std').astype('float32')
    G['uid_agg'] = agg + ['amt_dev', 'amt_z', 'amt_c1a1e_mean', 'amt_c1a1e_std']

    cz = []   # CAUSAL / past-only behaviour (A is sorted by time): time since last txn, running count, amount vs past
    for k in ['uid', 'card1']:
        g = A.groupby(k)
        A[f'{k}_gap'] = (A.TransactionDT - g.TransactionDT.shift(1)).astype('float32')
        A[f'{k}_cum'] = g.cumcount().astype('float32')
        A[f'{k}_prev_amt_ratio'] = (A.TransactionAmt / g.TransactionAmt.shift(1)).astype('float32')
        past = (g.TransactionAmt.cumsum() - A.TransactionAmt) / A[f'{k}_cum'].replace(0, np.nan)
        A[f'{k}_amt_vs_past'] = (A.TransactionAmt / past).astype('float32')
        cz += [f'{k}_gap', f'{k}_cum', f'{k}_prev_amt_ratio', f'{k}_amt_vs_past']
    G['causal'] = cz
    return G

G = fe(A)
A = A.copy()          # de-fragment: fe() inserted ~200 columns one at a time

def reduce_v(A, Vs, thr=0.75):   # 1st-place V-column cull: same NaN pattern + corr>thr -> keep most unique
    keep, sig = [], A[Vs].isna().sum()
    for _, cols in sig.groupby(sig):
        cols = list(cols.index)
        if len(cols) == 1: keep += cols; continue
        Cm = A[cols].corr().abs(); nun = A[cols].nunique(); left = set(cols)
        for c in sorted(cols, key=lambda c: -nun[c]):
            if c in left: keep.append(c); left -= set(Cm.index[Cm[c] > thr])
    return keep

V_ALL = [c for c in RAW if c[0] == 'V' and c[1:].isdigit()]
V_KEEP = reduce_v(A, V_ALL)
print(f'V columns {len(V_ALL)} -> {len(V_KEEP)} | groups: ' + ', '.join(f'{k}={len(v)}' for k, v in G.items()))

CATS = [c for c in RAW if not pd.api.types.is_numeric_dtype(A[c])]
CODES = {c: A[c].astype('category').cat.codes.astype('float32').replace(-1, np.nan) for c in CATS}
for c in CATS: A[c] = A[c].astype('category')
A = A.copy()

def cols_for(groups):
    cols = [c for c in RAW if not ('vred' in groups and c in V_ALL and c not in V_KEEP)]
    for g in groups:
        if g != 'vred': cols += G[g]
    seen = set(); return [c for c in cols if not (c in seen or seen.add(c))]

def num_frame(cols):   # numeric version for XGBoost / CatBoost (category -> codes)
    X = A[cols].copy()
    for c in cols:
        if c in CATS: X[c] = CODES[c]
    return X
tick('features ready')

# %% model helpers (LightGBM / XGBoost / CatBoost), recency-weighted
def recency(m, lo=0.3): return np.linspace(lo, 1.0, m)

def fit_lgb(X, tri, vai=None, seed=SEED, n_iter=None):
    p = dict(n_estimators=n_iter or (300 if FAST else 2000), learning_rate=0.08 if FAST else 0.03, num_leaves=48,
             colsample_bytree=0.3, subsample=0.8, subsample_freq=1, min_child_samples=40, reg_lambda=5,
             random_state=seed, n_jobs=-1, verbose=-1)
    m = lgb.LGBMClassifier(**p); w = recency(len(tri))
    if vai is None: return m.fit(X.iloc[tri], y[tri], sample_weight=w)
    return m.fit(X.iloc[tri], y[tri], sample_weight=w, eval_set=[(X.iloc[vai], y[vai])], eval_metric='auc',
                 callbacks=[lgb.early_stopping(100, verbose=False)])

def fit_xgb(X, tri, vai=None, seed=SEED, n_iter=None):
    import xgboost as xgb
    p = dict(n_estimators=n_iter or (300 if FAST else 2000), learning_rate=0.08 if FAST else 0.03, max_depth=8, subsample=0.8,
             colsample_bytree=0.4, min_child_weight=3, reg_lambda=5, tree_method='hist', eval_metric='auc',
             random_state=seed, n_jobs=-1)
    if GPU: p['device'] = 'cuda'
    if vai is not None: p['early_stopping_rounds'] = 100
    w = recency(len(tri))
    def _fit(pp):
        m = xgb.XGBClassifier(**pp)
        if vai is None: return m.fit(X.iloc[tri], y[tri], sample_weight=w, verbose=False)
        return m.fit(X.iloc[tri], y[tri], sample_weight=w, eval_set=[(X.iloc[vai], y[vai])], verbose=False)
    try:
        return _fit(p)
    except Exception as e:
        if 'cuda' in p:
            print('xgb GPU failed, retrying on CPU:', str(e)[:120])
            p = {k: v for k, v in p.items() if k != 'device'}; return _fit(p)
        raise

def fit_cat(X, tri, vai=None, seed=SEED, n_iter=None):
    from catboost import CatBoostClassifier
    p = dict(iterations=n_iter or (200 if FAST else 1500), learning_rate=0.1 if FAST else 0.05, depth=6, l2_leaf_reg=5,
             eval_metric='AUC', random_seed=seed, verbose=0, thread_count=-1)
    if GPU: p['task_type'] = 'GPU'
    w = recency(len(tri))
    def _fit(pp):
        q = dict(pp)
        if vai is not None: q.update(od_type='Iter', od_wait=100)
        mdl = CatBoostClassifier(**q)
        if vai is None: return mdl.fit(X.iloc[tri], y[tri], sample_weight=w)
        return mdl.fit(X.iloc[tri], y[tri], sample_weight=w, eval_set=(X.iloc[vai], y[vai]), use_best_model=True)
    try:
        return _fit(p)
    except Exception as e:
        if 'GPU' in p:
            print('catboost GPU failed, retrying on CPU:', str(e)[:120])
            p = {k: v for k, v in p.items() if k != 'task_type'}; return _fit(p)
        raise

best_it = {'lgb': lambda m: int(m.best_iteration_ or m.n_estimators), 'xgb': lambda m: int(m.best_iteration) + 1,
           'cat': lambda m: int(m.get_best_iteration()) + 1}

# %% 3. ablation: which feature groups help on the future-holdout (last 20%)
cut = int(n * 0.8); itr, iva = np.arange(cut), np.arange(cut, n)
cfgs = [('raw', []), ('+freq', ['freq']), ('+uid_agg', ['freq', 'uid_agg']), ('+causal', ['freq', 'uid_agg', 'causal']),
        ('+vred', ['freq', 'uid_agg', 'vred']), ('+causal+vred', ['freq', 'uid_agg', 'causal', 'vred'])]
abl = []
for name, gs in cfgs:
    cols = cols_for(gs); XL = A[cols]; m = fit_lgb(XL, itr, iva, n_iter=200 if FAST else 700)
    p = m.predict_proba(XL.iloc[iva])[:, 1]
    abl.append(dict(config=name, groups=gs, n_feat=len(cols), best_iter=best_it['lgb'](m), **met(y[iva], p))); tick(abl[-1])
abl_df = pd.DataFrame(abl); print(abl_df[['config', 'n_feat', 'best_iter', 'auroc', 'auprc']].to_string(index=False))
best_row = abl_df.sort_values(['auprc', 'auroc'], ascending=False).iloc[0]
GROUPS = FORCE_GROUPS if FORCE_GROUPS is not None else best_row.groups
COLS = cols_for(GROUPS); XL = A[COLS]; XN = num_frame(COLS)
print('CHOSEN groups:', GROUPS, '| features:', len(COLS))
halt('abl')

# %% helpers: submission writer with hard checks
def write_submission(p, path):
    pred = pd.DataFrame({'TransactionID': A.TransactionID.values[n:].astype(int), 'isFraud': np.clip(p, 0, 1)})
    sub = ss[['TransactionID']].merge(pred, on='TransactionID', how='left')
    assert len(sub) == len(ss) and sub.isFraud.notna().all(), 'missing/NaN predictions'
    assert set(sub.TransactionID) == set(ss.TransactionID) and sub.isFraud.between(0, 1).all()
    sub.to_csv(path, index=False); print('wrote', path, sub.shape, '| mean p %.4f' % sub.isFraud.mean())

# %% 4. v0 SAFETY submission (single LGBM on all train rows) -> submit this early
m0 = fit_lgb(XL, np.arange(n), n_iter=max(50, int(best_row.best_iter * 1.15)))
p0 = m0.predict_proba(XL.iloc[n:])[:, 1]
write_submission(p0, f'{OUT}/submission_v0.csv')      # safety copy, never overwritten
write_submission(p0, f'{OUT}/submission.csv')
halt('v0')

# %% 5. expanding time-fold CV: LightGBM + XGBoost + CatBoost -> out-of-fold predictions
def run_cv(name, fitter, X):
    oof = np.full(n, np.nan); iters, models = [], []
    for a, b in FOLDS:
        tri, vai = np.arange(int(n * a)), np.arange(int(n * a), int(n * b))
        m = fitter(X, tri, vai); oof[vai] = m.predict_proba(X.iloc[vai])[:, 1]
        iters.append(best_it[name](m)); models.append(m)
        log(model=name, fold=f'{a:.2f}-{b:.2f}', iters=iters[-1], **met(y[vai], oof[vai]))
    return oof, iters, models

OOF, ITERS, FOLD_MODELS = {}, {}, {}
OOF['lgb'], ITERS['lgb'], FOLD_MODELS['lgb'] = run_cv('lgb', fit_lgb, XL)
for name, fitter in [('xgb', fit_xgb), ('cat', fit_cat)]:
    try: OOF[name], ITERS[name], FOLD_MODELS[name] = run_cv(name, fitter, XN)
    except Exception as e: print(f'!! {name} skipped: {e}')
tick('CV done'); halt('cv')

# %% 6. blend + UID smoothing decision (decided on the folds, never on test)
fold_idx = [np.arange(int(n * a), int(n * b)) for a, b in FOLDS]
def fold_scores(p): return [met(y[i], p[i])['auprc'] for i in fold_idx]
cands = {k: v for k, v in OOF.items()}
if len(OOF) > 1: cands['blend'] = np.mean([OOF[k] for k in OOF], axis=0)
summary = {k: float(np.mean(fold_scores(v))) for k, v in cands.items()}
STRATEGY = max(summary, key=summary.get)
print('mean AUPRC over folds:', {k: round(v, 4) for k, v in summary.items()}, '-> use', STRATEGY)

def smooth(p, codes, a):
    c = pd.factorize(codes)[0]; s = (np.bincount(c, weights=p) / np.bincount(c))[c]; return (1 - a) * p + a * s
uidv = A.uid.values
def smoothed_oof(p, a):
    q = p.copy()
    for i in fold_idx: q[i] = smooth(p[i], uidv[i], a)
    return q
SM_A = 0.3; q = smoothed_oof(cands[STRATEGY], SM_A)
gain = [fold_scores(q)[k] - fold_scores(cands[STRATEGY])[k] for k in (1, 2)]
USE_SMOOTH = all(g > 0 for g in gain)
print(f'UID smoothing a={SM_A}: AUPRC change on last 2 folds = {np.round(gain, 4)} -> use={USE_SMOOTH}')
P_OOF = q if USE_SMOOTH else cands[STRATEGY]
hold = fold_idx[-1]; HOLD = met(y[hold], P_OOF[hold])
print('TIME HOLDOUT (last 20%; also used for selection):', HOLD)

# %% 7. cost-based alert threshold on the holdout
amt = A.TransactionAmt.values[:n]; ph, yh, ah = P_OOF[hold], y[hold], amt[hold]
rows = []
for cap in [0.005, 0.01, 0.02, 0.03, 0.05]:
    thr = np.quantile(ph, 1 - cap); fl = ph >= thr; hit = fl & (yh == 1)
    rows.append(dict(capacity=cap, threshold=round(float(thr), 4), flagged=int(fl.sum()), fraud_caught=int(hit.sum()),
                     recall_count=round(hit.sum() / yh.sum(), 3), recall_value=round(ah[hit].sum() / ah[yh == 1].sum(), 3),
                     precision=round(hit.sum() / max(fl.sum(), 1), 3), net_saving_usd=round(float(ah[hit].sum() - REVIEW_COST * fl.sum()), 0)))
cost_df = pd.DataFrame(rows); print(cost_df.to_string(index=False))
cost_df.to_csv(f'{ART}/cost_curve.csv', index=False)
THR = float(np.quantile(ph, 1 - REVIEW_CAPACITY)); print(f'operating threshold at {REVIEW_CAPACITY:.0%} review capacity: {THR:.4f}')

# %% 8. FINAL fit on ALL train rows -> test probabilities -> submission.csv
fin_iter = {k: max(50, int(np.mean(v) * 1.15)) for k, v in ITERS.items()}
PT = {}
SEED_MODELS = {s: fit_lgb(XL, np.arange(n), seed=s, n_iter=fin_iter['lgb']) for s in SEEDS_FINAL}
PT['lgb'] = np.mean([mm.predict_proba(XL.iloc[n:])[:, 1] for mm in SEED_MODELS.values()], axis=0)
FINAL_LGB = SEED_MODELS[SEED]
if 'xgb' in OOF: PT['xgb'] = fit_xgb(XN, np.arange(n), n_iter=fin_iter['xgb']).predict_proba(XN.iloc[n:])[:, 1]
if 'cat' in OOF: PT['cat'] = fit_cat(XN, np.arange(n), n_iter=fin_iter['cat']).predict_proba(XN.iloc[n:])[:, 1]
p_test = np.mean([PT[k] for k in PT], axis=0) if STRATEGY == 'blend' else PT[STRATEGY]
if USE_SMOOTH: p_test = smooth(p_test, uidv[n:], SM_A)
write_submission(p_test, f'{OUT}/submission.csv'); tick('final submission written'); halt('final')

# %% 9. dashboard artifacts (Streamlit reads these; it never retrains)
DESC = ['TransactionID', 'TransactionDT', 'TransactionAmt', 'ProductCD', 'card1', 'card4', 'card6', 'addr1',
        'P_emaildomain', 'R_emaildomain', 'DeviceType', 'DeviceInfo', 'uid']
def desc(idx):
    d = A.iloc[idx][[c for c in DESC if c in A]].copy()
    for c in d.columns:
        if str(d[c].dtype) == 'category':
            d[c] = d[c].astype(object).where(d[c].notna(), None)
    d['hour'] = A.hour.values[idx]; d['day'] = A.day.values[idx]; return d.reset_index(drop=True)

hv = desc(hold); hv['y'] = y[hold]; hv['p'] = P_OOF[hold]
for k in OOF: hv['p_' + k] = OOF[k][hold]
save_df(hv, 'holdout_preds')
tv = desc(np.arange(n, len(A))); tv['p'] = p_test
for k in PT: tv['p_' + k] = PT[k]
save_df(tv, 'test_preds')

imp = pd.Series(FINAL_LGB.booster_.feature_importance('gain'), index=COLS).sort_values(ascending=False)
imp.rename('gain').to_csv(f'{ART}/feature_importance.csv')
fm3 = FOLD_MODELS['lgb'][-1]                                  # trained on first 80% only -> honest explanations for holdout
ch = fm3.predict(XL.iloc[hold], pred_contrib=True)
top = list(pd.Series(np.abs(ch[:, :-1]).mean(0), index=COLS).sort_values(ascending=False).index[:25])
def contrib_df(model, idx):
    c = model.predict(XL.iloc[idx], pred_contrib=True); out = pd.DataFrame({'bias': c[:, -1]})
    for f in top: out['c__' + f] = c[:, COLS.index(f)]; out['v__' + f] = XL.iloc[idx][f].astype(str).values if f in CATS else XL.iloc[idx][f].values
    return out
save_df(contrib_df(fm3, hold), 'shap_holdout'); save_df(contrib_df(FINAL_LGB, np.arange(n, len(A))), 'shap_test')

wk = (A.day.values[hold] // 7).astype(int); wrows = []
for w in np.unique(wk):
    m_ = wk == w
    if yh[m_].sum() > 0 and (yh[m_] == 0).sum() > 0: wrows.append(dict(week=int(w), n=int(m_.sum()), frauds=int(yh[m_].sum()), **met(yh[m_], ph[m_])))
pd.DataFrame(wrows).to_csv(f'{ART}/weekly_metrics.csv', index=False)
save_df(XL.iloc[n:].reset_index(drop=True), 'X_test'); FINAL_LGB.booster_.save_model(f'{ART}/lgb_final.txt')
import platform, sklearn
def _ver(mod):
    try: return __import__(mod).__version__
    except Exception: return 'not installed'
VERSIONS = dict(python=platform.python_version(), numpy=np.__version__, pandas=pd.__version__,
                sklearn=sklearn.__version__, lightgbm=lgb.__version__,
                xgboost=_ver('xgboost'), catboost=_ver('catboost'),
                pyarrow=_ver('pyarrow'), gpu=bool(GPU))
json.dump(dict(groups=list(GROUPS), n_features=len(COLS), features=COLS, strategy=STRATEGY, uid_smoothing=bool(USE_SMOOTH), smooth_a=SM_A,
               holdout=HOLD, threshold=THR, review_capacity=REVIEW_CAPACITY, review_cost=REVIEW_COST, ablation=abl, cv_log=LOG,
               train_rows=int(n), test_rows=int(len(ts)), fraud_rate=float(y.mean()), identity_coverage=ID_COV, n_raw=len(RAW),
               versions=VERSIONS, elapsed_s=round(time.time() - T0, 1)),
          open(f'{ART}/metrics.json', 'w'), default=lambda o: o.item() if hasattr(o, 'item') else str(o), indent=1)
tick('artifacts saved: ' + ', '.join(sorted(os.listdir(ART))))

# %% 10. self-contained proof file (real numbers from this run, no hand-editing)
import hashlib
sub_chk = pd.read_csv(f'{OUT}/submission.csv')
checks = {
    'submission_rows': len(sub_chk),
    'sample_rows': len(ss),
    'ids_match_sample_order': bool((sub_chk.TransactionID.values == ss.TransactionID.values).all()),
    'no_nan': bool(sub_chk.isFraud.notna().all()),
    'prob_range': [float(sub_chk.isFraud.min()), float(sub_chk.isFraud.max())],
    'sha256_submission': hashlib.sha256(open(f'{OUT}/submission.csv', 'rb').read()).hexdigest(),
}
abl_tbl = abl_df[['config', 'n_feat', 'best_iter', 'auroc', 'auprc']].to_string(index=False)
cost_tbl = cost_df.to_string(index=False)
wk_tbl = pd.DataFrame(wrows).to_string(index=False)
proof = f"""# PS3 run proof

Generated by `ps3_fraud_pipeline.py` at {pd.Timestamp.now():%Y-%m-%d %H:%M:%S}.
Every number below is printed by this run, not typed by hand.

## Environment
```
{json.dumps(VERSIONS, indent=1)}
data dir : {D}
train    : {n} rows
test     : {len(ts)} rows
fraud    : {y.mean():.4f}
elapsed  : {time.time()-T0:.0f}s
```

## Validation design
- Expanding time folds: {FOLDS}
- The last 20% of train time is a time-ordered holdout. It also drives early stopping, the
  feature-group ablation, the blend choice and the smoothing choice, so its scores are
  **upper-bound estimates**, not a sealed test.
- Feature encodings use train+test **features** only; `isFraud` is never used in them.
- Test-set performance is not measured in this notebook.

## Ablation (time holdout = last 20%)
{abl_tbl}

Chosen feature groups: `{GROUPS}` ({len(COLS)} features).

## Cross-validation log
```json
{json.dumps(LOG, indent=1)}
```

## Cost / alert threshold table
{cost_tbl}

## Weekly drift on the holdout
{wk_tbl}

## Time-ordered holdout (upper bound)
```
{HOLD}
```

## Submission checks
```json
{json.dumps(checks, indent=1)}
```

## Reproduce
```
pip install -r requirements.txt
DATA_DIR=PS3 OUT=out python ps3_fraud_pipeline.py
python validate.py
```
"""
open(f'{OUT}/PROOF.md', 'w').write(proof)
print('\nwrote', f'{OUT}/PROOF.md')
print('\nDONE | holdout', HOLD, '| strategy', STRATEGY, '| smoothing', USE_SMOOTH, '| submission:', f'{OUT}/submission.csv')
