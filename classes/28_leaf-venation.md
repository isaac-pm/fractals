# 28 · Space-colonization leaf venation

**Status** — control · **Rigor** — limited-scale · **Observable and boundary** — Open venation via competition for auxin sources. Nearest-source attraction can create tree-like patterns without a rewriting grammar; dynamical space competition supplies a distinct mechanism.

## Governing rule

$$
d_v=\sum_{s\in S(v)}\frac{s-v}{\|s-v\|},\qquad v'=v+\ell\,d_v/\|d_v\| .
$$

Runions et al. §3, open-pattern rule rewritten. S(v) is the set of sources for which vein node v is nearest, s their positions, ℓ segment length; v′ proposed new node. Skip vanishing vectors.

**Published domain and degeneracies.** Source distinguishes open and closed venation, growth and source-birth schedules. Fixed-blade, pregenerated sources here form a simplified open-pattern experiment. Zero kill radius or persistent source starvation can stall.

## Sample, iterate and render

**Proposed parameter sampler.** Static unit disk; root at (0,−.95). Uniformly scatter 800–2500 attraction points (radius sqrt(U), angle 2πV), step ℓ uniform [.012,.025], kill radius 1.8ℓ–2.8ℓ. No influence cutoff; all surviving sources choose their nearest node.

Assign sources to nearest node; compute new positions simultaneously, add one edge per nonzero d_v; remove sources closer than kill radius to any vein, including new nodes. Stop when empty, no progress or 400 steps. Draw centerlines with fixed width.

```text
nodes=[root]
while sources remain and iterations<400: assign sources to nearest node; append one child per nonzero normalized direction sum; remove sources within kill radius of a vein
return stroke(parent_child_edges)
```

[Shared pixel, seeding and normalization conventions](../coding-agent/rendering_conventions.md)

## Acceptance tests

All numeric acceptance cutoffs below are **proposed**. Compute on the native observable or final render as indicated.

Curve gate C; remove ≥90% of sources, ≥15 junctions, connected and E=V−1 in the construction graph. Check no branch repeats its parent position. Apply L to the silhouette before promoting to a fractal label.

**C** — Curve mask: coverage 0.002–0.48, larger span ≥0.45N, smaller ≥0.12N unless the spec overrides it. Keep 4/8 adjacency explicit.

**L** — Finite-scale screen on named binary support or feature boundaries: use box sizes 2,4,8,16,32 final pixels, fit log mean occupied boxes vs log reciprocal side over ≥4 consecutive sizes with slope in (1.02,1.98), R²≥.95 and first/last local slopes differing by ≤.4. Log chosen interval in pixels and units. Recheck at 512; this gate can accept smooth textures and reject real fractals. For fields use the named variogram/PSD test instead.

## Scaling and computational cost

Primary source demonstrates branching and reticulation, with separate algorithms. A noninteger dimension of this simplified planar output has not been verified; tree topology alone is insufficient.

Brute force O(sum_t S_t V_t); k-d tree or Voronoi updates accelerate nearest-node assignment. Source assignments are parallel.

## Within-class variation and capacity

Attraction point arrangement and kill distance govern vein hierarchy. Rotate blade, root and sources together. Estimate 100–1,000 unique parent trees; compare to bracketed plants and drainage after matching outline, orientation and linewidth.

Capacity is an unmeasured planning estimate at 256 px. Count independent parents after the duplicate protocol. Presets, equivalent programs and views of one parent share a split.

## Evidence and implementations

[Runions2005_LeafVenation](../literature/leaf-venation/Runions2005_LeafVenation.md), [Prusinkiewicz1990_AlgorithmicBeauty](../literature/branching-grammar/Prusinkiewicz1990_AlgorithmicBeauty.md)

No separately licensed full reference implementation verified for this profile. Use the recurrence and numeric fixtures below as a clean implementation specification.

**Claim provenance.** Source-identified recurrences and primary observations are `verified-primary`; review-sourced estimates are `secondary-only`. The corpus sampler, thresholds, implementation specialization, cost, capacity and label ownership are `inference`. The rigor tag describes the mathematical target or the stated screening tier; the properties paragraph limits its scope.
