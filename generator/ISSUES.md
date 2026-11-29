# Spec issues, ambiguities and implementation decisions

Scope: Phase 1 (classes 29, 02, 05 + shared pipeline). Each entry says what the
spec says, what is ambiguous or contradictory, what the code does now, and where it
can be changed. Nothing here was resolved silently. Numbers come from
`runs/phase1` (512 parents/class, master seed 0) unless stated otherwise.

## Shared / pipeline

### G1 · Seed contract: `(class_id, parent_seed, view_seed)` vs the flat SHA-256 formula
*Conventions*: one child seed = SHA-256 over `[version, master_seed, class_slug, parent_index, attempt, purpose]`.
*Task*: every image must be reproducible from `(class_id, parent_seed, view_seed)`.
**Decision**: `parent_seed` is the conventions' formula with purpose `"parent"`. The
substreams (`params`, `physics`, `render`, `augment`, `diagnostic`) and `view_seed`
reuse the same formula, with `master_seed` replaced by the parent seed's hex string.
The parameters are stored in the manifest, and `pipeline.regenerate(slug, parent_seed, params, view_seed)`
rebuilds the image (tested). The parameters also need the attempt-independent
*stratum* (G4), so a bare `(class_id, parent_seed)` without `params_json` is not enough.

### G2 · Gate L accepts smooth solids
With box sizes 2–32 px, four grid offsets and partial boundary boxes (all as
specified), a **completely filled 256² canvas fits slope 1.96** and a filled disk
(r = 100 px) fits 1.88. Both have R² ≈ 1 and pass L's `(1.02, 1.98)` window.
The b/2 offsets add a row and column of partial boxes, which biases every slope
downward. `validity_filters.md` already warns that L "can accept smooth textures",
but this goes further: L cannot reject solid shapes at N = 256. No Phase-1 class
uses L. It matters for 09, 25, 12, 23 and 24 in Phase 2. Options: (a) count only
boxes fully inside the canvas, (b) lower the upper bound, (c) require that a filled
control of the same silhouette fails. *Needs a decision before Phase 2.* Pinned by
`test_box_counting_and_gate_L`.

### G3 · Nearest-neighbour sampling when the native lattice is finer than the canvas
The conventions require nearest-neighbour sampling for categorical grids. When the
native lattice has more cells than the canvas has pixels (CA: about 560 cells across
256 px; any lattice rendered at 128 px), nearest sampling is a lossy, aliased
subsample. Recursive percolation at N = 128 fails the two-resolution check (mean
abs diff 0.08). The cascade at 128 passes. See 29-2 for the 256 px case. A
convergence check "at 128" for a 256-lattice model is therefore ill-posed unless
the model depth is also changed (coupled refinement, which *is* tested for 02 and 05).

### G4 · Retries vs "never silently replace a hard regime"
Rendering conventions: up to 100 attempts per proposed parent, and never replace a
hard regime with an easier one. Specs 02 and 29 say "draw a new parent".
**Decision**: each parent index draws a coarse *stratum* once, from a seed that does
not depend on the attempt (02: M × p-bin; 05: p-bin; 29: number of sites). Retries
redraw parameters *within* the stratum, plus the physics. Strata that hit 100
failures are reported as exhausted and are never back-filled. Stratum bins (5 per
continuous range) are my choice.

### G5 · Thresholds for the consistency check and the degeneracy audit are mine
The two-resolution comparison (64² block means, mean abs diff ≤ 0.06,
corr ≥ 0.90) and the degeneracy audit (fg > 0.85, fg < 0.01, uniform block > 25 %
of the canvas, < 3 levels) are not in the research base. They are in
`config/thresholds.yaml` and marked proposed.

### G6 · Dedup verification is calibrated for nothing yet
pHash ≤ 6/64 → IoU ≥ .94 or SSIM ≥ .97 as specified. Step 7 of the protocol asks
for calibration on 200 hand-rated hard pairs, which has not been done. See 29-3 for
a case where the trigger and the verifier strongly disagree.

### G7 · Split assignment
A dedup component (verified near-duplicates and exact duplicates) is one split
group. Its split comes from SHA-256 of `slug|master_seed|representative parent_id`,
with 80/10/10 as a configurable default. Adding parents can merge components and
move a group's split. The same settings always reproduce the same manifest (tested).
Held-out *parameter blocks* (protocol step 1) are not yet a split mode.

## 29 · Additive CA (Rule 150)

### 29-1 · Single-seed vs multisite mixing ratio unspecified
"Starting either from one central site or 2–6 sites": no probability is given.
The single-seed parent is one canonical image, so sampling it repeatedly only
produces exact duplicates. **Decision**: parent index 0 is the single-seed parent.
All others draw *n* uniformly from {2,…,6} total sites (centre included), with the
other sites distinct in [−48, 48] \ {0}.

