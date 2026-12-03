# Modeling and visualization of leaf venation patterns

Adam Runions, Martin Fuhrer, Brendan Lane, Pavol Federl, Anne-Gaëlle Rolland-Lagan, Przemysław Prusinkiewicz (2005). Modeling and visualization of leaf venation patterns. ACM Transactions on Graphics 24, 702–711.

[Source](https://algorithmicbotany.org/papers/venation.sig2005.pdf) · [DOI](https://doi.org/10.1145/1073204.1073251)

**Access** — public author, institution or proceedings copy. PDF archived here: yes — [Runions2005_LeafVenation.pdf](Runions2005_LeafVenation.pdf).

## Contribution and location

open venation algorithm and Table 1. Vein nodes compete for auxin sources. Growth direction sums normalized directions toward associated sources; distance-based removal updates the source set.

$$
d_v=\sum_{s\in S(v)}\frac{s-v}{\|s-v\|},\qquad v'=v+\ell\,d_v/\|d_v\| .
$$

Runions et al. §3, open-pattern rule rewritten. S(v) is the set of sources for which vein node v is nearest, s their positions, ℓ segment length; v′ proposed new node. Skip vanishing vectors.

## Scope, conditions and limitations

Open and closed venation require different connectivity rules. The fixed-blade version used for screening omits continuous organ growth and gives no verified fractal dimension.

**Confidence** — verified-primary for the cited contribution. Corpus samplers and image cutoffs are inference. A numeric range or dimension absent from this note is unverified in this source review.

**Used for** — leaf-venation.
