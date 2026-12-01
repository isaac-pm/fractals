#!/bin/bash
#SBATCH --job-name=fractals_gpu
#SBATCH --partition=nukwa-l40s
#SBATCH --cpus-per-task=4
#SBATCH --mem=32G
#SBATCH --time=02:00:00
#SBATCH --output=<WORKDIR>/logs/%x-%j.out
source <WORKDIR>/generator/hpc/common.sh
"$PY" -c "from fractalgen import backend; b=backend.name(); print('backend', b); assert b.startswith('cupy')"
"$PY" -m fractalgen.cli generate --classes 8,9 --parents "$PARENTS" --views "$VIEWS" \
    --master-seed "$SEED" --out "$OUT" --workers 2
