# Implementation brief

Build a 2D binary/grayscale pre-training corpus in which each supervised label identifies a governing mechanism family. Retain within-class variety using independent parents. Equivalent supports from different programs share a label and parent fixture. Store variants, source keys, observables and views as metadata.

## First build

Implement the first six generators below with a common manifest and renderer. Use the additive-CA generator to verify both the Rule 150 population fixture and the Rule 90/Pascal equivalence, keeping the gasket owned by affine IFS. Before scaling the output count, confirm that the model receives meaningful within-label variation.

1. [Additive cellular-automaton spacetime](../classes/29_additive-cellular-automata.md) — candidate.
2. [Recursive fractal percolation](../classes/02_recursive-percolation.md) — candidate.
3. [Conservative multiplicative mass cascade](../classes/05_multiplicative-cascade.md) — candidate.
4. [Classical Weierstrass graph](../classes/03_weierstrass-graph.md) — candidate.
5. [Critical site-percolation clusters](../classes/07_critical-percolation.md) — candidate.
6. [Planar Brownian trace](../classes/04_brownian-trace.md) — candidate.
7. [Directed coalescing drainage network](../classes/06_directed-drainage.md) — candidate.
8. [Affine iterated function systems](../classes/01_affine-ifs.md) — candidate.
9. [Graph-directed similarity sets](../classes/13_graph-directed-ifs.md) — candidate.
10. [Bracketed branching grammars](../classes/10_branching-grammar.md) — candidate.
11. [Quadratic complex escape sets](../classes/08_quadratic-escape.md) — candidate.
12. [Polynomial Newton basin boundaries](../classes/09_newton-basins.md) — candidate.
13. [Hénon quadratic folding map](../classes/11_henon-map.md) — candidate.
14. [Apollonian circle packings](../classes/14_apollonian-packing.md) — candidate.
15. [Fractional Brownian height fields](../classes/17_fractional-brownian-field.md) — candidate.
16. [Symmetric Lévy-flight ranges](../classes/21_levy-flight.md) — candidate.
17. [Invasion percolation](../classes/15_invasion-percolation.md) — candidate.
18. [Ballistic deposition interfaces](../classes/16_ballistic-interface.md) — candidate.
19. [Critical Ising spin clusters](../classes/18_critical-ising.md) — candidate.
20. [Chordal Schramm–Loewner traces](../classes/19_loewner-trace.md) — candidate.
21. [Harmonic-measure aggregation](../classes/20_laplacian-growth.md) — candidate.
22. [Optimal channel networks](../classes/22_optimal-drainage.md) — candidate.
23. [Nonlinear iterated-function flames](../classes/12_nonlinear-flame.md) — provisional.
24. [Finite-octave gradient noise](../classes/26_octave-gradient-noise.md) — provisional.
25. [Lorenz flow in planar projection](../classes/23_projection-lorenz.md) — provisional.
26. [Abelian sandpile patch patterns](../classes/24_sandpile-pattern.md) — provisional.
27. [Hexagonal snow-crystal growth](../classes/25_hexagonal-snow.md) — provisional.
28. [Gray–Scott reaction–diffusion](../classes/27_reaction-diffusion.md) — control.
29. [Space-colonization leaf venation](../classes/28_leaf-venation.md) — control.

## Pipeline and contract

1. Sample parent geometry, physical seed and rendering substream using the [reproducibility conventions](rendering_conventions.md). Keep a canonical parameter representation. Split ancestor families by parent and parameter neighborhood.
2. Render a raw observable plus a normalized grayscale frame. Verify model-specific invariants (mass, boundedness, conservation, membership or tangency). Apply proposed measurement gates and record rejection reasons. Calibration results must precede use of a threshold as a production gate.
3. Apply only class-permitted augmentations to validated parents. Revalidate clipping, coverage and connectivity. Save validation failures with attempted parameters; apply the documented retry budget.
4. Deduplicate exact content, named constructions, and perceptually confusable parents. Collapse related components before final split assignment. Refuse duplicate parent IDs with different contents; version the generator instead.
5. Store lossless image, manifest and native observable statistics. Balance parent counts when comparing mechanisms. Store provisional/control labels separately in the manifest and allow opt-in experiments. Parameter prototypes are secondary IDs, not the target.
6. Evaluate pairwise and multiclass probes on new parents, with nuisance-only baselines and held-out renderers. Escalate pairs with a between/within distance ratio ≤1.2 or lower accuracy bound ≤.65. The matched static/invasion mass-mask pilot attained 61.9% with 11 descriptors. Default to one observational label for that pair in a pilot training manifest, retaining both underlying generator IDs. The 21-label working scenario follows from that one pooling choice. Record actual counts after merges.

## Risks that affect implementation

A point histogram and a support mask give different answers even for one fixed orbit. Hold the observable constant during equivalence tests. A single parameter pair may give one recognizable parent regardless of seed (Hénon is the clearest example). Exact finite-depth recurrences can still rasterize to white rectangles. For projected flows and scalar fields distinguish full-state or graph dimension from what the image encodes. Training transfer and label identifiability need separate experiments.

[Machine-readable records](../catalogue/catalogue.yaml) · [All acceptance rules](../analysis/validity_filters.md) · [Nearest-class comparisons](../analysis/distinguishability.md) · [Count scenarios](../analysis/class_count_estimate.md) · [Evidence gaps](../open_questions.md)
