# 26 · Finite-octave gradient noise

**Status** — provisional · **Rigor** — limited-scale · **Observable and boundary** — Coherent gradient-noise terrain. The implemented observable is a signed octave sum. Perlin turbulence using absolute values is recorded as a distinct profile, excluded from this sampler.

## Governing rule

$$
f(t)=6t^5-15t^4+10t^3,\qquad I(x)=\sum_{j=0}^{J-1}2^{-Hj}n(2^j x+o_j).
$$

Fade polynomial from Perlin 2002; second equation is a proposed planar octave synthesis combining the papers. n is one gradient-noise octave, t fractional lattice coordinate, x position, J octave count, H amplitude-decay parameter, o_j independent 2D shifts.

**Published domain and degeneracies.** t∈[0,1]. One smooth octave is a negative control. The model has explicit upper and lower scale cutoffs; H is not a proven Hurst exponent of this finite procedural field.

## Sample, iterate and render

**Proposed parameter sampler.** At N=256 take four base cells across width, J=4 or 5, H uniform [.2,.8], o_j uniform in [0,64)². Hash seed, octave and lattice index to eight equally spaced unit gradient directions. This is a 2D adaptation of the improved noise, not the published 3D hash table.

For pixel x in [0,4)² and each octave, dot each of four corner gradients with displacement from that corner. Interpolate these values in x and y using fade f, weight and add octaves. Store raw values; map field intensities and measure spectra before mapping.

```text
for pixel x: I[x]=0; for j=0..J-1: t=2^j*x+offset[j]; n=quintic_bilerp(corner_gradient_dot_products(t)); I[x]+=2^(-H*j)*n
return field(I)
```

[Shared pixel, seeding and normalization conventions](../coding-agent/rendering_conventions.md)

## Acceptance tests

All numeric acceptance cutoffs below are **proposed**. Compute on the native observable or final render as indicated.

Field gate F; on raw intensity fit a variogram across lags 4,8,16,32 with R²≥.85 and positive slope in [.1,1.95]. Compare to fBm with matched empirical slope and contrast; no standalone training label if the two ensembles overlap strongly.

**F** — Raw field: all finite, nonzero variance, distinct 1st/99th percentiles. Display field: ≥5 occupied 8-bit levels, histogram entropy ≥1.5 bits (base 2).

## Scaling and computational cost

Selected grid intervals range from 64 pixels to 64/2^(J−1) pixels. This is a designed frequency band; the effective scaling range must be measured and reported. The finite sum is differentiable below its finest scale.

O(JN²), independent pixels on GPU; deterministic integer hashes avoid storing gradient grids.

## Within-class variation and capacity

Vary H and fresh gradient arrangements. Grid-aligned D4 is distributionally symmetric; rotated square-grid artifacts can leak the class. Estimate 1,000–10,000 textures, with a substantial risk that fBm and noise occupy one visual label.

Capacity is an unmeasured planning estimate at 256 px. Count independent parents after the duplicate protocol. Presets, equivalent programs and views of one parent share a split.

## Evidence and implementations

[Perlin2002_ImprovingNoise](../literature/octave-gradient-noise/Perlin2002_ImprovingNoise.md), [Perlin1985_ImageSynthesizer](../literature/octave-gradient-noise/Perlin1985_ImageSynthesizer.md), [Duncan2026_Noise](../literature/octave-gradient-noise/Duncan2026_Noise.md)

Coherent noise and octave summation. Project identifies MIT licensing. [Duncan2026_Noise](../literature/octave-gradient-noise/Duncan2026_Noise.md).

**Claim provenance.** Source-identified recurrences and primary observations are `verified-primary`; review-sourced estimates are `secondary-only`. The corpus sampler, thresholds, implementation specialization, cost, capacity and label ownership are `inference`. The rigor tag describes the mathematical target or the stated screening tier; the properties paragraph limits its scope.
