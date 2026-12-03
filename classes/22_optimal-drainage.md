# 22 · Optimal channel networks

**Status** — candidate · **Rigor** — statistical · **Observable and boundary** — OCN drainage trees. Downhill rewiring lowers network-wide energy; the directed Scheidegger model chooses successors independently. Compare after aligning outlet and channel-area threshold.

## Governing rule

$$
H=\sum_{i} A_i^\gamma .
$$

Carraro et al., Eq. (1), equal-length links. A_i is contributing area in cells, γ the concavity exponent and i a nonoutlet site. All implemented links have unit length.

**Published domain and degeneracies.** The usual concave regime is 0<γ<1, often γ=.5. Local optimization may lead to different feasible local minima. A random spanning tree is an initialization, not an optimized member.

## Sample, iterate and render

**Proposed parameter sampler.** On a 96×96 square choose one outlet at middle of bottom edge, four neighbors, unit l_i. Start with a rooted spanning tree: each site chooses uniformly a neighbor with strictly smaller Manhattan distance to outlet. Set γ uniform [.4,.6].

Compute A bottom-up, A_i=1+sum upstream areas. Choose nonoutlet i and adjacent j uniformly, reject old parent, self or descendant. Redirect i to j; recompute H and accept only strict decrease. After 5×area consecutive rejected proposals or 200×area proposals stop; reject at cap unless last 10×area proposals changed H by <0.1%. Render edges with A_i≥16 (vary 12–32) at fixed aspect.

```text
f = random_manhattan_descent_tree(outlet)
while within convergence budget: propose neighbor for one nonoutlet tail; reject cycles; accept iff recomputed sum(A^gamma) strictly falls
return draw_edges(A>=threshold)
```

[Shared pixel, seeding and normalization conventions](../coding-agent/rendering_conventions.md)

## Acceptance tests

All numeric acceptance cutoffs below are **proposed**. Compute on the native observable or final render as indicated.

Support gate S; every path reaches outlet, A_out=9216, final H<.99 initial H, ≥8 resolved confluences, and one connected channel tree. Track energy per unit area and convergence by seed.

**S** — Binary support on the final N×N canvas: occupancy 0.005–0.90, larger bounding-box side ≥0.45N and smaller ≥0.12N. Threshold binary antialias coverage at 0.5; connectivity on the native mask.

**H** — Raw hit histogram: ≥256 occupied bins, maximum bin <0.10 of total hits, and no cropping of >2% hits unless explicitly specified. Use positive support for geometric diagnostics.

## Scaling and computational cost

OCN literature reports scaling of network and basin statistics for feasible optima. Finite local minima depend on moves and starting tree; this sampler does not claim a global optimum or universal box dimension.

Simple reference O(V) per proposed move, O(V) storage. Incremental updates along affected ancestors reduce cost. Run independent networks in parallel.

## Within-class variation and capacity

Different initial trees, γ and accepted moves give distinct basin hierarchies. Change outlet only as a controlled stratum, reflections should move outlet consistently. Estimate 100–1,000 distinct networks after matching other drainage models; the outlet constraint removes some large-scale freedom.

Capacity is an unmeasured planning estimate at 256 px. Count independent parents after the duplicate protocol. Presets, equivalent programs and views of one parent share a split.

## Evidence and implementations

[Carraro2020_ChannelNetworks](../literature/directed-drainage/Carraro2020_ChannelNetworks.md), [Dodds2001_RiverGeometry](../literature/directed-drainage/Dodds2001_RiverGeometry.md), [Carraro2026_OCNet](../literature/optimal-drainage/Carraro2026_OCNet.md)

Code for generating and extracting channel networks. GPL-3. [Carraro2026_OCNet](../literature/optimal-drainage/Carraro2026_OCNet.md).

**Claim provenance.** Source-identified recurrences and primary observations are `verified-primary`; review-sourced estimates are `secondary-only`. The corpus sampler, thresholds, implementation specialization, cost, capacity and label ownership are `inference`. The rigor tag describes the mathematical target or the stated screening tier; the properties paragraph limits its scope.
