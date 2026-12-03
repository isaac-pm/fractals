# 10 · Bracketed branching grammars

**Status** — candidate · **Rigor** — exact · **Observable and boundary** — Deterministic and stochastic bracketed L-systems. Stack restoration makes branching botanical topology explicit. Unbranched strings reproducing an affine fixture belong to that fixture.

## Governing rule

$$
F\ \longrightarrow\ F[+F]F[-F]F .
$$

Prusinkiewicz–Lindenmayer Fig. 1.24a. F advances and draws one internode, + and − turn by opposite angles δ, brackets save and restore position and heading. Axiom F; replacement is parallel.

**Published domain and degeneracies.** Fig. 1.24a uses five derivations and δ=25.7°. Repeated trunk geometry has three inline F steps and two side shoots per replacement. Coincident or near-parallel shoots become degenerate near δ=0.

## Sample, iterate and render

**Proposed parameter sampler.** Equal profile choice between Fig. 1.24a and 1.24b (replacement F[+F]F[-F][F], δ=20° in the book). Draw δ uniformly 15°–42° and integer depth 3–6. Optional stochastic stratum: at each F choose a or b with a parent probability .2–.8; record as an inferred sampler.

Expand from axiom F to depth; stream terminal symbols with a stack. Start at origin pointing up, unit segment length. Record all segments, then fit uniformly with margin and rasterize; remove duplicated overlapping segments before degree tests.

```text
stream = expand_parallel(axiom, rules, depth)
for token in stream: F -> draw_forward; '+'/'-' -> turn; '[' -> push_pose; ']' -> restore_pose
return stroke(all_segments)
```

[Shared pixel, seeding and normalization conventions](../coding-agent/rendering_conventions.md)

## Acceptance tests

All numeric acceptance cutoffs below are **proposed**. Compute on the native observable or final render as indicated.

Curve gate C; ≥8 distinct branch junctions, ≥8 terminal tips, max depth of turtle stack ≥2, and transverse span ≥.15 of total height in the unrotated frame.

**C** — Curve mask: coverage 0.002–0.48, larger span ≥0.45N, smaller ≥0.12N unless the spec overrides it. Keep 4/8 adjacency explicit.

## Scaling and computational cost

Fixed single productions recursively generate scaled component shapes when trunk length is renormalized (inference). Exact tag is for deterministic fixed geometry; stochastic mixing is a candidate statistical profile. No universal noninteger dimension follows from the grammar or topology alone.

O(5^g) symbols for five F successors and g generations, O(g) streamed recursion. CPU turtle is simple; batch independent plants on GPU.

## Within-class variation and capacity

Branch angle and production choices alter angles and subtree imbalance. Rigid rotations are image augmentations; a vertical tropism would privilege up. Estimate 20–80 deterministic parents plus 100–1,000 stochastic parents if the latter pass scaling tests. Depth variants alone share ancestry.

Capacity is an unmeasured planning estimate at 256 px. Count independent parents after the duplicate protocol. Presets, equivalent programs and views of one parent share a split.

## Evidence and implementations

[Prusinkiewicz1990_AlgorithmicBeauty](../literature/branching-grammar/Prusinkiewicz1990_AlgorithmicBeauty.md), [OpenAlea2026_LPy](../literature/branching-grammar/OpenAlea2026_LPy.md)

L-system interpreter and turtle implementation. README specifies CeCILL licensing. [OpenAlea2026_LPy](../literature/branching-grammar/OpenAlea2026_LPy.md).

**Claim provenance.** Source-identified recurrences and primary observations are `verified-primary`; review-sourced estimates are `secondary-only`. The corpus sampler, thresholds, implementation specialization, cost, capacity and label ownership are `inference`. The rigor tag describes the mathematical target or the stated screening tier; the properties paragraph limits its scope.
