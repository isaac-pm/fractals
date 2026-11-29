# fractalgen

Builds a mechanism-level synthetic fractal corpus from the specs in `../classes/`
and `../catalogue/catalogue.yaml`, which it reads but never changes. Spec problems
and the decisions taken on them are in [ISSUES.md](ISSUES.md).

```bash
uv venv .venv && uv pip install --python .venv/bin/python -e '.[test]'
.venv/bin/python -m fractalgen.cli list
.venv/bin/python -m fractalgen.cli generate --classes 29,2,5 --parents 512 --views 2 --out runs/phase1
.venv/bin/python -m pytest -q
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
`dedup.py` · `pipeline.py` · `classes/cNN_*.py` (one generator per class).

Implemented so far: 29 additive CA, 02 recursive percolation, 05 multiplicative cascade.
