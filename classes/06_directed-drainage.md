# 06 · Directed coalescing drainage network

**Status** — candidate · **Rigor** — statistical · **Observable and boundary** — Scheidegger river network. Downstream flow is directed and merges; each site chooses one successor regardless of global network energy.

## Governing rule

$$
f(x,y)=(x+\epsilon_{x,y},y+1),\quad \Pr(\epsilon_{x,y}=+1)=\Pr(\epsilon_{x,y}=-1)=1/2,\quad A(v)=1+\sum_{u:f(u)=v}A(u).
$$

Rewritten from Dodds–Rothman §IV and Fig. 2, with a derived area accumulator. (x,y) is a site of the tilted square lattice (x+y even), f a successor, ε its random direction, A the upstream area in unit cells.

**Published domain and degeneracies.** Independent equiprobable directions, periodic lateral boundary. Directional bias changes the sampling law. All edges together draw an almost solid lattice.

## Sample, iterate and render

**Proposed parameter sampler.** Use 256 rows and even width 512, evaluate only the even-parity sites. Change the arrow seed. Select area threshold integer 8–48 to expose major channels.

Initialize A=1 on valid sites. Sweep rows from top to bottom, add A to chosen successor modulo width. Draw edges whose upstream endpoint has A≥threshold; split wrapping edges at seam. View 256×256 central window at unit aspect. Save all arrows and areas or hashes.

```text
A[valid_sites] = 1
for each row in downstream order: for v in row: f[v] = random_downward_diagonal(v)
A[f[v]] += A[v] unless v is in last row
return draw_links_where(A>=threshold)
```

[Shared pixel, seeding and normalization conventions](../coding-agent/rendering_conventions.md)

## Acceptance tests

All numeric acceptance cutoffs below are **proposed**. Compute on the native observable or final render as indicated.

Support gate S; skeleton must contain ≥8 vertices with indegree 2 inside crop, no directed cycle, outdegree≤1. Check sum of last-row areas equals all sites upstream including that row before cropping.

**S** — Binary support on the final N×N canvas: occupancy 0.005–0.90, larger bounding-box side ≥0.45N and smaller ≥0.12N. Threshold binary antialias coverage at 0.5; connectivity on the native mask.

## Scaling and computational cost

Statistical self-affinity of directed basins; the paper distinguishes small, intermediate and finite-size regimes in Hack scaling. A drainage-area exponent differs from box dimension of the thresholded image.

O(N²) time and space, one parallel row per step, incoming contributions gathered from two upstream sites.

## Within-class variation and capacity

Horizontal reflection and translation on cylinder preserve the law. Keep a common downstream orientation for mechanistic comparisons and rotate all mechanism types only in a separate invariance experiment. Estimate 1,000–10,000 networks: many independent source areas aggregate into distinct tributary trees.

Capacity is an unmeasured planning estimate at 256 px. Count independent parents after the duplicate protocol. Presets, equivalent programs and views of one parent share a split.

## Evidence and implementations

[Dodds2001_RiverGeometry](../literature/directed-drainage/Dodds2001_RiverGeometry.md), [Carraro2020_ChannelNetworks](../literature/directed-drainage/Carraro2020_ChannelNetworks.md)

No separately licensed full reference implementation verified for this profile. Use the recurrence and numeric fixtures below as a clean implementation specification.

**Claim provenance.** Source-identified recurrences and primary observations are `verified-primary`; review-sourced estimates are `secondary-only`. The corpus sampler, thresholds, implementation specialization, cost, capacity and label ownership are `inference`. The rigor tag describes the mathematical target or the stated screening tier; the properties paragraph limits its scope.
