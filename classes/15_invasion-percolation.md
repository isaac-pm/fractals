# 15 · Invasion percolation

**Status** — candidate · **Rigor** — statistical · **Observable and boundary** — Quenched extremal invasion, trapping and nontrapping variants. An advancing front selects the easiest accessible site. Marginal statistics can overlap critical percolation even though the coupling to disorder differs.

## Governing rule

$$
v_{n+1}=\arg\min_{v\in\partial C_n}u_v,\qquad C_{n+1}=C_n\cup\{v_{n+1}\}.
$$

Site version rewritten from Wilkinson–Willemsen §§1–2. C_n is the invaded connected set, ∂ its external four-neighbor site frontier (all uninvaded neighbor sites for the nontrapping version); u_v fixed independent uniform thresholds.

**Published domain and degeneracies.** Independent continuous thresholds eliminate ties almost surely; monotone transforms leave ordering unchanged. Trapping excludes disconnected pockets of defending fluid. Critical occupation probability is not an input knob here.

## Sample, iterate and render

**Proposed parameter sampler.** Uniform thresholds [0,1), seed center of 256 square; choose target radius uniformly 75–110 lattice units. Canonical sampler uses nontrapping; trapping is an explicit optional stratum.

Insert distinct uninvaded neighbors in a min-heap keyed by threshold then site index. Repeatedly pop the lowest valid site, invade it and enqueue new neighbors. Stop on first target radius. For trapping, flood-fill uninvaded sites connected to outer boundary before each choice. Binary occupied mass; preserve invaded ranks for audit.

```text
cluster = {center}; heap = new_neighbors(center)
until target_radius: v = pop_lowest_valid(heap); add v to cluster; push unseen neighbors
return mask(cluster)
```

[Shared pixel, seeding and normalization conventions](../coding-agent/rendering_conventions.md)

## Acceptance tests

All numeric acceptance cutoffs below are **proposed**. Compute on the native observable or final render as indicated.

Support gate S; exactly one connected component, ≥300 sites, frontier-minimum replay succeeds at 64 sampled steps. Record trapped fraction or zero if disabled. Demand matched-crop descriptor comparison against ordinary critical clusters.

**S** — Binary support on the final N×N canvas: occupancy 0.005–0.90, larger bounding-box side ≥0.45N and smaller ≥0.12N. Threshold binary antialias coverage at 0.5; connectivity on the native mask.

## Scaling and computational cost

Primary simulations distinguish trapped and freely draining configurations; universality comparisons depend on observable and trapping. No uniform exponent across both is assigned here.

Nontrapping O(K log K) for K sites; trap check can cost O(KN²). Serial decisions make CPU heap and batch-level GPU parallelism attractive.

## Within-class variation and capacity

Independent threshold landscapes supply new parents. Rotate or reflect entire lattice together with seed. Do not treat monotonic rescaling of thresholds as diversity. Estimate 1,000–10,000 parents if large-scale front topology survives matched framing.

Capacity is an unmeasured planning estimate at 256 px. Count independent parents after the duplicate protocol. Presets, equivalent programs and views of one parent share a split.

## Evidence and implementations

[Wilkinson1983_Invasion](../literature/invasion-percolation/Wilkinson1983_Invasion.md), [Saberi2015_PercolationReview](../literature/critical-percolation/Saberi2015_PercolationReview.md), [OpenPNM2026_Invasion](../literature/invasion-percolation/OpenPNM2026_Invasion.md)

Pore-network invasion implementation; project identifies MIT license. [OpenPNM2026_Invasion](../literature/invasion-percolation/OpenPNM2026_Invasion.md).

**Claim provenance.** Source-identified recurrences and primary observations are `verified-primary`; review-sourced estimates are `secondary-only`. The corpus sampler, thresholds, implementation specialization, cost, capacity and label ownership are `inference`. The rigor tag describes the mathematical target or the stated screening tier; the properties paragraph limits its scope.

**Pilot decision.** Keep the generator ID. In the matched mass-mask training manifest, pool static and invasion percolation under one observational label pending independent replication at other sizes. [Measured pair comparison](../analysis/distinguishability.md)
