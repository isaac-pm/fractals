# 21 · Symmetric Lévy-flight ranges

**Status** — candidate · **Rigor** — statistical · **Observable and boundary** — Planar stable jumps, endpoint visitation cloud. A long jump crosses empty space; joining endpoints would create artificial strokes. Brownian limit is reserved to the trace profile.

## Governing rule

$$
\mathbb E e^{ikX}=\exp(-|k|^\alpha),\qquad S_{n+1}=S_n+(X_n,Y_n).
$$

Vahabi et al. stable increments, scalar characteristic function in symmetric unit-scale convention; planar product construction is proposed. k is scalar frequency, α stability index, X_n,Y_n independent copies of a symmetric stable deviate, S planar walk position.

**Published domain and degeneracies.** 0<α≤2; α=2 Gaussian limit, α<2 has infinite variance. Independent components give an axis-symmetric stable law, generally not rotationally invariant. Truncation of large jumps changes it.

## Sample, iterate and render

**Proposed parameter sampler.** α uniform [1.15,1.85]; n uniform integer [32768,131072], unit scale, zero skew, S_0=(0,0). Record every jump, including extremes.

Draw two length-n arrays with symmetric stable rvs(alpha, beta=0, scale=1, loc=0) and accumulate. Fit isotropically to the coordinate-wise 0.5–99.5% percentile box with margin; record fraction clipped. Histogram endpoints only and render occupied bins. Reject frames dominated by a single excursion.

```text
delta = independent_symmetric_stable(alpha, shape=(n,2))
S = prefix_sum(delta); box=quantile_viewport(S)
return histogram(S,box)>0
```

[Shared pixel, seeding and normalization conventions](../coding-agent/rendering_conventions.md)

## Acceptance tests

All numeric acceptance cutoffs below are **proposed**. Compute on the native observable or final render as indicated.

Support gate S; clipped fraction≤.035, ≥4 eight-connected components of ≥4 pixels, densest pixel <.05 of retained visits. Estimate robust increment width ratio IQR(sum of 8 steps)/IQR(single step) in [.75,1.25] times 8^(1/α), per axis.

**S** — Binary support on the final N×N canvas: occupancy 0.005–0.90, larger bounding-box side ≥0.45N and smaller ≥0.12N. Threshold binary antialias coverage at 0.5; connectivity on the native mask.

## Scaling and computational cost

Stable increments yield self-similarity in law in the continuum limit; sampled range, connected flight interpolation and trajectory graph are three different objects. The proposed product law does not claim the isotropic flight dimension from a different sampler.

O(n) RNG and prefix sums. Independent draws parallelize; high dynamic range favors float64 accumulation.

## Within-class variation and capacity

α and fresh stable noise change cluster separation. Reflections and quarter turns preserve this product law; arbitrary rotations are augmentations. Estimate 100–1,000 usable parents because a single extreme jump can compress the remainder of a trajectory into one blob.

Capacity is an unmeasured planning estimate at 256 px. Count independent parents after the duplicate protocol. Presets, equivalent programs and views of one parent share a split.

## Evidence and implementations

[Vahabi2013_LevyCoverage](../literature/levy-flight/Vahabi2013_LevyCoverage.md), [SciPy2026_StableLaw](../literature/levy-flight/SciPy2026_StableLaw.md), [Pitman2018_BrownianGuide](../literature/brownian-trace/Pitman2018_BrownianGuide.md)

Stable-law sampling with shape, scale and location parameters; project license BSD-3-Clause. [SciPy2026_StableLaw](../literature/levy-flight/SciPy2026_StableLaw.md).

**Claim provenance.** Source-identified recurrences and primary observations are `verified-primary`; review-sourced estimates are `secondary-only`. The corpus sampler, thresholds, implementation specialization, cost, capacity and label ownership are `inference`. The rigor tag describes the mathematical target or the stated screening tier; the properties paragraph limits its scope.
