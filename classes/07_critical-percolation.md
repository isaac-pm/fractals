# 07 · Critical site-percolation clusters

**Status** — candidate · **Rigor** — statistical · **Observable and boundary** — Bernoulli percolation on the square lattice. Connected mass at fixed occupation is distinct from independent recursive thinning and from priority-based invasion. Static versus invasion overlap is a high-priority test.

## Governing rule

$$
X_v=\mathbf1\{U_v<p\},\qquad C_*=\arg\max_{C\in{\cal C}_4(X)}|C|.
$$

Rewritten Bernoulli version of Newman–Ziff pp. 4104–05. U_v are independent Uniform[0,1), p the occupation probability, C₄ the four-neighbor occupied components, C_* a largest component, |C| site count.

**Published domain and degeneracies.** p∈[0,1]. On the square site lattice the authors estimate p_c=0.59274621(13). That number changes with lattice and site versus bond occupation.

## Sample, iterate and render

**Proposed parameter sampler.** Fix p=.59274621 and N=256; seed supplies variation. Generate an open-boundary square, no wrap, and break largest-component ties by lexicographically smallest occupied coordinate.

Draw occupancy; label components by flood fill or union–find; render only C_* on the original square. Keep the full mask for auditing. No spanning condition unless a separate conditional stratum is recorded.

```text
X = uniform_array(N,N) < p
labels = components4(X, wrap=false)
return mask(largest_component(labels))
```

[Shared pixel, seeding and normalization conventions](../coding-agent/rendering_conventions.md)

## Acceptance tests

All numeric acceptance cutoffs below are **proposed**. Compute on the native observable or final render as indicated.

Support gate S with span measured before fitting; one four-connected component; largest cluster spans ≥.45N in at least one axis. Track the acceptance bias by retaining original size/spanning histograms.

**S** — Binary support on the final N×N canvas: occupancy 0.005–0.90, larger bounding-box side ≥0.45N and smaller ≥0.12N. Threshold binary antialias coverage at 0.5; connectivity on the native mask.

## Scaling and computational cost

Critical clusters have ensemble mass scaling; expected 2D mass exponent 91/48 (review). At finite N a particular cluster may have a very different fitted slope. A hull or accessible perimeter carries other exponents.

O(N²) expected for flood fill, union–find near linear; GPU connected-components algorithms or batch parallelism.

## Within-class variation and capacity

Fresh occupancy fields supply parents. D4 preserves the square-lattice law. Tight zoom can lose cluster context. Estimate 1,000–10,000 parents: independent macroscopic holes and necks in large samples; record how span selection narrows spread.

Capacity is an unmeasured planning estimate at 256 px. Count independent parents after the duplicate protocol. Presets, equivalent programs and views of one parent share a split.

## Evidence and implementations

[Newman2000_Percolation](../literature/critical-percolation/Newman2000_Percolation.md), [Saberi2015_PercolationReview](../literature/critical-percolation/Saberi2015_PercolationReview.md), [Newman2001_PercolationCode](../literature/critical-percolation/Newman2001_PercolationCode.md)

C implementation of random-order sampling and weighted union. [Newman2001_PercolationCode](../literature/critical-percolation/Newman2001_PercolationCode.md).

**Claim provenance.** Source-identified recurrences and primary observations are `verified-primary`; review-sourced estimates are `secondary-only`. The corpus sampler, thresholds, implementation specialization, cost, capacity and label ownership are `inference`. The rigor tag describes the mathematical target or the stated screening tier; the properties paragraph limits its scope.

**Pilot decision.** Keep the generator ID. In the matched mass-mask training manifest, pool static and invasion percolation under one observational label pending independent replication at other sizes. [Measured pair comparison](../analysis/distinguishability.md)
