# Mechanism-level fractal corpus

A synthetic image dataset for **formula-driven vision pre-training**, where each label
names the *mechanism* that generated a fractal, not one parameter setting.
Iterated function systems, percolation, diffusion-limited growth, random walks, spin
models, river networks and escape-time maps each form one class. Seeds, parameters and
views supply the variety within a class.

The repository contains three things:

1. **The research base:** 29 class specifications with rules, samplers, validity gates and literature notes.
2. **`fractalgen`:** the generator that implements 22 of the specified classes, with validation, deduplication and leakage-free splits.
3. **The final corpus:** 21,234 images in 21 labels, generated on the Kabré HPC cluster.

![One training image per class](docs/overview.png)

## The dataset at a glance

| | |
|---|---|
| Images | 21,234 PNGs, 256 × 256, 8-bit grayscale |
| Labels | 21 mechanism labels from 22 generator classes (static and invasion percolation share a label) |
| Per class | 512 independent parents × 2 symmetry views, deduplicated |
| Splits | train 17,236 · val 1,959 · test 2,039, assigned per split group (no parent or near-duplicate leakage) |
| Metadata | seeds, exact parameters, gate measurements and hashes for every image, so any image can be regenerated |
| Location | [`generator/runs/final/`](generator/runs/final/), with its own [dataset guide](generator/runs/final/README.md) |

```python
import pandas as pd
from PIL import Image

root = "generator/runs/final/"
m = pd.read_csv(root + "manifest.csv")
train = m[m.split == "train"]
x = Image.open(root + train.image_path.iloc[0])
y = train.label.iloc[0]
```

Read the [caveats](generator/runs/final/README.md#caveats-before-you-train) before
training. Classes differ in size: graph-directed IFS has only 38 images. Some cues, such
as framing and grayscale versus binary, could act as label shortcuts.

## Repository map

| Path | What it holds |
|---|---|
| [`coding-agent/`](coding-agent/) | [Implementation brief](coding-agent/IMPLEMENTATION_BRIEF.md) (build order, sample lifecycle) and [rendering conventions](coding-agent/rendering_conventions.md). **Start here.** |
| [`classes/`](classes/) | One specification per mechanism (01–29): rule, notation, sampler, rendering, stopping, gates, cost, capacity |
| [`catalogue/`](catalogue/) | The same 29 records as machine-readable [YAML](catalogue/catalogue.yaml), plus the [taxonomy](catalogue/taxonomy.md) |
| [`analysis/`](analysis/) | [Class-count estimate](analysis/class_count_estimate.md), [equivalence map](analysis/equivalence_map.md), [distinguishability protocol](analysis/distinguishability.md), [validity filters](analysis/validity_filters.md), [prior datasets](analysis/prior_datasets.md) |
| [`literature/`](literature/) | A note for each of 87 sources, the [source index](literature/sources_index.md) and the [BibTeX](literature/bibliography.bib) |
| [`open_questions.md`](open_questions.md) | Open decisions, seed families that were investigated, evidence gaps |
| [`generator/`](generator/) | The `fractalgen` package, tests, [HPC scripts](generator/hpc/), the [issue log](generator/ISSUES.md) and the final corpus |

## Generating the corpus

```bash
cd generator
uv venv .venv && uv pip install --python .venv/bin/python -e '.[test]'   # add ,gpu for CuPy
.venv/bin/python -m pytest -q
.venv/bin/python -m fractalgen.cli list
.venv/bin/python -m fractalgen.cli generate --classes all --parents 512 --views 2 --out runs/final
```

Each class goes through the same pipeline:

```
sample stratum → sample params → simulate → render → validate (≤100 attempts)
  → degeneracy audit → dedup + split groups → symmetry views (revalidated) → PNG + CSV
```

Output is deterministic for a given master seed and backend. On a 36-core node every class
takes minutes, except Laplacian growth, which takes about 5.6 h. See the
[generator README](generator/README.md) and the [Slurm scripts](generator/hpc/).

## Research base coverage

| Coverage | Result |
|---|---:|
| Self-contained mechanism specifications / YAML records | 29 / 29 |
| Candidate training labels | 22 |
| Provisional mechanisms / diagnostic controls | 5 / 2 |
| Rigor tags across all records | 7 exact · 13 statistical · 9 limited-scale or screening-tier |
| Source notes / BibTeX entries | 87 / 87 |
| Supplementary code or software records | 18 |
| Prior datasets and method groups compared | 9 rows across 8 primary papers |

## Findings that shape the design

- **The label count is empirical.** The [count estimate](analysis/class_count_estimate.md) gives a conservative 18-label scenario, the 22-candidate set used here, and five provisional mechanisms. The [equivalence map](analysis/equivalence_map.md) separates exact support identities, scaling-limit relationships and suspected collisions.
- **Coverage can be a shortcut.** In a held-out pilot, static and invasion percolation clusters were separable with 90.6 % balanced accuracy. Fill fraction alone gave 82.8 %. After the fill was matched on a common observation disk, accuracy fell to 61.9 %, and to 49.1 % with fill alone. The two are therefore pooled under one label by default; `--separate-percolation` splits them. The full protocol is in [distinguishability.md](analysis/distinguishability.md).
- **Within-class capacity differs a lot.** Deterministic one-parameter attractors give few distinct whole images: Hénon has 280 distinct parents, the Apollonian packing 321, and the graph-directed IFS only 19. Stochastic processes give thousands.
- **Every threshold is a proposal.** The gate cutoffs, consistency checks and dedup criteria are all marked *proposed* in [`thresholds.yaml`](generator/fractalgen/config/thresholds.yaml). The [issue log](generator/ISSUES.md) records each spec ambiguity, what the code does about it, and the decisions still open.

## Status

- **Done:** the research base (29 specifications); generator Phases 1–2 (22 classes); the final corpus.
- **Open:** Phase 3, which covers the shortcut baseline, distinguishability probes and the Ising equilibration pilot. Decisions are pending on the items marked NEEDS-DECISION in [ISSUES.md](generator/ISSUES.md), such as the DBM stop radius (20-3) and the sparse Lévy frames (21-1). Provisional classes (12, 23–26) and controls (27, 28) are not implemented yet.

## Sources

Every cited work has a Markdown note in [`literature/`](literature/) with its access
location, and is in [`bibliography.bib`](literature/bibliography.bib). Source confidence is
tagged `verified-primary`, `secondary-only` or `inference`. **PDFs are not included in
this repository.** Get them from the URLs or DOIs in the notes and the BibTeX file.
