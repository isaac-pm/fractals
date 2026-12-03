# 17 · Fractional Brownian height fields

**Status** — candidate · **Rigor** — statistical · **Observable and boundary** — Isotropic fractional Brownian surface, terrain height field. FFT and covariance methods can approximate or exactly sample the same Gaussian law. An increment field is a different observable.

## Governing rule

$$
\operatorname{Var}\{Z(x)-Z(y)\}=2C\|x-y\|^\alpha,\qquad 0<\alpha<2 .
$$

Zhu–Stein §1. Z is a real Gaussian field on planar points x,y; C>0 scales heights, α=2H gives Hurst exponent H. Anchor Z(0)=0. Euclidean distance gives isotropy.

**Published domain and degeneracies.** 0<H<1; larger H produces smoother surfaces. Constant offset and positive amplitude become redundant with affine intensity normalization.

## Sample, iterate and render

**Proposed parameter sampler.** Draw H uniformly [.15,.85]; C=.5. For a practical 256² renderer use the periodic spectral approximation below; keep exact and approximate simulator IDs. Use a larger parent canvas and a central crop.

On 512² grid FFT iid real standard normal noise. Set DC zero; multiply each nonzero Fourier coefficient by |k|^(−1−H), with k a signed 2D frequency index. Inverse FFT, take real central 256² crop and subtract center. For an exact small-grid reference, use covariance C(|x|^α+|y|^α−|x−y|^α), omit anchored origin, Cholesky times iid normals, reinsert zero. Map field intensities monotonically.

```text
W = FFT(real_normal_grid(512,512)); W[0]=0
for k != 0: W[k] *= norm(k)^(-1-H)
Z = center_crop(real(IFFT(W)),256); Z -= Z[center]
return field(Z)
```

[Shared pixel, seeding and normalization conventions](../coding-agent/rendering_conventions.md)

## Acceptance tests

All numeric acceptance cutoffs below are **proposed**. Compute on the native observable or final render as indicated.

Field gate F. On raw field compute mean squared increments at lags 2,4,8,16,32 in x and y. Require fitted log slope within .40 of 2H and x/y variogram ratio at lag 8 in [.5,2]. Record acceptance by H; calibrate against exact small grids.

**H** — Raw hit histogram: ≥256 occupied bins, maximum bin <0.10 of total hits, and no cropping of >2% hits unless explicitly specified. Use positive support for geometric diagnostics.

**F** — Raw field: all finite, nonzero variance, distinct 1st/99th percentiles. Display field: ≥5 occupied 8-bit levels, histogram entropy ≥1.5 bits (base 2).

## Scaling and computational cost

Graph dimension in three-dimensional space is 3−H, cited by Zhu–Stein. This exponent does not describe the 2D pixel support. The FFT approximation is band-limited and periodic before cropping; Stein gives exact embedding alternatives.

FFT O(N² log N), O(N²) memory, GPU-friendly. Exact dense reference with P grid points costs O(P³) time and O(P²) memory; limit to e.g. 24².

## Within-class variation and capacity

H changes roughness and independent Gaussian modes change landscape. Rotations and spatial scaling with corresponding height rescaling preserve the continuum law in distribution. Estimate 1,000–10,000 parents; independent low-frequency modes give different ridges even at fixed H.

Capacity is an unmeasured planning estimate at 256 px. Count independent parents after the duplicate protocol. Presets, equivalent programs and views of one parent share a split.

## Evidence and implementations

[Zhu2002_BrownianSurfaces](../literature/fractional-brownian-field/Zhu2002_BrownianSurfaces.md), [Stein2002_ExactSurfaces](../literature/fractional-brownian-field/Stein2002_ExactSurfaces.md), [Schlather2026_RandomFields](../literature/fractional-brownian-field/Schlather2026_RandomFields.md)

Gaussian field simulation with chosen variograms. GPL (>=3). [Schlather2026_RandomFields](../literature/fractional-brownian-field/Schlather2026_RandomFields.md).

**Claim provenance.** Source-identified recurrences and primary observations are `verified-primary`; review-sourced estimates are `secondary-only`. The corpus sampler, thresholds, implementation specialization, cost, capacity and label ownership are `inference`. The rigor tag describes the mathematical target or the stated screening tier; the properties paragraph limits its scope.
