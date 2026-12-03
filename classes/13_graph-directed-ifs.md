# 13 · Graph-directed similarity sets

**Status** — candidate · **Rigor** — exact · **Observable and boundary** — Recurrent IFS, graph-directed construction. Current state restricts which copies can follow; if the restrictions have identical geometric effect, collapse to affine IFS.

## Governing rule

$$
K_i=\bigcup_{(i,j)\in G}T_{i,j}(K_j).
$$

Mauldin–Williams Thm. 1 Eq. (3). G is the directed graph of admissible transitions, K_i the compact component at state i, T_i,j the edge contraction into the i-domain. Use the following finite-state, edge-labelled specialization.

**Published domain and degeneracies.** Finite graph, positive similarity ratios <1, compatible nonoverlapping interiors. For irreducible graph, dimension s solves spectral radius ρ(A_s)=1 with entries summing edge ratios raised to s. Equal unrestricted rows can erase state dependence.

## Sample, iterate and render

**Proposed parameter sampler.** Use lattice of four quadrants labelled 0,1,2,3 in row-major order. States A,B. A has child digits {0,1,3} leading respectively to {A,B,A}; B has {0,2} leading to {B,A}. Apply a random permutation of digit names separately in each row; optionally add one unused B digit leading to B. Retain topology and perms as parent. For comparison, the two rows occupy the common unit-square frame. Child interiors are disjoint within each row.

Start at (A,unit square). Follow allowed digit edges, compose half-size quadrant transforms from outside inward. At depth 8 fill each live pixel; display component A only. Record counts by end state. Multiple edges between two states use distinct digits and may equivalently be encoded with additional states.

```text
nodes = [(A,unit_square)]
repeat 8: nodes = [(j, quadrant(q,d)) for (i,q) in nodes for (d,j) in outgoing[i]]
return union_of_boxes(nodes)
```

[Shared pixel, seeding and normalization conventions](../coding-agent/rendering_conventions.md)

## Acceptance tests

All numeric acceptance cutoffs below are **proposed**. Compute on the native observable or final render as indicated.

Support gate S; density in at least two first-level cells, two different depth-two masks after orientation-preserving digit alignment. Reject affine replay if a fixed digit mask repeated at every node reproduces output (or maximum aligned IoU≥.94).

**S** — Binary support on the final N×N canvas: occupancy 0.005–0.90, larger bounding-box side ≥0.45N and smaller ≥0.12N. Threshold binary antialias coverage at 0.5; connectivity on the native mask.

## Scaling and computational cost

Exact graph recursion, separated interiors. For unmodified adjacency ((2,1),(1,1)), dimension is log₂((3+sqrt(5))/2); extra B self-edge changes the spectral radius.

O(number of visited nodes), at most O(4^g) for depth g. Batch node expansion by depth on GPU; a digit lookup per pixel is an alternative.

## Within-class variation and capacity

Compatibility and digit assignment change repeated neighborhoods. D4 of whole support preserves equivalence. Estimate 10–100 after quotienting permutations and symmetry; this small grammar can exhaust its recognizable forms. Test against affine mixtures before assigning a training label.

Capacity is an unmeasured planning estimate at 256 px. Count independent parents after the duplicate protocol. Presets, equivalent programs and views of one parent share a split.

## Evidence and implementations

[Mauldin1988_GraphDirected](../literature/graph-directed-ifs/Mauldin1988_GraphDirected.md), [Hutchinson1981_SelfSimilarity](../literature/affine-ifs/Hutchinson1981_SelfSimilarity.md), [Falconer2003_FractalGeometry](../literature/recursive-percolation/Falconer2003_FractalGeometry.md)

No separately licensed full reference implementation verified for this profile. Use the recurrence and numeric fixtures below as a clean implementation specification.

**Claim provenance.** Source-identified recurrences and primary observations are `verified-primary`; review-sourced estimates are `secondary-only`. The corpus sampler, thresholds, implementation specialization, cost, capacity and label ownership are `inference`. The rigor tag describes the mathematical target or the stated screening tier; the properties paragraph limits its scope.
