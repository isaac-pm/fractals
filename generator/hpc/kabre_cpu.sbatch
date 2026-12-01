#!/bin/bash
#SBATCH --job-name=fractals_cpu
#SBATCH --partition=dribe
#SBATCH --cpus-per-task=18
#SBATCH --mem=64G
#SBATCH --time=08:00:00
#SBATCH --array=0-18%6
#SBATCH --output=<WORKDIR>/logs/%x-%A_%a.out
source <WORKDIR>/generator/hpc/common.sh
# CPU classes except 20 (own job, kabre_c20.sbatch), slower ones first.
CLASSES=(22 1 18 11 6 3 4 7 10 13 14 15 16 17 19 21 29 2 5)
C=${CLASSES[$SLURM_ARRAY_TASK_ID]}
echo "class=$C parents=$PARENTS views=$VIEWS seed=$SEED out=$OUT"
"$PY" -m fractalgen.cli generate --classes "$C" --parents "$PARENTS" --views "$VIEWS" \
    --master-seed "$SEED" --out "$OUT" --workers "$SLURM_CPUS_PER_TASK"
