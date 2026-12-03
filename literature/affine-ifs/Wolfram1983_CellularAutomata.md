# Statistical mechanics of cellular automata

Stephen Wolfram (1983). Statistical mechanics of cellular automata. Reviews of Modern Physics 55, 601–644.

[Source](https://content.wolfram.com/sw-publications/2020/08/statistical-mechanics-cellular-automata.pdf) · [DOI](https://doi.org/10.1103/RevModPhys.55.601)

**Access** — public author, institution or proceedings copy. PDF archived here: yes — [Wolfram1983_CellularAutomata.pdf](Wolfram1983_CellularAutomata.pdf).

## Contribution and location

§2, Figs. 3, 5, 6. Rule 90 XORs its neighbors. Rule 150 also XORs the current cell. Figs. 5 and 6 distinguish the single-seed limiting triangles with dimensions log₂3 and log₂(1+√5).

$$
s_{t+1}(x)=s_t(x-1)\oplus s_t(x)\oplus s_t(x+1).
$$

Wolfram §2, Fig. 6, rewritten index notation. s_t(x)∈{0,1} is cell x at integer step t; ⊕ denotes XOR. The output is a stack of successive rows.

## Scope, conditions and limitations

Source comparisons require specified initial states. Multiple sparse seeds superpose modulo two; arbitrary backgrounds do not reproduce the single-seed geometry.

**Confidence** — verified-primary for the cited contribution. Corpus samplers and image cutoffs are inference. A numeric range or dimension absent from this note is unverified in this source review.

**Used for** — affine-ifs, additive-cellular-automata.
