# 27 · Gray–Scott reaction–diffusion

**Status** — control · **Rigor** — limited-scale · **Observable and boundary** — Pearson’s autocatalytic reaction–diffusion patterns. Two diffusing concentrations generate spots and stripes, often at a preferred wavelength. Useful specificity control for fractality filters.

## Governing rule

$$
\partial_t U=D_u\nabla^2 U-UV^2+F(1-U),\qquad\partial_t V=D_v\nabla^2 V+UV^2-(F+k)V .
$$

Pearson Eq. (2), normalized typography. U,V are dimensionless concentrations on a 2D domain; D_u,D_v diffusivities, F feed, k removal rate beyond feed, t time.

**Published domain and degeneracies.** Published 2.5-square periodic domain, D_u=2e−5, D_v=1e−5, 256² mesh and dt=1; source phase diagram maps F,k and shows homogeneous as well as patterned regimes. Uniform U=1,V=0 is a steady state.

## Sample, iterate and render

**Proposed parameter sampler.** Draw F in [.025,.055], k in [.052,.065]. Initialize U=1,V=0 then set center 20×20 to (.5,.25), multiply patch values by independently sampled 1±.01 perturbations. This parameter box includes rejects by design.

Periodic five-point Laplacian with dx=2.5/256. Forward Euler double-buffer, dt=.5, total time 20000. Reject nonfinite or negative values below −1e−6. Compare a pilot against dt=.25. Render U by field mapping; keep unnormalized field and elapsed time.

```text
U,V = central_perturbation()
repeat 40000: Lu,Lv = periodic_five_point_laplacian(U,V,dx); update both from old fields with Eq. (2) and dt=.5
return field(U)
```

[Shared pixel, seeding and normalization conventions](../coding-agent/rendering_conventions.md)

## Acceptance tests

All numeric acceptance cutoffs below are **proposed**. Compute on the native observable or final render as indicated.

Field gate F; spatial std(U)>.025 and ≥10% pixels differ by >.05 from U=1. For scale promotion compare observed PSD to a narrow-band surrogate and require reproducible positive scaling in ≥4 lags across two resolutions. Without evidence retain as negative/control data.

**F** — Raw field: all finite, nonzero variance, distinct 1st/99th percentiles. Display field: ≥5 occupied 8-bit levels, histogram entropy ≥1.5 bits (base 2).

## Scaling and computational cost

Pearson reports pattern regimes and characteristic spot size; a multiscale fractal exponent is unverified. The limited-scale tag denotes a screening tier for this control, not a documented power law.

O(TN²) stencil steps, two concentration buffers. GPU friendly; physical domain and dt must be tracked together.

## Within-class variation and capacity

Feed, removal, perturbation seed and observation time change morphology. Shifts on the torus and quarter turns are invariances. Estimate 50–500 control parents; shifted phases or adjacent frames from one trajectory belong together.

Capacity is an unmeasured planning estimate at 256 px. Count independent parents after the duplicate protocol. Presets, equivalent programs and views of one parent share a split.

## Evidence and implementations

[Pearson1993_ComplexPatterns](../literature/reaction-diffusion/Pearson1993_ComplexPatterns.md), [Burkardt2026_GrayScott](../literature/reaction-diffusion/Burkardt2026_GrayScott.md)

Gray–Scott example; author declares MIT terms for page material. [Burkardt2026_GrayScott](../literature/reaction-diffusion/Burkardt2026_GrayScott.md).

**Claim provenance.** Source-identified recurrences and primary observations are `verified-primary`; review-sourced estimates are `secondary-only`. The corpus sampler, thresholds, implementation specialization, cost, capacity and label ownership are `inference`. The rigor tag describes the mathematical target or the stated screening tier; the properties paragraph limits its scope.
