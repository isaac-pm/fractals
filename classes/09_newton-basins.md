# 09 · Polynomial Newton basin boundaries

**Status** — candidate · **Rigor** — limited-scale · **Observable and boundary** — Newton fractals. Root-attraction basins arise from a rational iteration. Escape under a quadratic map has a different classification event.

## Governing rule

$$
N_p(z)=z-\frac{p(z)}{p'(z)} .
$$

Hubbard–Schleicher–Sutherland §1, normalized typography. p is a complex polynomial, p′ its derivative, z the pixel's iterated state. Each simple zero is an attracting fixed point.

**Published domain and degeneracies.** Source treats degree d≥2 after normalization with roots in unit disk. Two-root examples can give smooth boundaries. Repeated or nearly coincident roots compromise basin classification.

## Sample, iterate and render

**Proposed parameter sampler.** d uniform integer 3–6. Draw d distinct roots uniformly in unit disk (radius sqrt(U), angle 2πV), reject min separation <.22. Use monic product p; width 3.4 around mean root. Regular polygons form deterministic unit tests.

Per pixel iterate up to 100 times. Test distance to closest known root <1e−6 before dividing. If |p′|<1e−12 or |z|>1e12 label unresolved. Record root ID. Draw edges separating two resolved IDs, without imposing an arbitrary palette ordering. Repeat at 200 steps for convergence.

```text
for pixel: z = pixel
while iter<cap and far_from_roots(z) and valid_derivative(z): z -= poly(z)/derivative(z)
assign nearest root only if tolerance met
return resolved_label_boundaries()
```

[Shared pixel, seeding and normalization conventions](../coding-agent/rendering_conventions.md)

## Acceptance tests

All numeric acceptance cutoffs below are **proposed**. Compute on the native observable or final render as indicated.

Curve gate C and L; ≥3 basins each ≥.03 of canvas, unresolved <.02, 100/200-step resolved assignments agree on ≥.98 of all pixels. Reject repeated-root configurations.

**C** — Curve mask: coverage 0.002–0.48, larger span ≥0.45N, smaller ≥0.12N unless the spec overrides it. Keep 4/8 adjacency explicit.

**L** — Finite-scale screen on named binary support or feature boundaries: use box sizes 2,4,8,16,32 final pixels, fit log mean occupied boxes vs log reciprocal side over ≥4 consecutive sizes with slope in (1.02,1.98), R²≥.95 and first/last local slopes differing by ≤.4. Log chosen interval in pixels and units. Recheck at 512; this gate can accept smooth textures and reject real fractals. For fields use the named variogram/PSD test instead.

## Scaling and computational cost

Boundaries depend on p. The source proves a root-finding starting-set theorem; it does not prove one noninteger dimension for every accepted polynomial. Matched finite-scale tests are necessary for this profile.

O(dN²T) using Horner evaluation of p and p′. GPU pixel parallel; record unresolved separately.

## Within-class variation and capacity

Relative root geometry drives diversity. Translation, rotation and uniform scaling of roots conjugate the map. Quotient them before splitting; root permutation has no visual meaning. Estimate 100–1,000 parents from the two or more real shape degrees left for d≥3 after similarities.

Capacity is an unmeasured planning estimate at 256 px. Count independent parents after the duplicate protocol. Presets, equivalent programs and views of one parent share a split.

## Evidence and implementations

[Hubbard2001_NewtonRoots](../literature/newton-basins/Hubbard2001_NewtonRoots.md), [Peitgen2004_ChaosFractals](../literature/affine-ifs/Peitgen2004_ChaosFractals.md)

No separately licensed full reference implementation verified for this profile. Use the recurrence and numeric fixtures below as a clean implementation specification.

**Claim provenance.** Source-identified recurrences and primary observations are `verified-primary`; review-sourced estimates are `secondary-only`. The corpus sampler, thresholds, implementation specialization, cost, capacity and label ownership are `inference`. The rigor tag describes the mathematical target or the stated screening tier; the properties paragraph limits its scope.
