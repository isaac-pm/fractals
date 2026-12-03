# 08 · Quadratic complex escape sets

**Status** — candidate · **Rigor** — limited-scale · **Observable and boundary** — Mandelbrot parameter plane and quadratic Julia dynamical planes. One iteration family with two recorded plane roles; local resemblance can be asymptotically exact at particular Misiurewicz parameters.

## Governing rule

$$
P_c(z)=z^2+c,\qquad K_c=\{z:\sup_n|P_c^n(z)|<\infty\},\quad J_c=\partial K_c .
$$

Shishikura introduction; iterated-set definitions rewritten. z is the complex state, c a complex parameter, P_c^n the nth iterate, K_c filled Julia set, J_c its boundary. M selects c for which 0 has bounded orbit.

**Published domain and degeneracies.** z,c complex. c=0 gives a round Julia boundary, c=−2 a line segment. M boundary has Hausdorff dimension exactly 2; this alone does not satisfy a noninteger-dimension criterion. Generic does not mean every parameter.

## Sample, iterate and render

**Proposed parameter sampler.** Equal plane strata. Parameter plane: scout a 512-square grid over [−2.25,.75]×[−1.5,1.5], mix adjacent escaped/unresolved cells as candidate centers; draw window widths log-uniform [.04,1.5]. Julia: draw c in [−1.4,.35]×[−.75,.75], view width 3.2 centered at 0. Reject by image tests.

For each pixel set z=0 and c=pixel in parameter plane, or z=pixel and fixed c in dynamical plane. Iterate until |z|>max(2,|c|+1) or 512 steps. Repeat at 1024; threshold terminal nonescape and render inside/outside interface (one-pixel morphological boundary). Unresolved pixels are a finite-budget proxy.

```text
for pixel in viewport: (z,c) = (0,pixel) if parameter_plane else (pixel,parent_c)
repeat T or until escaped: z = z*z + c
inside[pixel] = did_not_escape
return boundary4(inside)
```

[Shared pixel, seeding and normalization conventions](../coding-agent/rendering_conventions.md)

## Acceptance tests

All numeric acceptance cutoffs below are **proposed**. Compute on the native observable or final render as indicated.

Curve gate C; 0.01–0.95 unresolved fraction before edge extraction; boundary at budgets 512 and 1024 must have symmetric mean nearest-edge distance ≤1.5 pixels. Reject round fixture using boundary perimeter/convex-hull perimeter <1.1.

**C** — Curve mask: coverage 0.002–0.48, larger span ≥0.45N, smaller ≥0.12N unless the spec overrides it. Keep 4/8 adjacency explicit.

## Scaling and computational cost

Tan proves local asymptotic similarity at Misiurewicz points. General viewports have no universal exact similarity or fitted scale range. Apply limited-scale gate L to their boundaries; theorem applies to an infinite limit.

O(N²T) complex steps with early bailout. Pixel-parallel GPU, warp divergence near boundaries.

## Within-class variation and capacity

c and boundary neighborhoods drive shape. Conjugating both coordinates and c preserves the family; viewport rotations are augmentations. Group one Julia parameter or nested parameter-plane neighborhoods in one split. Estimate 100–1,000 parents after clustering neighborhoods; a thousand zoom frames on one filament are one parent.

Capacity is an unmeasured planning estimate at 256 px. Count independent parents after the duplicate protocol. Presets, equivalent programs and views of one parent share a split.

## Evidence and implementations

[Shishikura1998_MandelbrotBoundary](../literature/quadratic-escape/Shishikura1998_MandelbrotBoundary.md), [Tan1990_LocalSimilarity](../literature/quadratic-escape/Tan1990_LocalSimilarity.md), [Peitgen2004_ChaosFractals](../literature/affine-ifs/Peitgen2004_ChaosFractals.md), [SageMath2026_ComplexDynamics](../literature/quadratic-escape/SageMath2026_ComplexDynamics.md)

Reference parameter-plane and dynamical-plane plots. Original Sage code uses GPLv2 or later. [SageMath2026_ComplexDynamics](../literature/quadratic-escape/SageMath2026_ComplexDynamics.md).

**Claim provenance.** Source-identified recurrences and primary observations are `verified-primary`; review-sourced estimates are `secondary-only`. The corpus sampler, thresholds, implementation specialization, cost, capacity and label ownership are `inference`. The rigor tag describes the mathematical target or the stated screening tier; the properties paragraph limits its scope.
