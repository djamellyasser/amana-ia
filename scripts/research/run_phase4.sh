#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$ROOT"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONHASHSEED=42
export MPLCONFIGDIR="${MPLCONFIGDIR:-/tmp/amanai-phase4-mpl}" IPYTHONDIR="${IPYTHONDIR:-/tmp/amanai-phase4-ipython}"
mkdir -p results/phase4 models/phase4
python -c 'assert __debug__, "Run without -O"'
for module in preflight candidate_audit threshold_calibration financial.role_classifier select evaluate tasks diagnostics figures notebooks
do
    python -m "src.phase4.$module"
done
python -m src.phase4.check | tee results/phase4/test_summary.txt
python -m src.phase4.export
