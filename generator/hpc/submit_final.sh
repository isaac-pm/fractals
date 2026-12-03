#!/bin/bash
# Run on the cluster login node: class-20 job + CPU array + GPU job + dependent merge.
# Logs go to generator/hpc/logs/.
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p logs
c20=$(sbatch --parsable kabre_c20.sbatch)
cpu=$(sbatch --parsable kabre_cpu.sbatch)
gpu=$(sbatch --parsable kabre_gpu.sbatch)
mrg=$(sbatch --parsable --dependency=afterany:${c20}:${cpu}:${gpu} kabre_merge.sbatch)
echo "c20=$c20 cpu=$cpu gpu=$gpu merge=$mrg"
