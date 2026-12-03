# 12 · Nonlinear iterated-function flames

**Status** — provisional · **Rigor** — limited-scale · **Observable and boundary** — Grayscale fractal flames. The nonlinear warp is part of the feedback map. Purely affine variations collapse to affine IFS; postprocessing a histogram alone is a rendering choice.

## Governing rule

$$
F_i(x,y)=\sum_j v_{ij}V_j(a_i x+b_i y+c_i,\ d_i x+e_i y+f_i).
$$

Draves–Reckase §3. F_i is a selectable transform; six coefficients form its affine pre-map, v_ij are variation weights, V_j the nonlinear basis functions. Use V₀(u,v)=(u,v) and V₁(u,v)=(sin u,sin v).

**Published domain and degeneracies.** Variation coefficients in the technical report cover wider, sometimes singular maps. No guaranteed fractal subset is stated for all flames. The provided slice has no poles and is globally Lipschitz contractive.

## Sample, iterate and render

**Proposed parameter sampler.** Draw 3–5 maps, weight w_i uniform [.55,.95] for V₁, 1−w_i for V₀. Linear part s_i times rotation of uniform angle, s_i uniform [.5,.87], two translation coordinates uniform [−2,2]. Choose maps uniformly. Require max difference between nonlinear and affine output >.2 on a 5×5 grid over [−1,1]².

Start 32 chains at 0, discard 128 iterations each; accumulate 32768 more per chain. Fit on pilot points then accumulate held-out points. Display log1p density with global conventions. Save raw integer histogram for scaling tests.

```text
for each chain: x = (0,0)
for each step: i = uniform_map(); u = A[i]*x+t[i]; x = (1-w[i])*u+w[i]*sin(u)
bin only after burn
return log_density(hits)
```

[Shared pixel, seeding and normalization conventions](../coding-agent/rendering_conventions.md)

## Acceptance tests

All numeric acceptance cutoffs below are **proposed**. Compute on the native observable or final render as indicated.

Density gate H and L on the positive support; ≥1% of hits outside densest 1% of occupied bins; compare with paired affine-only control. Exclude pair if 32² normalized-histogram total variation <.12.

**H** — Raw hit histogram: ≥256 occupied bins, maximum bin <0.10 of total hits, and no cropping of >2% hits unless explicitly specified. Use positive support for geometric diagnostics.

**L** — Finite-scale screen on named binary support or feature boundaries: use box sizes 2,4,8,16,32 final pixels, fit log mean occupied boxes vs log reciprocal side over ≥4 consecutive sizes with slope in (1.02,1.98), R²≥.95 and first/last local slopes differing by ≤.4. Log chosen interval in pixels and units. Recheck at 512; this gate can accept smooth textures and reject real fractals. For fields use the named variogram/PSD test instead.

## Scaling and computational cost

A bounded invariant set follows for this contractive slice; nonlinear maps need not be similarities. The original report gives a renderer, not a universal dimension or scaling interval.

O(Hm_v) for H hits and m_v active variations; histogram atomics with independent GPU chains.

## Within-class variation and capacity

Nonlinear warp strength and translated input phase affect curvature; affine-only controls are useful adversarial neighbors. Palette, gamma and color-only changes carry no label. Estimate 100–1,000 visually distinct parents given multiple independent maps, contingent on strength and duplication screens.

Capacity is an unmeasured planning estimate at 256 px. Count independent parents after the duplicate protocol. Presets, equivalent programs and views of one parent share a split.

## Evidence and implementations

[Draves2008_FlameAlgorithm](../literature/nonlinear-flame/Draves2008_FlameAlgorithm.md), [Draves2008_Flam3](../literature/nonlinear-flame/Draves2008_Flam3.md), [Peitgen2004_ChaosFractals](../literature/affine-ifs/Peitgen2004_ChaosFractals.md)

Nonlinear variations and density renderer. Project identifies GPL-3.0 licensing. [Draves2008_Flam3](../literature/nonlinear-flame/Draves2008_Flam3.md).

**Claim provenance.** Source-identified recurrences and primary observations are `verified-primary`; review-sourced estimates are `secondary-only`. The corpus sampler, thresholds, implementation specialization, cost, capacity and label ownership are `inference`. The rigor tag describes the mathematical target or the stated screening tier; the properties paragraph limits its scope.
