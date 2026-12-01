#!/bin/bash
#SBATCH --job-name=fractals_merge
#SBATCH --partition=dribe-debug
#SBATCH --cpus-per-task=1
#SBATCH --mem=8G
#SBATCH --time=00:20:00
#SBATCH --output=<WORKDIR>/logs/%x-%j.out
source <WORKDIR>/generator/hpc/common.sh
"$PY" -c "
from pathlib import Path; from fractalgen.pipeline import merge_manifests, write_summary
o=Path('$OUT'); merge_manifests(o); write_summary(o)"
ls "$OUT/reports" | grep -vc dedup_pairs
cat "$OUT/summary.md"
