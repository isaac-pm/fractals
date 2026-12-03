# fractalgen final corpus (`runs/final`)

A synthetic image corpus in which each label names the **mechanism** that generated
a fractal: iterated maps, percolation, growth processes, random walks, and so on. It is
meant for formula-driven pre-training and for probing whether models can tell
generating mechanisms apart.

| | |
|---|---|
| Images | **21,234** PNGs, 256 × 256, 8-bit grayscale |
| Labels | **21** mechanism labels from 22 generator classes (07 and 15 share one label) |
| Parents | 512 requested per class; each parent gives 2 views (symmetry transforms) |
| Splits | train 17,236 · val 1,959 · test 2,039 (80/10/10 by split group, no leakage) |
| Generated | 2026-11-30 on Kabré (CeNAT): master seed 0, thresholds `thr-0d9e0deb3814`, package 0.1.0 (commit `1a92777`) |

## Quick start

```python
import pandas as pd
from PIL import Image

m = pd.read_csv("manifest.csv")
train = m[m.split == "train"]
img = Image.open(train.image_path.iloc[0])   # paths are relative to this folder
y = train.label.iloc[0]
```

Train on `label`. **Never split by image.** Use the `split` column, which assigns whole
split groups, so both views of a parent and its near-duplicates always land in the same split.

## Layout

```
manifest.csv               one row per image (all classes)        ← start here
images/<slug>/<parent_id>_vNN.png
manifests/<slug>.csv       the same rows, one file per class
reports/<slug>.json        per-class run report (rejections, dedup, framing, timing)
reports/<slug>_dedup_pairs.json   near-duplicate pairs that were verified
rejections/<slug>.csv      every rejected attempt, with params and reason codes
contact_sheets/<slug>.png  32 parents per class at native resolution: look here first
summary.md                 one-line-per-class table of the run
hpc_logs/                  Slurm logs of the Kabré jobs
```

## Classes

| id | label | images | what it is |
|---:|---|---:|---|
| 1 | affine-ifs | 904 | affine iterated function systems (carpets, gaskets, dusts), chaos game |
| 2 | recursive-percolation | 1024 | Mandelbrot fractal percolation |
| 3 | weierstrass-graph | 1020 | graphs of Weierstrass–Takagi functions |
| 4 | brownian-trace | 1024 | planar Brownian path |
| 5 | multiplicative-cascade | 1024 | multiplicative cascade measure (grayscale field) |
| 6 | directed-drainage | 1023 | Scheidegger directed river network |
| 7 | percolation-cluster-mass | 1024 | largest cluster of critical site percolation |
| 8 | quadratic-escape | 986 | Julia / Mandelbrot escape boundaries (GPU) |
| 9 | newton-basins | 1024 | boundaries of Newton-method basins (GPU) |
| 10 | branching-grammar | 1022 | L-system branching trees |
| 11 | henon-map | 1024 | Hénon attractor orbits |
| 13 | graph-directed-ifs | 38 | two-state graph-directed IFS (**only 19 parents**) |
| 14 | apollonian-packing | 1022 | Apollonian circle packings |
| 15 | percolation-cluster-mass | 1024 | invasion percolation (pooled with 07) |
| 16 | ballistic-interface | 1024 | ballistic deposition height profile |
| 17 | fractional-brownian-field | 1024 | fBm height field (grayscale) |
| 18 | critical-ising | 1024 | largest spin cluster of the Ising model at T_c |
| 19 | loewner-trace | 1024 | SLE (Loewner) traces |
| 20 | laplacian-growth | 1024 | DLA and dielectric-breakdown aggregates |
| 21 | levy-flight | 1024 | Lévy-flight endpoint clouds |
| 22 | optimal-drainage | 1024 | optimal channel networks |
| 29 | additive-cellular-automata | 883 | Rule-150 spacetime windows |

Class 12 and 23–28 are provisional or controls and were not generated. Classes are
specified in `../../../classes/NN_*.md`.

**Pixel convention.** Supports and curves are binary, with 0 as background and 255 as
foreground. Fields (05, 17) and antialiased curves use the full grey range. See
`observable` for what each image shows: `support:*`, `curve:*` or `field:*`.

## Manifest columns

| column | meaning |
|---|---|
| `image_path` | relative path of the PNG |
| `label`, `label_status` | training label; all are `candidate` (not yet validated) |
| `class_id`, `generator_id`, `family` | generator class; `family` keeps 07 and 15 apart under their pooled label |
| `split`, `split_group` | train/val/test, and the group it was assigned with |
| `parent_id`, `parent_index`, `view_index` | one parent = one simulated object; views are transforms of it |
| `augmentation` | the view's symmetry op (id, r90, fh, tr, …), limited to the transforms the class allows |
| `stratum`, `params_json` | coarse parameter stratum and the exact parameters |
| `observable`, `viewport_json` | what is rendered and the framing window |
| `dedup_status` | `unique` or `near-dup-group` (1,534 images, merged into one split group) |
| `degeneracy_flags` | e.g. `nearly_empty`; flagged views are **kept**, so filter if needed |
| `acceptance_json` | gate measurements (support size, box-count slope, …) |
| `parent_seed`, `view_seed`, `master_seed`, `rng_json`, `seed_scheme` | reproducibility: any image can be regenerated from these |
| `parent_hash`, `image_hash` | SHA-256 of the parent and of the image |
| `generator_version`, `package_version`, `threshold_version` | code and threshold versions |

## Caveats before you train

Details and options are in `../../ISSUES.md`.

- **Class imbalance:** class 13 has only 38 images; 01 and 29 have fewer than 1024 because of exact duplicates.
- **Low variety:** 11 (Hénon, 280 distinct parents), 14 (Apollonian, 321) and 10 (446) have many near-duplicates.
- **Shortcut cues:** empty-margin area ranges from 0 (full-field textures) to 0.8 (small centred objects), and grayscale fields differ from binary supports. A trivial global-statistics classifier likely beats chance; see the S‑1 baseline in ISSUES.md.
- **Sparse frames:** 104 class-21 views are flagged `nearly_empty`.
- **Rejection bias:** 08, 15 and 20 reject more than 50 % of attempts, so their accepted parameters are biased (20-3, 15-2, 08-1).
- **GPU classes:** 08 and 09 were rendered with CuPy and are bit-reproducible only on the same backend.

## Regenerating

```bash
cd generator && .venv/bin/python -m fractalgen.cli generate --classes all \
    --parents 512 --views 2 --master-seed 0 --out runs/final
```

Kabré job scripts are in `generator/hpc/` (`submit_final.sh`). Class 20 alone takes
about 5.6 h on 36 cores, and everything else takes minutes.
