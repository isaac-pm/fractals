# 20 · Harmonic-measure aggregation

**Status** — candidate · **Rigor** — statistical · **Observable and boundary** — DLA and dielectric breakdown model (DBM). In the matched harmonic-measure case η=1, first-arrival walkers and a Laplace solver give related growth laws. Site-sticking and bond-sticking discretizations need separate fixture tests.

## Governing rule

$$
\nabla^2\phi=0,\qquad p_e=\frac{(\phi_{v_e})^\eta}{\sum_{f\in E}(\phi_{v_f})^\eta}.
$$

Niemeyer et al. Eqs. (1)–(4), rewritten for unit lattice bonds. φ is potential, η growth bias, E candidate directed bonds from cluster to exterior nearest-neighbor sites v_e. Multiple incident bonds count separately.

**Published domain and degeneracies.** Ground the aggregate at 0, distant enclosing electrode at 1. η=0 yields uniform bond growth (compact Eden-like limit); large η favors a few tips. Boundary, attachment convention and lattice anisotropy alter statistics.

## Sample, iterate and render

**Proposed parameter sampler.** Use separate balanced profiles. Walker DLA: one occupied center, target radius 48–90 on 256². DBM: disk electrode radius 110, η uniform [.7,2], stop at radius 60. Draw a fresh seed for every cluster.

DLA: draw a lattice start on a rounded uniform angle at radius R+8, R current max radius. Walk by uniform four-neighbor moves; attach on the first empty site adjacent to the cluster. Relaunch beyond 2R+32 or after 10^6 steps; use an unbounded sparse walk lattice. DBM: solve discrete four-neighbor mean-potential equation at free sites to max absolute residual <1e−6, normalize bond probabilities, sample one bond, add target, solve again. Output occupied mass.

```text
cluster={center}
until target_radius: if walker_backend: attach_first_adjacent_walk_site()
otherwise: solve_Dirichlet(cluster); choose bond weighted by tip_potential^eta; attach endpoint
return mask(cluster)
```

[Shared pixel, seeding and normalization conventions](../coding-agent/rendering_conventions.md)

## Acceptance tests

All numeric acceptance cutoffs below are **proposed**. Compute on the native observable or final render as indicated.

Support gate S; all sites connected, ≥250 occupied, bounding-box fill .04–.70, skeleton ≥6 terminal tips. Verify DBM probability sums within 1e−10. Compare ensemble branch counts and radial masses when launch and kill radii double; relative shifts ≤10% before pooling backends.

**S** — Binary support on the final N×N canvas: occupancy 0.005–0.90, larger bounding-box side ≥0.45N and smaller ≥0.12N. Threshold binary antialias coverage at 0.5; connectivity on the native mask.

## Scaling and computational cost

Primary simulations give power-law cluster correlations and mass-radius behavior. The model and finite-size exponent depend on η; DLA's planar dimension has no exact value in these sources. A viscous-finger shape alone does not identify the law.

Serial growth; DLA cost proportional to total walk steps and DBM requires a boundary solve per added site. GPU accelerates ensembles and per-step stencils; simultaneously attaching several walkers changes the process.

## Within-class variation and capacity

Seeds and nonlinear growth bias control screening and tip splitting. Rotate or reflect at matched lattice angles. Estimate 1,000–10,000 parents from stochastic branch placement; exclude broad compact or single-arm regimes.

Capacity is an unmeasured planning estimate at 256 px. Count independent parents after the duplicate protocol. Presets, equivalent programs and views of one parent share a split.

## Evidence and implementations

[Witten1981_DiffusionAggregation](../literature/laplacian-growth/Witten1981_DiffusionAggregation.md), [Niemeyer1984_DielectricBreakdown](../literature/laplacian-growth/Niemeyer1984_DielectricBreakdown.md), [Meakin1991_FractalAggregates](../literature/ballistic-interface/Meakin1991_FractalAggregates.md), [Schmitz2026_DLASoftware](../literature/laplacian-growth/Schmitz2026_DLASoftware.md)

MIT-licensed DLA demonstration for qualitative checks. [Schmitz2026_DLASoftware](../literature/laplacian-growth/Schmitz2026_DLASoftware.md).

**Claim provenance.** Source-identified recurrences and primary observations are `verified-primary`; review-sourced estimates are `secondary-only`. The corpus sampler, thresholds, implementation specialization, cost, capacity and label ownership are `inference`. The rigor tag describes the mathematical target or the stated screening tier; the properties paragraph limits its scope.
