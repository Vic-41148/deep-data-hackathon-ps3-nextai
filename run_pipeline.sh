#!/usr/bin/env bash
# Reproducible end-to-end run of the PS3 fraud pipeline.
# Usage: ./run_pipeline.sh            (full run)
#        FAST=1 ./run_pipeline.sh     (smoke test)
# Requires: data/PS3/*.csv (see README "Data"), deps from requirements.txt.
set -uo pipefail
cd "$(dirname "$0")"

PY="${PYTHON:-python3}"
export DATA_DIR="${DATA_DIR:-$PWD/data/PS3}"
export OUT="${OUT:-$PWD/out}"
export PYTHONHASHSEED=42
mkdir -p "$OUT"

echo "=== environment ==="
date -Is
"$PY" -V
"$PY" - <<'PY'
import platform, numpy, pandas, sklearn, lightgbm, pyarrow
print('platform   ', platform.platform())
print('numpy      ', numpy.__version__)
print('pandas     ', pandas.__version__)
print('scikit-learn', sklearn.__version__)
print('lightgbm   ', lightgbm.__version__)
print('pyarrow    ', pyarrow.__version__)
PY

echo "=== pipeline ==="
"$PY" -u src/ps3_fraud_pipeline.py
RC=$?

echo "=== validate ==="
"$PY" src/validate.py
VRC=$?

echo "=== exit code: $RC (validate: $VRC) ==="
date -Is
[ "$RC" -eq 0 ] && [ "$VRC" -eq 0 ]
