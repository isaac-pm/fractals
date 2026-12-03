# 02 · Recursive fractal percolation

**Status** — candidate · **Rigor** — statistical · **Observable and boundary** — Mandelbrot percolation, random recursive cutout. A cell makes fresh Bernoulli decisions at every node; a fixed carpet repeats a single digit mask everywhere.

## Governing rule

$$
C=\bigcap_{j\ge0}C_j,\qquad C_{j+1}=\bigcup_{Q\in C_j}\ \bigcup_{a:B_{Q,a}=1}Q_a .
$$

Rewritten from Falconer–Grimmett p. L491. In the recurrence C_j denotes the collection of retained level-j squares; in the intersection take their union. Q_a is one of M² equal children, B independently Bernoulli(p).

**Published domain and degeneracies.** Integer M≥2 and 0<p<1. Mean offspring M²p≤1 leads to almost sure extinction. Even the supercritical regime can die out; p=1 fills the square. Connectivity has its own threshold.

## Sample, iterate and render

**Proposed parameter sampler.** Draw M from {2,3,4}, p uniformly [.65,.90]. Start with the unit square. Set depth floor(log(256)/log(M)); keep the seed and extinction count.

Recursively split every live cell into M² children; independently retain each child with probability p. Stop at depth, fill surviving leaf rectangles in a shared unit-square viewport, and return the binary mask. Reject extinction and draw a new parent.

```text
active = [unit_square]
for level in 1..depth: active = [c for q in active for c in children(q,M) if U()<p]
reject if active empty
return union_of_filled_leaf_squares(active)
```

[Shared pixel, seeding and normalization conventions](../coding-agent/rendering_conventions.md)

## Acceptance tests

All numeric acceptance cutoffs below are **proposed**. Compute on the native observable or final render as indicated.

Support gate S; 0.03–0.85 final mass fraction on unit square; at least 3 occupied root children; at levels 2 through depth keep at least two distinct nonempty child masks.

**S** — Binary support on the final N×N canvas: occupancy 0.005–0.90, larger bounding-box side ≥0.45N and smaller ≥0.12N. Threshold binary antialias coverage at 0.5; connectivity on the native mask.

## Scaling and computational cost

Conditional on survival the limit dimension is \(2+\log(p)/\log(M)\) almost surely. A finite surviving prefix does not establish infinite survival.

Expected active work proportional to sum of (M²p)^j across depths; independent per parent cell, GPU breadth-first compaction works well.

## Within-class variation and capacity

Fresh masks per cell and retention probability alter void sizes. D4 transforms preserve the square-grid law. Crops require a recorded level and a surviving ancestor. Estimate 1,000–10,000 parents: after three levels many independent decisions remain visible; high p reduces diversity.

Capacity is an unmeasured planning estimate at 256 px. Count independent parents after the duplicate protocol. Presets, equivalent programs and views of one parent share a split.

## Evidence and implementations

[Falconer1991_FractalPercolation](../literature/recursive-percolation/Falconer1991_FractalPercolation.md), [Orgovanyi2025_MandelbrotPercolation](../literature/recursive-percolation/Orgovanyi2025_MandelbrotPercolation.md), [Falconer2003_FractalGeometry](../literature/recursive-percolation/Falconer2003_FractalGeometry.md)

No separately licensed full reference implementation verified for this profile. Use the recurrence and numeric fixtures below as a clean implementation specification.

**Claim provenance.** Source-identified recurrences and primary observations are `verified-primary`; review-sourced estimates are `secondary-only`. The corpus sampler, thresholds, implementation specialization, cost, capacity and label ownership are `inference`. The rigor tag describes the mathematical target or the stated screening tier; the properties paragraph limits its scope.
