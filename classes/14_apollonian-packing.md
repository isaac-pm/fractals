# 14 · Apollonian circle packings

**Status** — candidate · **Rigor** — exact · **Observable and boundary** — Descartes reflections, tangent-circle gap filling, particular Möbius/inversion limit sets. Each new circle is tangent to three previous ones, furnishing an explicit boundary against generic inversion fractals.

## Governing rule

$$
b'_i=2\sum_{j\ne i} b_j-b_i,\qquad w'_i=2\sum_{j\ne i}w_j-w_i,\qquad w_j=b_j z_j .
$$

Rewritten coordinate action of a Descartes reflection from Graham et al. §3. b_j is signed curvature (negative enclosing circle), z_j complex center and w_j curvature times center. Replace circle i; primes denote its other solution.

**Published domain and degeneracies.** A valid oriented Descartes quadruple with mutually tangent circles. Use bounded packings, exclude lines in the renderer. A negative enclosing bend is essential.

## Sample, iterate and render

**Proposed parameter sampler.** Unit enclosing circle at 0 with b=−1. Pick s uniform [.2,.8]. Internally tangent circles of radii s and t=1−s have real centers s−1 and s. Third inner curvature b=−1+1/s+1/t (the square-root Descartes term vanishes). Put r=1/b, x=((s+r)^2−(t+r)^2+1)/2+s−1, y=sqrt(max(0,(s+r)^2−(x−s+1)^2)). Use upper solution x+iy as fourth center.

Draw initial circles as narrow circumferences. Breadth-first reflect each index except immediate inverse; keep new positive circle only if radius≥0.6 final pixels. At the root reflect all four indices; after first step prune only smaller descendant gaps. Deduplicate centers and radii within 1e−8. Cap at 200000 nodes and reject capped cases. Render on unit-disk frame.

```text
queue = [(root_quadruple,none)]
while queue: pop (q,previous)
for i != previous: child = reflect_bend_and_center(q,i)
if new circle meets size cutoff: draw and enqueue(child,i)
return contour_union()
```

[Shared pixel, seeding and normalization conventions](../coding-agent/rendering_conventions.md)

## Acceptance tests

All numeric acceptance cutoffs below are **proposed**. Compute on the native observable or final render as indicated.

Curve gate C; ≥35 resolved circles, ≥4 distinct dyadic radius bins; for each generated circle check three signed tangencies abs(|z−z_j|−|1/b+1/b_j|)<1e−7 in unit coordinates. Reject numerical failure.

**C** — Curve mask: coverage 0.002–0.48, larger span ≥0.45N, smaller ≥0.12N unless the spec overrides it. Keep 4/8 adjacency explicit.

## Scaling and computational cost

The residual gasket has noninteger dimension about 1.3057. Individual circumferences and their countable union have dimension 1; closure of the infinite circle boundaries is the relevant set. Filling all disk interiors hides it.

Output-sensitive O(K) candidate reflections before rasterization, K retained circles. Batched gap expansion is parallel; local writes to contours dominate.

## Within-class variation and capacity

Vary s; s and 1−s are mirror-related. A Möbius map preserves tangency and changes Euclidean radii; count it as a view of the same parent. Estimate 10–50 globally distinct shapes for this one-parameter root sampler. Deep zooms share parent IDs.

Capacity is an unmeasured planning estimate at 256 px. Count independent parents after the duplicate protocol. Presets, equivalent programs and views of one parent share a split.

## Evidence and implementations

[Graham2005_ApollonianGroup](../literature/apollonian-packing/Graham2005_ApollonianGroup.md), [Oh2014_ApollonianDynamics](../literature/apollonian-packing/Oh2014_ApollonianDynamics.md), [Apollonius2026_TangentSolver](../literature/apollonian-packing/Apollonius2026_TangentSolver.md)

MIT-licensed fourth-circle solver, suitable for independent geometric checks. [Apollonius2026_TangentSolver](../literature/apollonian-packing/Apollonius2026_TangentSolver.md).

**Claim provenance.** Source-identified recurrences and primary observations are `verified-primary`; review-sourced estimates are `secondary-only`. The corpus sampler, thresholds, implementation specialization, cost, capacity and label ownership are `inference`. The rigor tag describes the mathematical target or the stated screening tier; the properties paragraph limits its scope.
