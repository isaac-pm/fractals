# 29 · Additive cellular-automaton spacetime

**Status** — candidate · **Rigor** — exact · **Observable and boundary** — Rule 150, trinomial coefficient parity. The modulo-two sum includes the current site. Rule 90 omits it and the single-seed gasket is assigned to affine IFS.

## Governing rule

$$
s_{t+1}(x)=s_t(x-1)\oplus s_t(x)\oplus s_t(x+1).
$$

Wolfram §2, Fig. 6, rewritten index notation. s_t(x)∈{0,1} is cell x at integer step t; ⊕ denotes XOR. The output is a stack of successive rows.

**Published domain and degeneracies.** Infinite zero exterior or a finite lattice wide enough to avoid wrap. The published dimension concerns the single-site large-time construction. Periodic background, random full first rows and toroidal wrap are separate regimes.

## Sample, iterate and render

**Proposed parameter sampler.** Generate 256 time rows on 1025 columns centered at zero, starting either from one central site or 2–6 sites at distinct positions in [−48,48], always including center. Initially all other sites zero. Sparse multisite patterns are XOR superpositions, not new classes.

Save initial row; synchronously apply displayed XOR rule 255 times with zero exterior and save each row. Find occupied bounding box over spacetime, render cells with equal aspect and pad to square. For single seed the first four population counts must be 1,3,3,5.

```text
row = sparse_seed(); save(row)
repeat 255: row = left_zero(row) XOR row XOR right_zero(row); save(row)
return fit_spacetime_image(rows)
```

[Shared pixel, seeding and normalization conventions](../coding-agent/rendering_conventions.md)

## Acceptance tests

All numeric acceptance cutoffs below are **proposed**. Compute on the native observable or final render as indicated.

Support gate S; compare entire evolution against one-step recurrence; single-seed box slope near log₂(1+sqrt(5)) within .20 across available scales. Reject multisite shapes whose aligned 128² mask has IoU>.94 with a registered gasket.

**S** — Binary support on the final N×N canvas: occupancy 0.005–0.90, larger bounding-box side ≥0.45N and smaller ≥0.12N. Threshold binary antialias coverage at 0.5; connectivity on the native mask.

## Scaling and computational cost

Single seed has exact recursive limit of dimension log₂(1+sqrt(5))≈1.694, distinct from log₂3 for Rule 90. No separate theorem is assumed for every sparse superposition.

O(TW) bit operations or O(TW/wordsize) using packed XOR shifts; row barrier per time step, independent cells or words on GPU.

## Within-class variation and capacity

Relative seed separation changes interference. Mirror and translate the seed without changing the law; reversing time is not an invariance. Estimate 1 canonical single-seed parent and 30–300 sparse-parent shapes at 256 px after quotienting reflections and near-collisions.

Capacity is an unmeasured planning estimate at 256 px. Count independent parents after the duplicate protocol. Presets, equivalent programs and views of one parent share a split.

## Evidence and implementations

[Wolfram1983_CellularAutomata](../literature/affine-ifs/Wolfram1983_CellularAutomata.md), [Antunes2026_CellPyLib](../literature/additive-cellular-automata/Antunes2026_CellPyLib.md), [Peitgen2004_ChaosFractals](../literature/affine-ifs/Peitgen2004_ChaosFractals.md)

Elementary CA implementation, Apache-2.0 license. [Antunes2026_CellPyLib](../literature/additive-cellular-automata/Antunes2026_CellPyLib.md).

**Claim provenance.** Source-identified recurrences and primary observations are `verified-primary`; review-sourced estimates are `secondary-only`. The corpus sampler, thresholds, implementation specialization, cost, capacity and label ownership are `inference`. The rigor tag describes the mathematical target or the stated screening tier; the properties paragraph limits its scope.