### 29-2 · Framing: native spacetime ≈ 607 × 256 cells → 2.2–2.6 cells per pixel, and a 2:1 triangle
"Render cells with equal aspect and pad to square", using the 1.10 fit, puts a
wide triangle in the upper-middle band of every image (fill ≈ 4–8 %). Nearest
sampling (G3) aliases the interference texture: two-resolution correlation has
median 0.94 and minimum 0.87 (1/16 parents fail; strict xfail
`test_two_resolutions_ca_nearest`). An area-coverage renderer (`raster="area"`)
gives corr 0.9999 but produces grey levels, which contradicts "binary mass 0/255".
**Current default: nearest (as specified).** Options: area coverage plus a stored
binary mask; fewer time rows; or a crop.

### 29-3 · Within-class variation looks thin at 256 px (please check the contact sheet)
- All parents share the same triangular silhouette, position and scale. Only the
  interference texture inside changes. Centering and margin are a strong
  label shortcut (conventions, "Coordinates and viewports").
- Of 512 parents, **69 are exact duplicates** after mirror canonicalisation:
  seed sets that are translations or mirrors of each other give the same fitted image.
- **8,972 parent pairs (9 % of all pairs) trigger pHash ≤ 6**, but aliased-mask
  IoU never exceeds 0.62, so none are "verified" near-duplicates. The coarse
  structure is near-identical while the pixel-level masks differ. The dedup
  protocol therefore counts 443 distinct parents. The spec's estimate is 30–300.
  I would not trust 443.
- The brief says: "before scaling the output count, confirm that the model
  receives meaningful within-label variation". For this class I can't confirm it.

### 29-4 · Single-seed box slope passes only narrowly
Measured slope 1.500 at 256 px (local slopes 1.33 → 1.68) vs target 1.694 ± 0.20:
it passes with 0.006 to spare. At 512 px the slope is 1.597. This is a finite-size
bias from a 116-px-tall triangle, not a bug (the Rule 150 recurrence and trinomial
parity are tested exactly).

### 29-5 · "Aligned 128² mask … registered gasket" alignment
The comparison is with the Rule 90 single-seed spacetime under the same fit at
128², taking the max of identity and mirror. Observed IoU with the gasket is
0.06–0.09 for every parent, so this gate never fires for Rule 150 seeds. A test
feeds it a real gasket and checks that it fires.

## 02 · Recursive fractal percolation

### 02-1 · M = 3 lattice (243 cells) does not divide 256 px
Depth = floor(log 256 / log 3) = 5 gives 3⁵ = 243 cells. Nearest sampling makes
13 of the 243 rows and columns 2 px wide. The unit-square viewport is kept as
specified. This is visible as slightly uneven cell sizes.

### 02-2 · "Occupied root children" and "distinct child masks" interpretation
- Root child = one of the M² level-1 cells, counted as occupied if its subtree
  survives to the final depth.
- Child mask at level ℓ = the retention pattern of the M² children of one live
  level-(ℓ−1) cell. At least 2 *distinct non-empty* patterns are required at every
  level 2…depth.

### 02-3 · Rejection is concentrated in M = 2
Overall attempt rejection is 13.7 %. M = 2 strata reject 16–44 % (the highest is
p ∈ [.65,.70], where the expected mass .65⁸ ≈ .032 sits on the 0.03 floor). M = 3
and M = 4 reject ≈ 0 %. Reasons: root children < 3 (63), child-mask diversity (34,
mostly high p with M = 2, where only 4 patterns exist), mass fraction (22),
extinction (2). No stratum is exhausted.

### 02-4 · "Keep the seed and extinction count"
Stored as rejection-log rows with reason `02.extinct`. No separate counter.

## 05 · Multiplicative cascade

### 05-1 · Under the specified display, the image does not depend on p (important)
Every leaf mass is (p/2)^k((1−p)/2)^(8−k), so log m is *affine in k*, where k is the
number of "p" branches on the leaf's path. Winsorising to percentiles 1/99 and
mapping linearly removes the affine factor, so **the 8-bit image is a function of the
arrangement pattern only. Two parents with the same RNG and p = 0.6 vs 0.8 render
identically, ±1 level from rounding** (`test_cascade_display_is_p_invariant`). The
spec asks to "vary p without replacing cluster morphology by contrast alone". Under
this display, p has *no* visual effect at all. It only shows in the raw moments.
The image also has only 7–8 distinct grey levels: k ∈ 0..8, clipped at the
percentiles. Options: fix the display range across parents (e.g. a global log-mass
window, which is the conventions' "fixed-unit audit view"), display m itself, or accept that
variety is arrangement-only.

### 05-2 · τ(q) check is an implementation check, not a statistical test
Each 2×2 split always has the multiset {p/2, p/2, (1−p)/2, (1−p)/2}, so Σ mᵢ^q at
every level equals [2^{1−q}(p^q+(1−p)^q)]^level exactly. The fitted slopes match τ(q)
to about 1e−15. The gate catches mistakes in the implementation or the parameters
(tested with a wrong p), not sampling fluctuations. Derivation checked: the spec's
d = 2 specialisation matches Eq. 2.37 with (d−1)(q−1) = q−1.

## Research base

### R1 · Stale nested copy
At the start of this session `fractal-research/` held a second copy of the research
base. Its `analysis/distinguishability.md`, `analysis/prior_datasets.md` and several
literature notes differed from the top-level files. It has since been removed
outside this session. The generator reads only the top-level files.
