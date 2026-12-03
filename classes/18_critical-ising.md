# 18 · Critical Ising spin clusters

**Status** — candidate · **Rigor** — statistical · **Observable and boundary** — Geometric same-spin domains on the zero-field square lattice. Correlated spin occupation distinguishes the equilibrium ensemble from independent site percolation. FK bonds are a different observable.

## Governing rule

$$
\Pr(s)\propto\exp\!\left(K\sum_{\langle i,j\rangle}s_i s_j\right),\qquad s_i\in\{-1,1\}.
$$

Rewritten equilibrium model of Saberi §II, K=J/(k_BT) is dimensionless inverse temperature, i,j are nearest-neighbor sites, each bond counted once. For isotropic square lattice K_c=log(1+sqrt(2))/2.

**Published domain and degeneracies.** Ferromagnetic J>0, zero applied field. Ordered and disordered regimes away from K_c have finite characteristic scales. Boundary conditions and cluster definition matter.

## Sample, iterate and render

**Proposed parameter sampler.** Hold K=K_c. Use 256² torus, random ± spins. Record independent seeds; initialize pilot chains both ordered and disordered to diagnose equilibration. Samples from one chain share a parent lineage.

Wolff update: choose uniform site, add each unvisited like-spin neighbor with probability 1−exp(−2K) per tested bond, flip whole cluster. Burn at least 200 lattice-equivalent sweeps (cumulative flipped sites/N²); double burn if chains disagree. Extract largest same-spin four-connected cluster on the torus. Display a periodic window and label it with its geometric mass.

```text
repeat Wolff updates until equilibration passes
C = components4_equal_spin(spins, periodic=true)
return mask(largest(C))
```

[Shared pixel, seeding and normalization conventions](../coding-agent/rendering_conventions.md)

## Acceptance tests

All numeric acceptance cutoffs below are **proposed**. Compute on the native observable or final render as indicated.

Support gate S; one component with periodic adjacency, both spin signs present, components measured using all aligned sites regardless of Wolff update bonds. In pilot require absolute differences of ordered-start/disordered-start mean energy per bond and mean |magnetization| ≤.03 after burn; otherwise extend. Use independent chains for stored parents.

**S** — Binary support on the final N×N canvas: occupancy 0.005–0.90, larger bounding-box side ≥0.45N and smaller ≥0.12N. Threshold binary antialias coverage at 0.5; connectivity on the native mask.

## Scaling and computational cost

Saberi measures interface dimension 1.371±.005 at criticality with specified strip boundary conditions. That estimate does not describe the mass mask emitted by this sampler. Compare mass-size slopes across N before accepting a class split.

O(number of visited bonds) per cluster flip; CPU queues suit irregular frontiers. Independent equilibrated chains parallelize.

## Within-class variation and capacity

Independent equilibrium configurations, spin inversion and D4 symmetries. Only configurations count as parents; exchanging the two spin labels supplies no novelty. Estimate 1,000–10,000 parents if macroscopic domains remain recognizable after density matching.

Capacity is an unmeasured planning estimate at 256 px. Count independent parents after the duplicate protocol. Presets, equivalent programs and views of one parent share a split.

## Evidence and implementations

[Saberi2009_IsingClusters](../literature/critical-ising/Saberi2009_IsingClusters.md), [Saberi2015_PercolationReview](../literature/critical-percolation/Saberi2015_PercolationReview.md), [Wolff1989_CollectiveUpdate](../literature/critical-ising/Wolff1989_CollectiveUpdate.md), [Bianchi2026_IsingSoftware](../literature/critical-ising/Bianchi2026_IsingSoftware.md)

Wolff spin simulation, MIT license. [Bianchi2026_IsingSoftware](../literature/critical-ising/Bianchi2026_IsingSoftware.md).

**Claim provenance.** Source-identified recurrences and primary observations are `verified-primary`; review-sourced estimates are `secondary-only`. The corpus sampler, thresholds, implementation specialization, cost, capacity and label ownership are `inference`. The rigor tag describes the mathematical target or the stated screening tier; the properties paragraph limits its scope.
