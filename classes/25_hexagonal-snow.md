# 25 · Hexagonal snow-crystal growth

**Status** — provisional · **Rigor** — limited-scale · **Observable and boundary** — Reiter snow automaton. Six-neighbor mass transport and a freezing threshold create striking plates or dendrites. Similarity to DLA is tested on the branching subset.

## Governing rule

$$
s'=(1-\alpha/2)u+\frac{\alpha}{12}\sum_{j\sim i}u_j+v+\gamma\,\mathbf1_R .
$$

Rewritten from Reiter §§2–3, at site i use u_i=s_i outside receptive set R and zero inside, v_i=s_i−u_i. R contains ice (s≥1) and its six immediate neighbors. α diffusion setting, γ added mass, β background. s′ is next mass.

**Published domain and degeneracies.** The standard averaging rule uses α=1; 0≤α≤2 yields nonnegative stencil weights. β<1 initially avoids freezing the domain. The paper explores diffusion sensitivity at β=.4, γ=.0001. Plates are common.

## Sample, iterate and render

**Proposed parameter sampler.** Pick β uniform [.35,.65], log-uniform γ in [.0001,.01], α=1. Hex lattice with central ice seed=1; pin sites beyond Euclidean radius 120 to β. Target radius uniform 55–95 lattice units.

Classify R from old complete state; split u,v; apply the displayed update synchronously. Stop at target radius or 50000 steps (reject timeout). Project hex centers (q+r/2,sqrt(3)r/2) for axial q,r and rasterize frozen cells only.

```text
s = beta except central site 1
while radius < target: R = dilate_hex(s>=1); u = where(R,0,s); v=s-u
s = (1-alpha/2)*u + alpha/12*sum_hex_neighbors(u) + v + gamma*R
pin outer boundary
return raster_hexagons(s>=1)
```

[Shared pixel, seeding and normalization conventions](../coding-agent/rendering_conventions.md)

## Acceptance tests

All numeric acceptance cutoffs below are **proposed**. Compute on the native observable or final render as indicated.

Support gate S and L; all ice connected on six-neighbor graph, convex-hull solidity .10–.78 to exclude plates; rotational mask IoU at 60°≥.75 with aliasing tolerance. Record acceptance by β,γ.

**S** — Binary support on the final N×N canvas: occupancy 0.005–0.90, larger bounding-box side ≥0.45N and smaller ≥0.12N. Threshold binary antialias coverage at 0.5; connectivity on the native mask.

**L** — Finite-scale screen on named binary support or feature boundaries: use box sizes 2,4,8,16,32 final pixels, fit log mean occupied boxes vs log reciprocal side over ≥4 consecutive sizes with slope in (1.02,1.98), R²≥.95 and first/last local slopes differing by ≤.4. Log chosen interval in pixels and units. Recheck at 512; this gate can accept smooth textures and reject real fractals. For fields use the named variogram/PSD test instead.

## Scaling and computational cost

Reiter gives morphological classes and strong parameter sensitivity. No verified universal dimension or numeric scaling interval for the silhouettes. A six-point shape can be smooth.

O(TV) synchronous six-neighbor stencil, two arrays. GPU efficient, fixed outer boundary every step.

## Within-class variation and capacity

Background and accretion change side branches. Sixfold symmetry makes many rotations redundant. Estimate 20–150 parents within the dendritic subset, conditional on occupancy and scale gates.

Capacity is an unmeasured planning estimate at 256 px. Count independent parents after the duplicate protocol. Presets, equivalent programs and views of one parent share a split.

## Evidence and implementations

[Reiter2005_SnowCrystal](../literature/hexagonal-snow/Reiter2005_SnowCrystal.md), [Reiter2005_SnowflakeSoftware](../literature/hexagonal-snow/Reiter2005_SnowflakeSoftware.md), [Meakin1991_FractalAggregates](../literature/ballistic-interface/Meakin1991_FractalAggregates.md)

Examples of growth under the hexagonal model. [Reiter2005_SnowflakeSoftware](../literature/hexagonal-snow/Reiter2005_SnowflakeSoftware.md).

**Claim provenance.** Source-identified recurrences and primary observations are `verified-primary`; review-sourced estimates are `secondary-only`. The corpus sampler, thresholds, implementation specialization, cost, capacity and label ownership are `inference`. The rigor tag describes the mathematical target or the stated screening tier; the properties paragraph limits its scope.
