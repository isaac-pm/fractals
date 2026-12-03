# Sourced by the batch scripts. Submit from this directory (submit_final.sh does
# that), so that $SLURM_SUBMIT_DIR is <repo>/generator/hpc. Paths are relative to
# the checkout; no user-specific locations are hard-coded.
if ! type module >/dev/null 2>&1 && [ -r /opt/Modules/3.2.10/init/sh ]; then . /opt/Modules/3.2.10/init/sh; fi
set -euo pipefail
GEN=${FRACTALGEN_DIR:-$(cd "${SLURM_SUBMIT_DIR:-$PWD}/.." && pwd)}
cd "$GEN"
PY="$GEN/.venv/bin/python"
export NUMBA_CACHE_DIR=${NUMBA_CACHE_DIR:-$GEN/.numba-cache}
export OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 NUMBA_NUM_THREADS=1
export PYTHONUNBUFFERED=1
# Production settings for the final campaign
PARENTS=${PARENTS:-512}; VIEWS=${VIEWS:-2}; SEED=${SEED:-0}; OUT=${OUT:-runs/final}
echo "job=${SLURM_JOB_ID:-} task=${SLURM_ARRAY_TASK_ID:-} cpus=${SLURM_CPUS_PER_TASK:-} git=$(git -C .. rev-parse --short HEAD 2>/dev/null || echo ?)"
