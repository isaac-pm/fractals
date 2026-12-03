# 16 · Ballistic deposition interfaces

**Status** — candidate · **Rigor** — statistical · **Observable and boundary** — One-dimensional substrate with side sticking. The image is the two-dimensional graph of exposed height; the bulk is compact. Deposition history induces the rough interface.

## Governing rule

$$
h_i\gets\max(h_{i-1},h_i+1,h_{i+1}).
$$

D’Souza §II Eq. (1), update notation rewritten. h_i is top occupied height of substrate column i. Select one column per deposition event; neighbors wrap around a periodic substrate.

**Published domain and degeneracies.** Positive integer length L; flat initial heights. Holding time fixed as size grows mixes early and saturated regimes. Study discusses finite-size and random-number effects.

## Sample, iterate and render

**Proposed parameter sampler.** Set L=256. Draw seed, deposit t sweeps with t chosen log-uniform in [256,2048], each sweep L sequential events. This pilot samples growth regimes; tag maturity and do not claim stationarity.

Uniformly sample an index for each particle and update only that column; maintain unbounded integer heights. After t sweeps subtract average height and draw a single polyline of h_i versus i; uniformly scale vertical coordinates by fixed factor 2 for every sample. Center vertically.

```text
h = zeros(L)
repeat L*t: i = uniform_column(); h[i] = max(h[i-1],h[i]+1,h[i+1]) with periodic neighbors
return stroke(columns,2*(h-mean(h)))
```

[Shared pixel, seeding and normalization conventions](../coding-agent/rendering_conventions.md)

## Acceptance tests

All numeric acceptance cutoffs below are **proposed**. Compute on the native observable or final render as indicated.

Curve gate C using span override y≥.06N; standard deviation of raw heights ≥2; fit positive second-order structure-function slope over lags 2,4,8,16. Require at least 8 distinct integer heights.

**C** — Curve mask: coverage 0.002–0.48, larger span ≥0.45N, smaller ≥0.12N unless the spec overrides it. Keep 4/8 adjacency explicit.

## Scaling and computational cost

Study discusses KPZ scaling and finite-size departures from a stationary roughness exponent 1/2. A smooth trace from the mean surface is inappropriate; ensembles at multiple L are needed for exponent estimates.

O(Lt) scalar updates and O(L) memory. Independent replicas parallelize; concurrent neighboring drops change the process.

## Within-class variation and capacity

Spatial translation and reflection preserve the periodic rule; gravity fixes the vertical axis. Typical estimate 100–1,000 visible profiles from independent height histories; matched 1D random rough profiles may be indistinguishable at low resolution.

Capacity is an unmeasured planning estimate at 256 px. Count independent parents after the duplicate protocol. Presets, equivalent programs and views of one parent share a split.

## Evidence and implementations

[DSouza1998_BallisticDeposition](../literature/ballistic-interface/DSouza1998_BallisticDeposition.md), [Barabasi1995_SurfaceGrowth](../literature/ballistic-interface/Barabasi1995_SurfaceGrowth.md), [Meakin1991_FractalAggregates](../literature/ballistic-interface/Meakin1991_FractalAggregates.md)

No separately licensed full reference implementation verified for this profile. Use the recurrence and numeric fixtures below as a clean implementation specification.

**Claim provenance.** Source-identified recurrences and primary observations are `verified-primary`; review-sourced estimates are `secondary-only`. The corpus sampler, thresholds, implementation specialization, cost, capacity and label ownership are `inference`. The rigor tag describes the mathematical target or the stated screening tier; the properties paragraph limits its scope.
