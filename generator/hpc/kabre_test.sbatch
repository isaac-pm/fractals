#!/bin/bash
#SBATCH --job-name=fractals_test
#SBATCH --partition=nukwa-l40s
#SBATCH --cpus-per-task=20
#SBATCH --mem=64G
#SBATCH --time=01:00:00
# Submit from generator/hpc after "mkdir -p logs".
#SBATCH --output=logs/%x-%j.out
source "$SLURM_SUBMIT_DIR/common.sh"
nvidia-smi --query-gpu=name,driver_version,memory.total --format=csv
"$PY" -c "import cupy as cp; a=cp.arange(1000.0); print('cupy ok', float((a*a).sum()), cp.cuda.runtime.getDeviceProperties(0)['name'])"
"$PY" -c "from fractalgen import backend; print('backend', backend.name())"
"$PY" -m pytest -q -x 2>&1 | tail -15
time "$PY" -m fractalgen.cli generate --classes 1,8,9,20,21,22 --parents 8 --views 2 \
    --out runs/kabre_test --workers "$SLURM_CPUS_PER_TASK"
cat runs/kabre_test/summary.md
