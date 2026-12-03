# 04 · Planar Brownian trace

**Status** — candidate · **Rigor** — statistical · **Observable and boundary** — Planar Gaussian walk at sampled times, diffusion trace. A nearest-neighbor walk approaches this law under diffusive rescaling. The full path revisits regions; deleting loops changes the target.

## Governing rule

$$
B_0=0,\qquad B_{t+h}-B_t\sim\mathcal N(0,hI_2).
$$

Rewritten from Pitman–Yor §1 (Brownian increments, independent components). B is a planar position, t time, h>0 the increment, I₂ identity. Nonoverlapping increments are independent.

**Published domain and degeneracies.** h>0, finite horizon T>0. Positive isotropic diffusivity rescales the path. Mark sample count and interpolation, which set the lower cutoff.

## Sample, iterate and render

**Proposed parameter sampler.** Draw a fresh increment stream, T=1, n uniform integer [32768,131072], h=T/n. Use recorded starting point (0,0). Do not obtain new parents by rescaling one stream.

For j=1…n, draw two independent standard normals, add sqrt(h) times the vector to position. Link consecutive positions; render trace occupancy. Use isotropic fit with margin. Store maximum step in pixel units to flag unresolved interpolation.

```text
delta = normal_array(n,2) * sqrt(1/n)
path = [(0,0)] + prefix_sum(delta)
return stroke(path)
```

[Shared pixel, seeding and normalization conventions](../coding-agent/rendering_conventions.md)

## Acceptance tests

All numeric acceptance cutoffs below are **proposed**. Compute on the native observable or final render as indicated.

Support gate S; require width/height between .25 and 4 before fitting and ≥80% of step lengths below 2 final pixels. Reject paths with one-pixel occupied count <2% of canvas.

**S** — Binary support on the final N×N canvas: occupancy 0.005–0.90, larger bounding-box side ≥0.45N and smaller ≥0.12N. Threshold binary antialias coverage at 0.5; connectivity on the native mask.

## Scaling and computational cost

Scaling in law \(B_{ct}\overset{d}{=}\sqrt c B_t\). The planar range has dimension two; Lawler–Schramm–Werner prove 4/3 for its outer frontier. These are different observables.

O(n) random variates and raster work proportional to segment lengths. Use parallel prefix sums over increments and independent trajectories.

## Within-class variation and capacity

Isotropic rotations and reflections preserve the law; changing time horizon alone is a scale change. Count fresh trajectories. Estimate 1,000–10,000 parents, from independent large-scale excursions across time blocks; fitted diffuse blobs may collide under blur.

Capacity is an unmeasured planning estimate at 256 px. Count independent parents after the duplicate protocol. Presets, equivalent programs and views of one parent share a split.

## Evidence and implementations

[Pitman2018_BrownianGuide](../literature/brownian-trace/Pitman2018_BrownianGuide.md), [Lawler2001_BrownianFrontier](../literature/brownian-trace/Lawler2001_BrownianFrontier.md), [Burkardt2012_BrownianSimulation](../literature/brownian-trace/Burkardt2012_BrownianSimulation.md)

Multidimensional Brownian simulation example. This archive states GNU LGPL. [Burkardt2012_BrownianSimulation](../literature/brownian-trace/Burkardt2012_BrownianSimulation.md).

**Claim provenance.** Source-identified recurrences and primary observations are `verified-primary`; review-sourced estimates are `secondary-only`. The corpus sampler, thresholds, implementation specialization, cost, capacity and label ownership are `inference`. The rigor tag describes the mathematical target or the stated screening tier; the properties paragraph limits its scope.
