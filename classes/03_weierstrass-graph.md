# 03 · Classical Weierstrass graph

**Status** — candidate · **Rigor** — exact · **Observable and boundary** — Lacunary cosine series. Its harmonic frequencies are locked to powers of an integer; this distinguishes it from random-increment height profiles.

## Governing rule

$$
W_{\lambda,b}(x)=\sum_{n=0}^{\infty}\lambda^n\cos(2\pi b^n x).
$$

Shen §1, opening definition (notation as displayed, normalized typography). x is the horizontal coordinate, b the integer frequency multiplier, λ the amplitude multiplier, n the harmonic index.

**Published domain and degeneracies.** b≥2 and 1/b<λ<1 for the dimension theorem. With λb<1 the differentiated series converges uniformly. Very high λ or b leaves substantial unresolved structure at image resolution.

## Sample, iterate and render

**Proposed parameter sampler.** b uniform in {2,3,4,5}. Draw target D uniformly [1.2,1.75], then λ=b^(D−2). Choose a domain width w uniform [.3,1] and start u uniform [0,1); group all views of one (b,λ) in one split.

At 4N samples on [u,u+w], sum harmonics only while b^n w≤N/2. Join neighboring samples with a one-pixel final-width antialiased line. Fit vertical range with padding, record its scale. This is a band-limited rendering of the infinite graph.

```text
for x in supersampled_interval: y[x] = sum(lambda^j * cos(2*pi*b^j*x) for j>=0 while b^j*w<=N/2)
return stroke(graph(x,y))
```

[Shared pixel, seeding and normalization conventions](../coding-agent/rendering_conventions.md)

## Acceptance tests

All numeric acceptance cutoffs below are **proposed**. Compute on the native observable or final render as indicated.

Curve gate C; ≥3 included frequencies, 0.5≤occupied horizontal span/N≤1 and vertical span≥0.35N. Confirm a local maximum within one Fourier bin of at least two included frequencies using the unwindowed full-period calibration fixture.

**C** — Curve mask: coverage 0.002–0.48, larger span ≥0.45N, smaller ≥0.12N unless the spec overrides it. Keep 4/8 adjacency explicit.

## Scaling and computational cost

Theorem 1.1 proves Hausdorff dimension \(2+\log\lambda/\log b\) for the infinite graph. Every finite trigonometric sum is smooth.

O(N log_b N) evaluations and O(N) temporary heights; parallel over columns and samples.

## Within-class variation and capacity

Evenness and integer translation are exact symmetries; arbitrary rotation loses the interpretation as a graph over x. Change λ, b and interval. Estimate 20–100 intrinsic shapes: four b values times about 5–25 perceptually resolved amplitudes. Count viewport offsets separately.

Capacity is an unmeasured planning estimate at 256 px. Count independent parents after the duplicate protocol. Presets, equivalent programs and views of one parent share a split.

## Evidence and implementations

[Shen2015_WeierstrassGraphs](../literature/weierstrass-graph/Shen2015_WeierstrassGraphs.md), [Falconer2003_FractalGeometry](../literature/recursive-percolation/Falconer2003_FractalGeometry.md)

No separately licensed full reference implementation verified for this profile. Use the recurrence and numeric fixtures below as a clean implementation specification.

**Claim provenance.** Source-identified recurrences and primary observations are `verified-primary`; review-sourced estimates are `secondary-only`. The corpus sampler, thresholds, implementation specialization, cost, capacity and label ownership are `inference`. The rigor tag describes the mathematical target or the stated screening tier; the properties paragraph limits its scope.
