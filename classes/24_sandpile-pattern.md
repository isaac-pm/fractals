# 24 · Abelian sandpile patch patterns

**Status** — provisional · **Rigor** — limited-scale · **Observable and boundary** — Point-source directed sandpile, F-lattice patterns. A stabilized height patchwork is the observable; single-avalanche footprints and event-size distributions describe different questions.

## Governing rule

$$
z_v\gets z_v-2,\quad z_{w_1}\gets z_{w_1}+1,\quad z_{w_2}\gets z_{w_2}+1\quad(z_v\ge2).
$$

Dhar–Sadhu–Chandra p. 1, Fig. 2a (rule rewritten). z_v integer grains at site v, w₁,w₂ its outgoing neighbors. Use horizontal outgoing bonds on even parity, vertical on odd (90° rotation yields the other orientation).

**Published domain and degeneracies.** Source initializes even x+y with 1 grain and odd sites with 0; two in/two out and threshold 2. This differs from the undirected four-neighbor threshold-4 model.

## Sample, iterate and render

**Proposed parameter sampler.** Add integer G log-uniform [1024,32768] at origin on an expandable lattice with checkerboard initial heights. Outlying untouched sites implicitly take background. Select source parity as a separate stratum only.

Queue unstable sites. At pop let k=floor(z/2); send k to each outgoing neighbor and subtract 2k. Enqueue newly unstable sites. Stop on empty queue. Save toppled mask and final heights; inside toppled mask display 1/0 heights, outside background black. Apply fixed 2×2 averaging to expose patch densities as a separate stored observation if requested.

```text
z = implicit_checkerboard(); z[0,0]+=G
while unstable queue nonempty: pop v; k=z[v]//2; z[v]-=2*k; add k to both outgoing neighbors; queue unstable neighbors
return final_heights_within_toppled_mask()
```

[Shared pixel, seeding and normalization conventions](../coding-agent/rendering_conventions.md)

## Acceptance tests

All numeric acceptance cutoffs below are **proposed**. Compute on the native observable or final render as indicated.

Before drawing, conserve added mass relative to initial background and check max height≤1. Require ≥256 toppled sites, ≥3 distinct 4×4 block densities within mask; gate L on patch boundaries after 2×2 averaging. Normalize extent using toppled mask.

**L** — Finite-scale screen on named binary support or feature boundaries: use box sizes 2,4,8,16,32 final pixels, fit log mean occupied boxes vs log reciprocal side over ≥4 consecutive sizes with slope in (1.02,1.98), R²≥.95 and first/last local slopes differing by ≤.4. Log chosen interval in pixels and units. Recheck at 512; this gate can accept smooth textures and reject real fractals. For fields use the named variogram/PSD test instead.

## Scaling and computational cost

For the studied directed background, diameter scales as sqrt(G) and the authors characterize the large-scale proportionate pattern. That law by itself does not prove noninteger dimension of the rendered patch boundaries.

O(queue work) with sparse expanding domain. Abelian stabilization permits batched legal topplings; account for every outgoing transfer.

## Within-class variation and capacity

G changes fine patch structure; normalized macroscopic geometry repeats. D4 with transformed directed bonds is a view transformation. Estimate 3–20 distinct parents after rescaling; abandon standalone label if exact 4×4 density maps saturate.

Capacity is an unmeasured planning estimate at 256 px. Count independent parents after the duplicate protocol. Presets, equivalent programs and views of one parent share a split.

## Evidence and implementations

[Dhar2008_GrowingSandpiles](../literature/sandpile-pattern/Dhar2008_GrowingSandpiles.md), [Dhar1990_SandpileAutomata](../literature/sandpile-pattern/Dhar1990_SandpileAutomata.md), [SageMath2026_Sandpiles](../literature/sandpile-pattern/SageMath2026_Sandpiles.md)

Implements graph sandpiles, including directed graphs. Original Sage code uses GPLv2 or later. [SageMath2026_Sandpiles](../literature/sandpile-pattern/SageMath2026_Sandpiles.md).

**Claim provenance.** Source-identified recurrences and primary observations are `verified-primary`; review-sourced estimates are `secondary-only`. The corpus sampler, thresholds, implementation specialization, cost, capacity and label ownership are `inference`. The rigor tag describes the mathematical target or the stated screening tier; the properties paragraph limits its scope.
