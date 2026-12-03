# fractalgen

Builds a mechanism-level synthetic fractal corpus from the specs in `../classes/`
and `../catalogue/catalogue.yaml`, which it reads but never changes. Spec problems
and the decisions taken on them are in [ISSUES.md](ISSUES.md).

```bash
uv venv .venv && uv pip install --python .venv/bin/python -e '.[test]'   # add ,gpu for CuPy
.venv/bin/python -m fractalgen.cli list
.venv/bin/python -m fractalgen.cli generate --classes 29,2,5 --parents 512 --views 2 --out runs/phase1
.venv/bin/python -m pytest -q
.venv/bin/python -m fractalgen.analysis.shortcut runs/final   # global-statistics baseline (Phase 3)
```

Flags: `--include-provisional`, `--include-controls` (controls are never given a
production label), `--separate-percolation` (07 and 15 get their own labels; the
default pools them as `percolation-cluster-mass`), and `--thresholds overrides.yaml`.
Every cutoff lives in `fractalgen/config/thresholds.yaml` and is marked *proposed*.

## Pipeline

`sample stratum → sample params → simulate → render → validate (≤100 attempts) →
degeneracy audit → parent dedup and split groups → views (allowed symmetries,
revalidated) → atomic PNG + CSV writes`

| Output | Contents |
|---|---|
| `images/<slug>/<parent_id>_vNN.png` | 8-bit lossless PNG |
| `manifest.csv`, `manifests/<slug>.csv` | one row per image: labels (production / provisional / control in separate columns), lineage seeds, params, viewport, hashes, split, acceptance diagnostics |
| `rejections/<slug>.csv` | every failed attempt, with params and reason codes |
| `reports/<slug>.json`, `summary.md` | rejection rates (overall and per stratum), exhausted strata, dedup, degeneracy flags, two-resolution consistency |
| `contact_sheets/<slug>.png` | 32 parents at native resolution |

## Layout

`seeds.py` (SHA-256 lineage) · `catalogue.py` (label policy) · `gates.py` (S/C/H/F/L
plus the audit) · `measures.py` (box counts, pHash, SSIM, …) · `raster.py` ·
`dedup.py` · `pipeline.py` · `draw.py` (strokes, density, boundaries) · `kernels.py`
(numba loops: chaos game, BD, invasion, DLA, Wolff, OCN, CG) · `backend.py` (CuPy/NumPy
for 08, 09) · `consistency.py` · `analysis/` (framing audit, shortcut baseline) ·
`classes/cNN_*.py` (one generator per class).

Implemented: all 22 candidate classes — 01 affine IFS, 02 recursive percolation,
03 Weierstrass, 04 Brownian trace, 05 multiplicative cascade, 06 directed drainage,
07 critical percolation, 08 quadratic escape (GPU), 09 Newton basins (GPU),
10 branching grammar, 11 Hénon, 13 graph-directed IFS, 14 Apollonian, 15 invasion
percolation, 16 ballistic deposition, 17 fBm field, 18 critical Ising, 19 SLE,
20 Laplacian growth (DLA + DBM), 21 Lévy flight, 22 OCN, 29 additive CA.
Provisional classes and controls are not implemented yet (flags exist).

GPU classes run in ≤2 spawned workers; `FRACTALGEN_GPU=0` forces NumPy. Long runs:
classes write their outputs only when complete, so stop a run between classes
(or rerun the unfinished classes — output is deterministic).

## Final campaign on Kabré (CeNAT)

`hpc/` holds the Slurm scripts used for `runs/final` (all 22 classes, 512 parents × 2
views, seed 0). `submit_final.sh` submits a 19-task CPU array on `dribe` (`kabre_cpu.sbatch`),
class 20 on a 36-core node (`kabre_c20.sbatch`, 5.6 h), 08/09 on an L40S (`kabre_gpu.sbatch`)
and a dependent merge of `manifest.csv` and `summary.md` (`kabre_merge.sbatch`).
`kabre_test.sbatch` is the smoke test (pytest plus 8 parents of 6 classes). Scripts use paths
relative to the checkout. Submit from `generator/hpc/` (`./submit_final.sh`); logs go to `hpc/logs/`.
