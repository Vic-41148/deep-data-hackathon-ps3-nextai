"""Post-run checks. Prints PASS/FAIL lines and exits non-zero on failure."""
import json, os, sys
import numpy as np, pandas as pd

OUT, ART = os.environ.get('OUT', 'out'), None
ART = f'{OUT}/artifacts'
fails = []
def check(name, cond, detail=''):
    print(f"{'PASS' if cond else 'FAIL'}  {name}" + (f"  |  {detail}" if detail else ''))
    if not cond: fails.append(name)

ss = pd.read_csv('PS3/sample_submission.csv')
sub = pd.read_csv(f'{OUT}/submission.csv')
check('submission exists', os.path.exists(f'{OUT}/submission.csv'))
check('row count == 20000', len(sub) == len(ss), f'{len(sub)} vs {len(ss)}')
check('columns == TransactionID,isFraud', list(sub.columns) == ['TransactionID', 'isFraud'], str(list(sub.columns)))
check('no NaN predictions', sub.isFraud.notna().all())
check('probabilities in [0,1]', bool(sub.isFraud.between(0, 1).all()))
check('IDs match sample exactly (set)', set(sub.TransactionID) == set(ss.TransactionID))
check('ID order matches sample', bool((sub.TransactionID.values == ss.TransactionID.values).all()))
check('predictions not constant', sub.isFraud.nunique() > 1000, f'unique={sub.isFraud.nunique()}')

m = json.load(open(f'{ART}/metrics.json'))
print('\nholdout:', m['holdout'])
check('holdout AUROC > 0.80', m['holdout']['auroc'] > 0.80, f"{m['holdout']['auroc']}")
check('holdout AUPRC > 3x base rate', m['holdout']['auprc'] > 3 * m['fraud_rate'],
      f"{m['holdout']['auprc']} vs base {m['fraud_rate']:.4f}")

for f in ['holdout_preds.parquet', 'test_preds.parquet', 'cost_curve.csv', 'weekly_metrics.csv',
          'feature_importance.csv', 'shap_holdout.parquet', 'shap_test.parquet', 'X_test.parquet', 'lgb_final.txt']:
    check(f'artifact {f}', os.path.exists(f'{ART}/{f}'))

head = pd.read_parquet(f'{ART}/holdout_preds.parquet')
HOLD_START = float(os.environ.get('HOLD_START', '0.80'))
exp_hold = m['train_rows'] - int(m['train_rows'] * HOLD_START)
check(f'holdout_preds rows == {exp_hold}', len(head) == exp_hold, str(len(head)))
tp = pd.read_parquet(f'{ART}/test_preds.parquet')
check('test_preds rows == 20000', len(tp) == 20000, str(len(tp)))

print(f"\n{'ALL CHECKS PASSED' if not fails else 'FAILURES: ' + ', '.join(fails)}")
sys.exit(0 if not fails else 1)
