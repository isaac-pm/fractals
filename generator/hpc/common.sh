# Sourced by the Kabré batch scripts.
if ! type module >/dev/null 2>&1 && [ -r /opt/Modules/3.2.10/init/sh ]; then . /opt/Modules/3.2.10/init/sh; fi
set -euo pipefail
GEN=<WORKDIR>/generator
cd "$GEN"
PY="$GEN/.venv/bin/python"
export NUMBA_CACHE_DIR=<WORKDIR>/.numba-cache
export OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 NUMBA_NUM_THREADS=1
export PYTHONUNBUFFERED=1
# Production settings for the final campaign
PARENTS=${PARENTS:-512}; VIEWS=${VIEWS:-2}; SEED=${SEED:-0}; OUT=${OUT:-runs/final}
echo "host=$(hostname) job=${SLURM_JOB_ID:-} task=${SLURM_ARRAY_TASK_ID:-} cpus=${SLURM_CPUS_PER_TASK:-} git=$(git -C .. rev-parse --short HEAD 2>/dev/null || echo ?)"
