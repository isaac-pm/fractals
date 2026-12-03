# Spec issues, ambiguities and implementation decisions

Scope: Phase 1 (29, 02, 05 and the shared pipeline), the Phase‑1 review changes, and
Phase 2 (all 22 candidate classes). Each entry gives:

- what the spec says;
- what is ambiguous or contradictory;
- what the code does now;
- where the behaviour can be changed.

Nothing here was resolved silently. All numbers are from `runs/final`, the final
campaign on Kabré (512 parents per class, 2 views per parent, master seed 0, 256 px,
thresholds `thr-0d9e0deb3814`; scripts in `hpc/`), unless stated otherwise. For
classes 01–19 the numbers match the earlier local run `runs/p2` (since deleted); 20–22 never finished there. **Status tags:** OPEN, RESOLVED (by the review or a code change),
DECISION (my choice, can be changed), NEEDS-DECISION (blocked on you).

---------------------------------------------------------------------------------
## Summary of what needs a decision

| # | Item | Why |
|---|---|---|
| S‑1 | Shortcut baseline: accuracy is measured in Phase 3; fixes not applied | The framing table (below) shows strong class-level differences in margins and fill |
| 08-1 | 08 rejects 53.8 % (Julia stratum 61 %) | Above the 50 % limit; the sampler draws many c with quasi-circle or dust Julia sets |
| 15-2 | 15 rejects 58.6 % on `S.bbox_long` | The spec's target radius 75–110 conflicts with gate S's 0.45 N bounding box |
| 13-1 | 13 has **19 distinct parents** out of 512 | Grammar capacity is exhausted. The spec says "10–100", so this is expected, but the label is very thin |
| 11-2 | 11 has 280 distinct parents in 32 split groups; 14 has 321 in 25 groups | Very low visual variety (spec capacity 10–60 for 11) |
| 06-1 | 06 thresholds 8–48 draw a near-solid network | The spec's wish to "expose major channels" is not met under its own threshold range |
| 06-2 | 06 two-resolution check fails on MAD with fixed 1-px strokes | Convention ambiguity: is stroke width fixed in output pixels or in model units? |
| 20-3 | 20 rejects 85.4 % (DBM 92 %), all on `S.bbox_long` | The spec's DBM stop radius 60 gives a bounding box of at most ~120 px against gate S's 115 px; costs 5.6 h of the campaign's compute |
| 21-1 | 21 has 104 of 1024 views flagged `nearly_empty` | Heavy-tailed α < 1.43 stretch the 0.5–99.5 % box, so the endpoint cloud is sparse |

---------------------------------------------------------------------------------
## Shared / pipeline

### G1 · Seed contract — DECISION
*Conventions*: a child seed is SHA-256 over `[version, master_seed, class_slug, parent_index, attempt, purpose]`.
*Task*: every image must be reproducible from `(class_id, parent_seed, view_seed)`.

- `parent_seed` is that formula with purpose `"parent"`.
- The substreams (`params`, `physics`, `render`, `augment`, `diagnostic`) and `view_seed` reuse the formula with `master_seed` replaced by the parent seed's hex.
- `pipeline.regenerate(slug, parent_seed, params, view_seed)` rebuilds any image (tested).
- `params_json` (which includes the stratum, G4) is part of the contract.

### G2 · Gate L accepted smooth solids — RESOLVED (review item 4)
The slope window alone gave slope 1.96 on a full canvas and 1.88 on a filled disk.
Gate L now also requires:

- (a) canvas fill ≤ `L.max_canvas_fill` = 0.85;
- (b) a convex-hull gap test: at ≥ `hull_gap_min_sizes` = 2 box sizes (each with ≥ 4 boxes inside the hull), the fraction of empty boxes fully inside the support's convex hull must be ≥ `hull_gap_min_frac` = 0.05.

All three thresholds are **proposed**. `test_validity_filters.py` requires a fail on a full canvas, a filled disk, a filled square, and a filled square with one small hole. The carpet and gasket fixtures still pass. Reason codes are `L.scaling`, `L.fill_cap` and `L.hull_gaps`.

For 08 and 09, L is applied to the extracted boundary, not the filled set (reason prefix `L_boundary`).

