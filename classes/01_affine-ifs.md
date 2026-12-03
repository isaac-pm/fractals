# 01 · Affine iterated function systems

**Status** — candidate · **Rigor** — exact · **Observable and boundary** — Chaos game, deterministic set iteration, similarity dust, planar gasket, Koch curve, digit carpets. These share one finite unconstrained alphabet of affine maps. Reserve canonical geometry here even when produced by a grammar or automaton.

## Governing rule

$$
K=\bigcup_{i=1}^{m}S_i(K),\qquad S_i(x)=A_ix+t_i.
$$

Rewritten from Hutchinson §§1,3–5. K is the invariant compact set, x a planar point, m the map count, A_i a real 2×2 matrix and t_i a translation. Positive draw probabilities affect the sampled measure.

**Published domain and degeneracies.** Strict contractions suffice for a unique compact attractor. For separated similarities with ratios r_i, the open set condition gives \(\sum_i r_i^D=1\). General self-affine maps need different dimension theory. Shared fixed points collapse the support.

## Sample, iterate and render

**Proposed parameter sampler.** Choose profile equally. Triangle uses maps toward (0,0),(1,0),(0.5,0.8660254) with common scale r uniform [.38,.5]. Dust uses four corners of unit square and independent scales [.28,.47] toward each corner. Carpet uses a 3×3 or 4×4 grid, remove 1–5 cells uniformly, retain ≥3 noncollinear cells. For genuinely anisotropic carpets choose (n,m)=(4,3) and select 6–10 cells across ≥2 rows and columns, each map (x+i)/n,(y+j)/m with digit indices starting at zero. Optional deterministic Koch fixture: in the complex plane use successive edge vertices 0, 1/3, 1/2+i√3/6, 2/3, 1. Each segment from a to b gives the similarity S(z)=a+(b−a)z. Apply all four to the unit segment recursively to depth 5; the limit dimension is log(4)/log(3). This is an equivalent-coordinate construction, not a new label.

Start x=(0,0). For 16 independent chains discard 64 iterations. In each chain repeat 65536 times: choose a retained map uniformly, replace x by its image, increment the corresponding pixel. Rasterize the occupied support. For the gasket fixture set r=.5 exactly; use the same viewport for alternate renderers.

```text
maps = sample_contracting_maps(profile, seed)
for chain in 1..16: x = (0,0)
repeat 64 + 65536: x = choose(maps)(x)
after burn: increment occupancy[pixel(x)]
return occupancy > 0
```

[Shared pixel, seeding and normalization conventions](../coding-agent/rendering_conventions.md)

## Acceptance tests

All numeric acceptance cutoffs below are **proposed**. Compute on the native observable or final render as indicated.

Support gate S; require ≥3 occupied quadrants of the fitted box, and box slope 0.8–1.98. For the gasket reference alone compare slope to log(3)/log(2) within .18. At fourfold hit budget require aligned support IoU ≥.92 with the baseline.

**S** — Binary support on the final N×N canvas: occupancy 0.005–0.90, larger bounding-box side ≥0.45N and smaller ≥0.12N. Threshold binary antialias coverage at 0.5; connectivity on the native mask.

## Scaling and computational cost

Exact for similarity profiles; the square-cell dimension is log(k)/log(n) for k retained cells of an n×n grid with disjoint interiors. The rectangular-grid profile is self-affine; McMullen §1 proves its dimension. The raster has a finite scaling interval.

O(H) map evaluations for H hits, O(N²) histogram memory. Batch chains on GPU and reduce tiled histograms. Independent chains sample the same parent geometry.

## Within-class variation and capacity

Locations of holes, row population, contractions and topology supply variation. Similarity transforms preserve dimension. Use matched rotations; avoid crops that remove all macro-scale holes. Estimate 50–500 distinct parents at 256 px: 3×3 masks alone give far fewer after dihedral identification, whereas irregular 4×4 masks provide thousands of candidates.

Capacity is an unmeasured planning estimate at 256 px. Count independent parents after the duplicate protocol. Presets, equivalent programs and views of one parent share a split.

## Evidence and implementations

[Hutchinson1981_SelfSimilarity](../literature/affine-ifs/Hutchinson1981_SelfSimilarity.md), [McMullen1984_Carpets](../literature/affine-ifs/McMullen1984_Carpets.md), [Wolfram1983_CellularAutomata](../literature/affine-ifs/Wolfram1983_CellularAutomata.md), [Kataoka2020_FractalDB](../literature/affine-ifs/Kataoka2020_FractalDB.md), [Anderson2022_FractalPretraining](../literature/affine-ifs/Anderson2022_FractalPretraining.md), [Peitgen2004_ChaosFractals](../literature/affine-ifs/Peitgen2004_ChaosFractals.md), [Anderson2022_FractalCode](../literature/affine-ifs/Anderson2022_FractalCode.md)

Official PyTorch IFS sampler and pre-training implementation. MIT license. [Anderson2022_FractalCode](../literature/affine-ifs/Anderson2022_FractalCode.md).

**Claim provenance.** Source-identified recurrences and primary observations are `verified-primary`; review-sourced estimates are `secondary-only`. The corpus sampler, thresholds, implementation specialization, cost, capacity and label ownership are `inference`. The rigor tag describes the mathematical target or the stated screening tier; the properties paragraph limits its scope.
