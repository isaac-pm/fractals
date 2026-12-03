# 05 · Conservative multiplicative mass cascade

**Status** — candidate · **Rigor** — statistical · **Observable and boundary** — p-model, dyadic binomial measure. Every cell retains mass; the observable is a nonuniform measure, unlike recursively deleting cells.

## Governing rule

$$
\tau(q)=-\log_2[p^q+(1-p)^q]+(d-1)(q-1).
$$

Meneveau–Sreenivasan 1991 §2.5.2 Eq. (2.37), p renames p₁, q is moment order and d spatial dimension. For the planar implementation assign two weights p/2 and two (1−p)/2 in each 2×2 split; this is the d=2 conservative specialization, derived here.

**Published domain and degeneracies.** 0<p<1; p and 1−p have the same randomly permuted law, p=.5 uniform. The original 1987 fit uses an unequal ratio about 7/3 in one-dimensional sections.

## Sample, iterate and render

**Proposed parameter sampler.** Draw p uniformly [.58,.84]. Unit initial mass, depth 8. Permute the four child weights independently at every cell with a seeded RNG.

Split mass multiplicatively until 256² leaves. Preserve raw masses m. Render log(m) by the field mapping; check moments on raw positive masses before contrast mapping. Raster leaves without intercell interpolation.

```text
mass = [1]
repeat 8: for each current cell v: children(v) = mass[v] * shuffle([p/2,p/2,(1-p)/2,(1-p)/2])
check sums before contrast mapping
return field(log(leaf_mass))
```

[Shared pixel, seeding and normalization conventions](../coding-agent/rendering_conventions.md)

## Acceptance tests

All numeric acceptance cutoffs below are **proposed**. Compute on the native observable or final render as indicated.

Field gate F; at each level total mass within 1e−8 of one in float64. At q=2,3 compare fitted slope of log(sum m_i^q) against log(cell side) with the theoretical τ(q), error ≤.05. Require >4 distinct output levels.

**F** — Raw field: all finite, nonzero variance, distinct 1st/99th percentiles. Display field: ≥5 occupied 8-bit levels, histogram entropy ≥1.5 bits (base 2).

## Scaling and computational cost

The support is the whole square (dimension 2), with nonlinear τ(q) for p≠.5. Assigning independent weights without enforcing conservation changes the measure.

O(N²) work and storage. Nodes at one depth are independent, with log₂N depth barriers on a GPU.

## Within-class variation and capacity

Randomly placed high-mass siblings control orientation and lacunarity; vary p without replacing cluster morphology by contrast alone. D4 is invariant. Estimate 1,000–10,000 parents, as the top three splits alone have six choices per parent; estimate depends strongly on the log display and p.

Capacity is an unmeasured planning estimate at 256 px. Count independent parents after the duplicate protocol. Presets, equivalent programs and views of one parent share a split.

## Evidence and implementations

[Meneveau1991_EnergyDissipation](../literature/multiplicative-cascade/Meneveau1991_EnergyDissipation.md), [Meneveau1987_SimpleCascade](../literature/multiplicative-cascade/Meneveau1987_SimpleCascade.md), [Falconer2003_FractalGeometry](../literature/recursive-percolation/Falconer2003_FractalGeometry.md)

No separately licensed full reference implementation verified for this profile. Use the recurrence and numeric fixtures below as a clean implementation specification.

**Claim provenance.** Source-identified recurrences and primary observations are `verified-primary`; review-sourced estimates are `secondary-only`. The corpus sampler, thresholds, implementation specialization, cost, capacity and label ownership are `inference`. The rigor tag describes the mathematical target or the stated screening tier; the properties paragraph limits its scope.
