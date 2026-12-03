# 19 · Chordal Schramm–Loewner traces

**Status** — candidate · **Rigor** — exact · **Observable and boundary** — Chordal SLEκ, including discrete interface approximants under matching boundary laws. Brownian motion drives a conformal map; it is not the drawn planar Brownian path.

## Governing rule

$$
\partial_t g_t(z)=\frac{2}{g_t(z)-U_t},\quad g_0(z)=z,\quad U_t=\sqrt{\kappa}\,B_t .
$$

Kennedy §§3–4, normalized chordal notation. g maps the upper half-plane with hull removed to the half-plane; B_t is standard real Brownian motion, κ variance rate, t half-plane capacity divided by two, z complex.

**Published domain and degeneracies.** κ≥0. Simple trace up to κ=4, self-touching for 4<κ<8, space-filling from 8. Use 0<κ<8, avoiding a straight slit and area filling.

## Sample, iterate and render

**Proposed parameter sampler.** κ uniform [1.5,6.5], T=1 and m=2048 time steps. Draw one Brownian increment stream with variance Δ=T/m. Use a coupled refined grid for quality checks.

Let U_j be cumulative sqrt(κΔ) standard normals with U_0=0. For each interval j=0…m−1 define f_j(z)=U_j+sqrt((z−U_j)^2−4Δ), taking the square root with nonnegative imaginary part (continuous from upper half-plane). Tip at end j: start z=U_j and apply f_j,…,f_0 in decreasing index order. Draw polyline from zero through all tips.

```text
U = [0] + cumsum(sqrt(kappa*dt)*normal(m))
for j = 0..m-1: z = U[j]; for k = j down to 0: z = U[k]+sqrt_upper((z-U[k])^2-4*dt); append_tip(z)
return stroke([0]+tips)
```

[Shared pixel, seeding and normalization conventions](../coding-agent/rendering_conventions.md)

## Acceptance tests

All numeric acceptance cutoffs below are **proposed**. Compute on the native observable or final render as indicated.

Curve gate C; min imaginary part ≥−1e−9, and straight-drive fixture ends at 2i sqrt(T) within 1e−8. For every calibration parent compare m and 2m using shared Brownian increments, normalized symmetric mean nearest-curve distance ≤.02 of extent.

**C** — Curve mask: coverage 0.002–0.48, larger span ≥0.45N, smaller ≥0.12N unless the spec overrides it. Keep 4/8 adjacency explicit.

## Scaling and computational cost

Beffara proves dimension min(2,1+κ/8) almost surely. Exact tag refers to the theorem; samples are random and the numerical curve is a finite slit approximation.

Naive O(m²), independent endpoint evaluations on GPU; Kennedy gives a faster composition algorithm. Keep a simple double-precision reference.

## Within-class variation and capacity

κ varies trace roughness; independent drivers vary geometry. Translation along the boundary, rescaling time by length squared and horizontal reflection preserve the appropriate law. Estimate 1,000–10,000 parents; mark lattice-interface approximants with shared κ as a possible merged label.

Capacity is an unmeasured planning estimate at 256 px. Count independent parents after the duplicate protocol. Presets, equivalent programs and views of one parent share a split.

## Evidence and implementations

[Kennedy2009_NumericalSLE](../literature/loewner-trace/Kennedy2009_NumericalSLE.md), [Kennedy2005_FastSLE](../literature/loewner-trace/Kennedy2005_FastSLE.md), [Beffara2008_SLEDimension](../literature/loewner-trace/Beffara2008_SLEDimension.md), [Schramm2000_ScalingLimits](../literature/loewner-trace/Schramm2000_ScalingLimits.md)

No separately licensed full reference implementation verified for this profile. Use the recurrence and numeric fixtures below as a clean implementation specification.

**Claim provenance.** Source-identified recurrences and primary observations are `verified-primary`; review-sourced estimates are `secondary-only`. The corpus sampler, thresholds, implementation specialization, cost, capacity and label ownership are `inference`. The rigor tag describes the mathematical target or the stated screening tier; the properties paragraph limits its scope.