### G3 · Nearest sampling when the lattice is finer than the canvas — OPEN (narrowed)
At N = 128, a 256-cell lattice is nearest-subsampled, which is lossy. Recursive percolation at 128 stays a strict xfail. All 256 px renders are now integer px per cell or exact lattice crops (29, 02, 06, 07, 13, 15, 18). The exception is **22**: 96 cells drawn as segments, 2.67 px per cell; see 22-1.

### G4 · Retries vs "never silently replace a hard regime" — DECISION
Each parent index draws a coarse stratum once, from an attempt-independent seed. Retries redraw parameters and physics inside the stratum. Strata that use up 100 attempts are reported as exhausted and never back-filled. Phase 2: **no stratum was exhausted in any class.**

Stratum bins (5 or 4 per continuous range, or the spec's own profiles) are my choice. They are listed per class in each report's `by_stratum`.

### G5 · Consistency and degeneracy-audit thresholds are mine — DECISION (proposed)
These live in `thresholds.yaml` as `consistency` and `audit`:

- two-resolution check: 64² block means, MAD ≤ 0.06, corr ≥ 0.90;
- degeneracy audit: fg > 0.85, fg < 0.01, uniform block > 25 %, fewer than 3 grey levels.

### G6 · Dedup verification is not calibrated — OPEN
pHash ≤ 6/64 triggers, then IoU ≥ .94 or SSIM ≥ .97 verifies. Protocol step 7, calibration on 200 hand-rated hard pairs, has not been done. Hénon (11) and Apollonian (14) are where it matters most: 232 and 190 verified pairs respectively.

### G7 · Split assignment — DECISION
Split groups are formed in three steps:

- Dedup components (exact plus verified near-duplicates) are first unioned with the class's `split_key` parameter neighbourhood.
- Split = SHA-256 of the group key, 80/10/10.
- `split_key` neighbourhoods are my bin widths:
  - 03: (b, D bin 0.05)
  - 08: c bin 0.05 (Julia) or centre bin 0.1 (parameter plane)
  - 10: profile, depth, δ bin
  - 11: a/b bins 0.01
  - 14: min(s, 1−s) bin 0.01

Held-out *parameter blocks* (protocol step 1) are not a split mode yet.

### G8 · Random-number generators inside numba kernels — DECISION
The conventions name NumPy PCG64 as the reference generator.

- Pre-drawn streams (chaos-game indices, BD columns, invasion thresholds) are drawn from PCG64.
- Open-ended loops (walker DLA, Wolff clusters, OCN proposals) use numba's internal MT19937, seeded from one 31-bit integer drawn from the parent's PCG64 physics stream. That seed is recorded.

Determinism holds per platform and numba version. The manifest's `rng_json` records the scheme.

### G9 · GPU backend (08, 09) — DECISION
CuPy is used when available. Every accepted 08/09 parent records `backend = cupy-14.2.0` in `acceptance_json` (986 and 1024 rows).

- GPU classes run in at most 2 *spawned* worker processes, because CUDA cannot be initialised in a forked child.
- `FRACTALGEN_GPU=0` forces NumPy. Determinism is guaranteed per backend only (conventions: "do determinism tests on the same backend").
- A float64 cross-backend check is not done. Boundary pixels could differ in the last ulp.

### G10 · Framing audit (review item 3) — OPEN, feeds S‑1
For every view, the audit records empty margins (rows and columns before the first foreground pixel on each side), whether the support touches all four edges, and η² of the margin area against the stratum. No class has padding that depends on a parameter. After the review, the M = 3 crop (02) and CA windows (29) touch the edges like the other lattice classes.

The remaining η² > 0.5 cases are physical, not padding:

- **06** (η² 0.87): at higher area thresholds the top rows have no channels yet (A ≈ 1 near the top). The empty strip grows with the threshold.
- **01** (0.56): the triangle profile has a large empty corner by construction.
- **08** (0.64): Julia views are whole sets in a 3.2-wide window; parameter-plane views are zooms that cross the frame.
- **20** (0.51): DBM clusters stop at radius 60, while walker clusters reach radius 90, so the margin follows the profile (see 20-3).

Mean empty-margin area per class, sorted:

| class | margin area | touches all 4 edges | η² vs stratum |
|---|---:|---:|---:|
| 17 fBm, 05 cascade, 18 Ising | 0.00 | 1.00 | — |
| 09 Newton | 0.01 | 0.91 | 0.25 |
| 29 CA | 0.01 | 0.96 | 0.00 |
| 06 drainage | 0.03 | 0.00 | 0.87 |
| 13 GD-IFS | 0.03 | 0.89 | 0.00 |
| 02 rec. percolation | 0.04 | 0.84 | 0.18 |
| 22 OCN | 0.07 | 0.00 | 0.00 |
| 03 Weierstrass | 0.09 | 0.00 | 0.01 |
| 14 Apollonian | 0.16 | 0.00 | — |
| 01 affine IFS | 0.21 | 0.00 | 0.56 |
| 07 crit. percolation | 0.21 | 0.31 | 0.00 |
| 08 escape | 0.35 | 0.03 | 0.64 |
| 04 Brownian | 0.39 | 0.00 | 0.00 |
| 21 Lévy flight | 0.42 | 0.00 | 0.03 |
| 19 SLE | 0.46 | 0.00 | 0.03 |
| 10 L-system | 0.56 | 0.00 | 0.13 |
| 16 ballistic | 0.71 | 0.00 | 0.01 |
| 11 Hénon | 0.75 | 0.00 | 0.11 |
| 20 Laplacian growth | 0.79 | 0.00 | 0.51 |
| 15 invasion | 0.79 | 0.00 | 0.09 |

Margins range from 0 (full-field textures) to 0.8 (small centred objects). Margin alone almost certainly separates some groups of classes. The conventions already flag this ("margins and centering are possible label shortcuts").

### S‑1 · Shortcut baseline (review item 5) — BUILT, runs in Phase 3
`python -m fractalgen.analysis.shortcut runs/final` uses these features:

- a 16-bin grey histogram;
- fill fraction (≥ 128);
- mean intensity;
- edge density (Sobel > 0.25 of max).

Two classifiers are trained on the `train` split and tested on val+test: balanced logistic regression and 5-NN. Output goes to `reports/shortcut_baseline.json` (balanced accuracy, per-class recall, confusion matrix). Not run yet: per your instruction it runs in Phase 3.

**Proposed fixes (not applied, pending your decision):**

1. random polarity inversion per view;
2. random binarising thresholds on a fraction of grayscale views (05, 17);
3. histogram matching to a shared target;
4. framing matching: random scale and offset for small-object classes so margins overlap across classes, or a framing-matched evaluation set as the conventions suggest;
5. stroke-width jitter.

---------------------------------------------------------------------------------
## 29 · Additive CA (Rule 150)

- **29-1 · Single-seed vs multisite ratio unspecified — DECISION.** Parent 0 is the single-seed parent. The others draw 2–6 sites in [−48, 48].
- **29-2 · Framing — RESOLVED (review item 2).**
  - Images are binary at an integer s ∈ {1, 2, 3} px per cell, sampled per view.
  - A 512-row spacetime diagram (columns 2·(512+48)+3) is simulated.
  - Each view is a random 256-px window: the apex window with probability 0.15, otherwise an interior window lying inside the light cone.
  - Observed apex share is 165/1021 = **16.2 %** (cap 20 %).
  - The two-resolution check is exact: 2 px per cell reduces to 1 px per cell with MAD 0, 0/16 fails.
- **29-3 · Within-class variation — UPDATED.**
  - 69 exact duplicate parents remain: seed sets that are translations or mirrors give the same diagram. That leaves **443 distinct parents** in 443 split groups.
  - With the window views, pHash candidates fell from 8,972 to 291 pairs; none verify.
  - Visually, interior windows are a Rule-150 texture whose look depends weakly on the seed set. I still would not trust 443 as "independent".
- **29-4 · Single-seed box slope.** Native-mask slope 1.668 (target 1.694 ± 0.20; local slopes 1.58 → 1.68). With 512 rows, the Phase‑1 near-miss (1.500) is gone.
- **29-5 · Gasket IoU check.** Computed on the first 256 rows. It never fires on Rule-150 seeds, and a test feeds it a gasket to check that it fires.
- **29-6 · Rows = 512 — DECISION (from the review).** The spec draws 256 steps. 512 rows are needed so that interior 256-px windows at s = 1 exist.
- **29-7 · Other additive rules — NOT ADDED.** The spec names only Rule 150. Rule 90 is owned by 01 (the Sierpinski gasket), so sampling other rules is not allowed under the spec.

## 02 · Recursive fractal percolation

- **02-1 · M = 3 padding — RESOLVED (review item 3).** M = 3 now simulates depth 6 (729 cells) and takes a random 256 × 256 crop at 1 px per cell. This deviates from the spec's depth rule, as directed. Views are random crops plus a D4 op. There is no padding; framing η² vs stratum is 0.18, from sparse supports, not borders.
- **02-2 · Root-children and child-mask interpretation — DECISION** (unchanged; see the code).
- **02-3 · Rejection 14.5 %.** Concentrated in M = 2: strata reject 16–44 %, with p-bin 0 the highest at 44 %. M = 3 rejects 0–9 % and M = 4 0 %. Reasons: root_children 63, child_mask_diversity 34, mass_fraction 22, S 13, extinct 2.
- **02-4 · Extinctions** are logged as rejection rows (`02.extinct`).

## 05 · Multiplicative cascade

- **05-1 · Display ignored p — RESOLVED (review item 1).**
  - (log m)/depth is mapped linearly onto one interval shared by all parents, [log((1−p_max)/2), log(p_max/2)] with p_max from the spec's p range, and clipped outside it.
  - `test_cascade_p_changes_display` checks that p = 0.6 and 0.8 with the same seed render differently.
  - Side effect: mean grey level and contrast now depend on p. That is intended, but it is also a histogram cue (S‑1).
- **05-2 · The τ(q) check is an implementation check** (exact for microcanonical splits).
- **05-3 · Multinomial weights — DECISION (from the review).**
  - Meneveau & Sreenivasan 1991 (p. 41, Eq. 4.4) document a *three-valued* model: M₀ = 0.235, M₁ = 0.119, M₂ = 0.052 with P = 1/8, 3/4, 1/8. It is 3-D (8 offspring) and canonical (mass conserved only on average).
  - The 2-D microcanonical adaptation is a profile `trinomial` with w = {a, b, b, c}, a > b > c, Σ = 1, a ∈ p/2 range, c ∈ (1−p)/2 range, gaps ≥ 0.02. It is chosen per stratum with `trinomial_fraction` = 0.5.
  - The direct Eq. 4.4 transcription is not used: it would be 3-D and canonical, and the spec's d = 2 check then fails. The adaptation is my construction and is marked as such in `params_json` (`profile`).

---------------------------------------------------------------------------------
## Phase 2 classes

### 01 · Affine IFS — 0 % reject; 446 distinct; 59 exact duplicates
- **01-1 · Carpet sub-grids — DECISION.** The spec gives 3×3 or 4×4 carpets plus an optional "genuinely anisotropic" 4×3 variant, with no mixing ratio. I choose the three with equal probability. Exact duplicates (59) are carpets whose kept-cell sets are D4-equivalent. The canonical key catches them before simulation.
- **01-2 · Two-resolution check: 3/16 fail.** MAD 0.061–0.067 vs 0.06. Chaos-game point density halves per pixel at 2N for the sparse dust profile. Borderline; logged only.

### 03 · Weierstrass graph — 0 % reject; 510 distinct; 44 split groups
- **03-1 · Framing — DECISION.** The x-interval maps to full canvas width; y is fitted with the 1.10 margin. This is not an isotropic fit: a graph has no natural aspect.
- **03-2 · Parent = (b, λ).** The spec groups all views of one (b, λ) into one split. Views draw the domain (w, u) and a mirror. The split groups (44) come from the (b, D bin 0.05) neighbourhoods, so the effective capacity is ~44 regimes.

### 04 · Brownian trace — 0.2 % reject (1 × step resolution); 512 distinct
No spec issues. A 1-px stroke on an isotropic fit; margin 0.39.

### 06 · Directed (Scheidegger) drainage — 0 % reject; 512 distinct
- **06-1 · Thresholds 8–48 draw a near-solid network — NEEDS-DECISION.** P(A ≥ a) ~ a^(−1/3), so thresholds 8–48 keep about 27–50 % of sites. The images look like dense hatching, not "major channels". Raising the threshold range (e.g. 64–512) would match the spec's intent, but that changes the spec's sampler, so I haven't.
- **06-2 · Two-resolution check — PARTLY FIXED; convention ambiguity.**
  - `render(n)` used to draw n cells at 1 px per cell, so 2N showed twice the field of view (corr −0.04). It now always draws the spec's 256-cell window at n/256 px per cell (v06.2; 256 px images byte-identical).
  - Correlation is now ≥ 0.997, but MAD is 0.15: strokes are fixed at 1 output px (conventions: "four-subpixel-wide stroke"), so on a dense network coverage halves at 2N.
  - Either stroke width is in output pixels (then this check doesn't apply to dense stroke classes) or in model units (then 2N strokes should be 2 px). Needs a ruling; the check is kept and reported.
- **06-3 · Framing η² 0.87** (G10): a physical empty top strip.

### 07 · Critical site percolation — 0 % reject; 512 distinct
- **07-1 · Ties.** Ties for the largest cluster go to the lexicographically smallest occupied coordinate (tested).
- **07-2 · Pooling.** Pooled with 15 as `percolation-cluster-mass` (pilot label). Use `--separate-percolation` to split them.

### 08 · Quadratic escape sets — **53.8 % reject (> 50 %)**; 512 distinct; 263 groups; GPU
- **08-1 · Julia stratum rejects 61 % — NEEDS-DECISION.**
  - The spec samples c ~ U([−1.4, .35] × [−.75, .75]).
  - c outside M gives Cantor dust: empty boundary, `C.coverage` and `08.unresolved` (≈ 275 each).
  - c deep in the main cardioid gives a quasi-circle that fails the spec's own `08.round` test (perimeter/hull < 1.1; 403 rejects).
  - What survives is concentrated near the boundary of M. Visually, many Julia parents look like a few repeated shapes.
  - Parameter-plane rejects (43 %) are mostly `08.round` (190): zoom windows that show a smooth bulb arc.
  - Options:
    - sample c from the scout's boundary cells, as the parameter plane already does;
    - lower the round cutoff;
    - accept the rate.
- **08-2 · Boundary = one-pixel inner boundary** of the non-escape set at budget 1024, with in-window 4-neighbours only (the conventions' outside-of-window semantics: outside counts as "unknown", not "outside").
- **08-3 · Budget convergence.** Measured as the symmetric mean nearest-edge distance between the 512 and 1024 boundaries (≤ 1.5 px); both come from one pass.
- **08-4 · Parameter-plane dust.** Isolated non-escape pixels near M's filaments render as dots. The spec's observable is the interface, so they are kept.

### 09 · Newton basins — 0 % reject; 512 distinct; GPU
- **09-1 · Two-pixel boundaries.** `label_boundaries` marks both sides of a basin interface, giving 2-px lines, while other curve classes use 1-px strokes. Stroke width is a style cue (S‑1). Marking only the lower-label side would give 1 px; not changed without a decision.
- **09-2 · Fixture.** The square window is mirror-symmetric but not 3-fold symmetric, so the regular-triangle fixture checks that the conjugate basins have equal fractions.

### 10 · Branching grammars — 0 % reject; 446 distinct; 211 groups
- **10-1 · Stochastic stratum share — DECISION.** The spec defines the optional stochastic stratum (q in .2–.8, recorded as inferred) but not how often to use it. I use 1/3 of parents.
- **10-2 · Near-duplicates.** 65 verified near-duplicate pairs, from deterministic profiles with close δ and the same depth. The split key is (profile, depth, δ bin).

### 11 · Hénon map — 6.6 % reject; **280 distinct; 32 groups**
- **11-1 · Observable — DECISION.** Occupied support, not log density (the spec allows either).
- **11-2 · Capacity — NEEDS-DECISION.** The parameter boxes are tiny (a ∈ [1.34, 1.42], b ∈ [.26, .32]). Every attractor looks like the classical horseshoe; 232 verified near-duplicate pairs remain. The spec's own capacity estimate is 10–60. Options:
  - use log-density display for half the views;
  - zoom views of the fold structure;
  - cap parents per class at about 60.
- **11-3 · Divergent orbits** are rejected through `exception.ValueError` ("diverged at step k", 15 cases). This is a reason-code cosmetic only.

### 13 · Graph-directed IFS — 48.4 % reject; **19 distinct parents** (493 exact duplicates)
- **13-1 · Grammar capacity is exhausted — NEEDS-DECISION.**
  - Permuting digit names gives 12 A-rows × 36 B-rows = 432 programs. That is about 54 after D4.
  - `13.depth2_masks` (480 rejects) removes programs that are geometrically affine IFS, and `13.affine_replay` (117) removes those equal to a fixed-mask carpet.
  - 19 remain. The spec anticipates this: "10–100 … this small grammar can exhaust its recognizable forms".
  - With 512 parents requested, 493 are exact repeats, deduplicated to 19 × 2 views = 38 images.
  - The label is valid but thin. Options:
    - keep it with a 19-parent budget;
    - extend the grammar, e.g. a third state (not in the spec, so not done);
    - move the label to provisional.

### 14 · Apollonian packings — 0 % reject; **321 distinct; 25 groups**
- **14-1 · Möbius views not implemented.** Views are rigid rotations and mirrors; Möbius maps would change the visual distribution.
- **14-2 · Low variety.** The one parameter s gives nearly identical packings at 256 px; 190 verified near-duplicate pairs. The split key is min(s, 1−s) bin 0.01.

### 15 · Invasion percolation — **58.6 % reject (> 50 %)**; 512 distinct
- **15-1 · Trapping stratum not implemented.** The spec calls it optional, and the canonical sampler is non-trapping. The trapped fraction is recorded as 0.
- **15-2 · Target radius conflicts with gate S — NEEDS-DECISION.**
  - The spec stops at the first site at radius 75–110.
  - Gate S needs a bounding box ≥ 0.45 N = 115 px on the long side.
  - Invasion clusters are one-sided at small radii, so the bounding box is often < 115.
  - All 724 rejects are `S.bbox_long`; by radius quartile the rejection rate is 74 / 61 / 41 / 20 %.
  - Accepted clusters are therefore biased towards elongated ones. Options:
    - radius 110–128;
    - an S override for this class;
    - accept the bias.
- **15-3 · Framing.** Small centred clusters with 0.79 empty margin: a framing shortcut vs 07 (0.21), its pooled partner. This matters for the 07/15 distinguishability test in Phase 3.

### 16 · Ballistic deposition — 0 % reject; 512 distinct
- **16-1 · `16.clipped` reject added — DECISION.** The spec fixes a vertical gain of 2 px per height unit and does not say what happens if the curve leaves the canvas. I reject clipped interfaces. None occurred.
- **16-2 · Two-resolution check — RESOLVED.** The gain was fixed in output pixels, so the 2N render was a flattened curve (16/16 fails, corr 0.25). It now scales with px per column (v16.2). 0/8 fail, corr ≥ 0.993, and 256 px images are byte-identical.

### 17 · fBm fields — 0.2 % reject (1 × anisotropy); 512 distinct
- **17-1 · Display.** Height-field convention: winsorise at percentiles 1/99. Full-field grayscale like 05 is a histogram cue (S‑1).

### 18 · Critical Ising — 0 % reject; 512 distinct
- **18-1 · Equilibration pilot — OPEN.** The spec requires |ΔE/bond| ≤ 0.03 and |Δ|m|| ≤ 0.03 between ordered and disordered starts after the burn-in. `pilot_equilibration()` is implemented but not yet run; it will run in Phase 3.
- **18-2 · Rendered cluster.** The largest same-spin cluster covers about 70–80 % of the canvas, consistent with |m| ~ L^(−1/8) at T_c. The images look like "white with black islands", which is a fill-fraction cue (S‑1).

### 19 · SLE traces — 0 % reject; 512 distinct
- **19-1 · Refinement check — DECISION.** The coupled 2m refinement uses Brownian-bridge midpoints of the same driver. The curve distance after resampling must be ≤ 0.02 (proposed).

### 20 · Laplacian growth (DLA + DBM) — **85.4 % reject (> 50 %)**; 512 distinct
Profiles: 266 walker-DLA parents and 246 DBM parents. Two-resolution check 0/16 fail (MAD 0); 2 views flagged degenerate.

- **20-1 · DBM cost.** Each step solves the Laplace equation to residual < 1e-6, using a numba CG with warm start on the electrode bounding square. The report gives a mean of 703 s per parent. Nearly all of that is DBM, made worse by 20-3. The class took 5 h 36 m on 36 cores (dribe), against ≤ 4 min for every other class.
- **20-2 · Ensemble doubling check deferred.** The spec asks to compare ensemble branch counts and radial masses when the launch and kill radii double (relative shifts ≤ 10 %). It is an ensemble test, not a per-parent gate, and is not run yet.
- **20-3 · Stop radius conflicts with gate S — NEEDS-DECISION.** All 2,989 rejects are `S.bbox_long`.
  - **DBM:** 2,811 of 3,057 attempts were rejected (92 %), about 12 attempts per accepted parent.
    - The spec fixes the stop radius at 60, so the bounding box is at most about 2R ≈ 120 px. Gate S needs ≥ 0.45 N = 115.2 px.
    - Only clusters that reach R in two opposite directions pass. Rejected DBM clusters have a median `bbox_long` of 104 px and a maximum of 115.
    - The rejection rate does not depend on η (91 / 91 / 93 % across η bins), so the η distribution is not biased. The accepted clusters are biased towards two-sided growth.
  - **Walker:** 178 of 444 attempts were rejected (40 %). The rejection rate by target radius (spec U{48..90}) is 99 % for R < 60, 52 % for 60–69, 6 % for 70–79 and 0 % for R ≥ 80. In effect the accepted radii start near 65.
  - It is the same conflict as 15-2. Options:
    - a DBM stop radius of about 70 (the spec says 60) and a walker range of 64–90. This costs more steps per cluster but far fewer retries;
    - an S override for this class;
    - accept the bias and the cost.

### 21 · Lévy flights — 7.4 % reject; 512 distinct; **104 views `nearly_empty`**
- **21-1 · Sparse frames — NEEDS-DECISION.**
  - 104 of 1,024 views are flagged `nearly_empty` (fill < 1 %). Flagged views are not removed.
  - By α bin (spec α ~ U[1.15, 1.85], 5 bins): 66 of 190 views in bin 0, 28/216 in bin 1, 8/210 in bin 2, 0/204 in bin 3 and 2/204 in bin 4.
  - Heavy tails stretch the 0.5–99.5 % percentile box, so the endpoint histogram becomes a sparse dust.
  - Rejections (38 attempts, 21 % of them in bin 0) are `S.occupancy` failures, sometimes together with `S.bbox_short`, `21.densest_pixel` or `21.components`.
  - Options:
    - a tighter percentile box for low α (this clips more jumps; the clipped fraction is recorded);
    - drawing the path as strokes rather than endpoint bins (the spec says "endpoints only");
    - rejecting views flagged `nearly_empty`.
- **21-2 · Two-resolution check: 1/16 fail.** MAD 0.067 vs 0.06 (corr 0.966). Endpoint density halves per pixel at 2N, as in 01-2. Borderline; logged only.

### 22 · Optimal channel networks — 0.6 % reject; 512 distinct
Rejects: 3 × `22.not_converged`. Two-resolution check 0/16 fail (MAD ≤ 0.040, corr ≥ 0.998). Margin area 0.07; no views flagged degenerate.

- **22-1 · Non-integer rendering — OPEN.** The outlet is at the middle of the bottom edge (row 95, col 48), as specified. But the spec's 96 × 96 lattice drawn on 256 px gives 2.67 px per cell, which is not an integer, so line positions alias. The whole lattice is mapped to the canvas at fixed aspect. A 128-cell lattice (2 px per cell) or a 256 px crop of a larger lattice would avoid this, but both change the spec's sampler.

---------------------------------------------------------------------------------
## Research base

- **R1 · Stale nested copy — RESOLVED.** `fractal-research/` was removed; the top-level files are canonical (your review item 0). The generator reads only the top-level files.
