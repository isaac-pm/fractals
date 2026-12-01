#!/bin/bash
#SBATCH --job-name=fractals_c20
#SBATCH --partition=dribe
#SBATCH --cpus-per-task=36
#SBATCH --mem=96G
#SBATCH --time=08:00:00
#SBATCH --output=<WORKDIR>/logs/%x-%j.out
# Class 20 (DLA + DBM): ~9 CPU-min per parent in the test job, 88% attempt rejection.
source <WORKDIR>/generator/hpc/common.sh
"$PY" -m fractalgen.cli generate --classes 20 --parents "$PARENTS" --views "$VIEWS" \
    --master-seed "$SEED" --out "$OUT" --workers "$SLURM_CPUS_PER_TASK"
