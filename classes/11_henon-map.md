# 11 · Hénon quadratic folding map

**Status** — candidate · **Rigor** — statistical · **Observable and boundary** — Hénon attractor. A single invertible dissipative planar map repeatedly folds trajectories; random map choices in an IFS generate a different invariant measure.

## Governing rule

$$
x_{i+1}=y_i+1-a x_i^2,\qquad y_{i+1}=b x_i .
$$

Hénon, abstract and Eq. (2), typographical normalization. x_i,y_i are state coordinates at index i; a sets curvature, b coupling and absolute Jacobian determinant |b|.

**Published domain and degeneracies.** The primary experiment uses a=1.4, b=.3. |b|<1 contracts area and does not ensure bounded chaotic trajectories. Periodic windows, escaping initial conditions and stable cycles occur.

## Sample, iterate and render

**Proposed parameter sampler.** Half of trials use a uniform [1.34,1.42], b uniform [.26,.32]; half use [1.37,1.41]×[.29,.31]. Anchor fixture at (1.4,.3), start (0,0). Reject and resample divergent/periodic trials.

Apply simultaneous updates, reject nonfinite or norm>1e4, discard first 4096 steps, retain 131072. Bin states into a 2D histogram with isotropic fit. Render occupied support or fixed log-density stratum.

```text
(x,y) = (0,0)
for i in 1..135168: (x,y) = (1+y-a*x*x,b*x)
reject divergence
if i>4096: keep(x,y)
return histogram(retained_points)
```

[Shared pixel, seeding and normalization conventions](../coding-agent/rendering_conventions.md)

## Acceptance tests

All numeric acceptance cutoffs below are **proposed**. Compute on the native observable or final render as indicated.

Support gate S, ≥512 nonempty bins, effective occupied bins 1/sum(p_i²) ≥150 (p_i normalized hit frequencies). Require split-half histograms at 32² to have total variation ≤.18 to detect transient states.

**S** — Binary support on the final N×N canvas: occupancy 0.005–0.90, larger bounding-box side ≥0.45N and smaller ≥0.12N. Threshold binary antialias coverage at 0.5; connectivity on the native mask.

## Scaling and computational cost

The classic attractor exhibits fine splitting; correlation-sum measurements concern the invariant measure, distinct from a proof of Hausdorff dimension for the chosen (a,b). Fit ranges must be checked for new parameters. Grassberger–Procaccia Table I reports correlation exponents 1.21±.01 and 1.25±.02 at the classic parameter pair.

O(T) sequential updates per orbit; many parameter pairs run independently on GPU. Deterministic restarts on the same attractor do not create distinct parents.

## Within-class variation and capacity

Vary folding and damping, record reflected/rotated display as augmentation; coordinate swaps are not symmetries of the stated map. Estimate 10–60 visually distinct whole-attractor parents over this narrow accepted band; close-by parameter values and seeds commonly collide.

Capacity is an unmeasured planning estimate at 256 px. Count independent parents after the duplicate protocol. Presets, equivalent programs and views of one parent share a split.

## Evidence and implementations

[Henon1976_StrangeAttractor](../literature/henon-map/Henon1976_StrangeAttractor.md), [Grassberger1983_Strangeness](../literature/henon-map/Grassberger1983_Strangeness.md), [Peitgen2004_ChaosFractals](../literature/affine-ifs/Peitgen2004_ChaosFractals.md), [Datseris2023_DimensionEstimators](../literature/henon-map/Datseris2023_DimensionEstimators.md)

No separately licensed full reference implementation verified for this profile. Use the recurrence and numeric fixtures below as a clean implementation specification.

**Claim provenance.** Source-identified recurrences and primary observations are `verified-primary`; review-sourced estimates are `secondary-only`. The corpus sampler, thresholds, implementation specialization, cost, capacity and label ownership are `inference`. The rigor tag describes the mathematical target or the stated screening tier; the properties paragraph limits its scope.
