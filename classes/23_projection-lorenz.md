# 23 · Lorenz flow in planar projection

**Status** — provisional · **Rigor** — limited-scale · **Observable and boundary** — Convection attractor in the Y–Z plane. The source explicitly plots this projection. Crossings can hide the separation between sheets in three-dimensional phase space.

## Governing rule

$$
\dot X=\sigma(Y-X),\quad\dot Y=rX-Y-XZ,\quad\dot Z=XY-bZ.
$$

Lorenz Eqs. (25)–(27) and Fig. 2, equivalent algebraic grouping. X,Y,Z are convection-mode amplitudes, dot denotes dimensionless time derivative, σ,r,b model coefficients.

**Published domain and degeneracies.** Classic σ=10,r=28,b=8/3. Stable equilibria and periodic windows can produce trivial images elsewhere. An exponent measured in the full state space cannot be assigned directly to its Y–Z projection.

## Sample, iterate and render

**Proposed parameter sampler.** Draw r uniformly [26,32], fix σ=10,b=8/3, initial state (1,1,1). Include r=28 calibration. Each r defines a parent, multiple starting states of a long invariant-density run share it.

Integrate RK4 with Δt=.005 to t=220; discard t<20. Project (Y,Z); draw consecutive retained samples into a path-density canvas with isotropic fit. Use fixed log compression. Calibrate step halving using distributions rather than pointwise trajectory agreement.

```text
state=(1,1,1)
repeat 44000: state=RK4(rhs,state,.005); if time>20: deposit projected segment (Y,Z)
return log_density(hits)
```

[Shared pixel, seeding and normalization conventions](../coding-agent/rendering_conventions.md)

## Acceptance tests

All numeric acceptance cutoffs below are **proposed**. Compute on the native observable or final render as indicated.

Density gate H and L on occupancy; ≥15% retained time on each side Y<0 and Y>0; ≥10 sign crossings. Compare two independent long-run coarse 16² histograms, total variation ≤.2. Reject nearly single-period or single-lobe runs.

**H** — Raw hit histogram: ≥256 occupied bins, maximum bin <0.10 of total hits, and no cropping of >2% hits unless explicitly specified. Use positive support for geometric diagnostics.

**L** — Finite-scale screen on named binary support or feature boundaries: use box sizes 2,4,8,16,32 final pixels, fit log mean occupied boxes vs log reciprocal side over ≥4 consecutive sizes with slope in (1.02,1.98), R²≥.95 and first/last local slopes differing by ≤.4. Log chosen interval in pixels and units. Recheck at 512; this gate can accept smooth textures and reject real fractals. For fields use the named variogram/PSD test instead.

## Scaling and computational cost

Lorenz documents folded, nonperiodic trajectories; the cited correlation study concerns attractors. Fractality of this finite projected image remains provisional pending a projection-specific scaling interval. Grassberger–Procaccia report a correlation exponent of about 2.05 for the Lorenz attractor, above the maximum box dimension of a planar support.

O(T/Δt) sequential fixed-step integration; GPU batches parameter sets. Store occupancy with fixed dt to preserve residence-time weighting.

## Within-class variation and capacity

The (X,Y)→(−X,−Y) symmetry gives horizontal reflection in Y–Z. Other viewing angles change the observable; use only the verified Y–Z frame here. Estimate 5–30 distinct whole-attractor parents for the narrow r interval; many nearly identical silhouettes.

Capacity is an unmeasured planning estimate at 256 px. Count independent parents after the duplicate protocol. Presets, equivalent programs and views of one parent share a split.

## Evidence and implementations

[Lorenz1963_NonperiodicFlow](../literature/projection-lorenz/Lorenz1963_NonperiodicFlow.md), [Grassberger1983_Strangeness](../literature/henon-map/Grassberger1983_Strangeness.md), [Peitgen2004_ChaosFractals](../literature/affine-ifs/Peitgen2004_ChaosFractals.md)

No separately licensed full reference implementation verified for this profile. Use the recurrence and numeric fixtures below as a clean implementation specification.

**Claim provenance.** Source-identified recurrences and primary observations are `verified-primary`; review-sourced estimates are `secondary-only`. The corpus sampler, thresholds, implementation specialization, cost, capacity and label ownership are `inference`. The rigor tag describes the mathematical target or the stated screening tier; the properties paragraph limits its scope.
