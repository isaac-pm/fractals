# Rendering conventions

Use a 256×256, single-channel, unsigned 8-bit PNG for the corpus image. Preserve the native scientific observable in memory through validation. Save enough parameters to recreate it. These conventions and numbers are proposed.

## Coordinates and viewports

Take N=256 unless a convergence check requests 128 or 512. Use pixel centers. Transform mathematical +y up to image rows down exactly once. Preserve aspect ratio. Where a spec says “fit”, center the full geometric bounding box in a square with side 1.10 times its longer extent; reject zero extent. Where the spec defines a fixed domain, prescribed crop, percentile box, cylinder or torus, honor it. Margins and centering are possible label shortcuts. Record the viewport and compare a second, framing-matched evaluation set. Split wrapping line segments at the boundary.

## Occupancy, paths, fields and density

- **Binary mass.** Use 0 for background and 255 for foreground. Use nearest-neighbor sampling on categorical grid cells; compute lattice connectivity and conservation on the native lattice. For antialiased geometry, also retain the native binary mask or coverage.
- **Paths and boundaries.** Draw at fourfold resolution with a four-subpixel-wide stroke, then area-average to 8-bit coverage. Default to round joins, no markers. Support for diagnostics is coverage ≥0.5. For a four-neighbor boundary of a filled mask, mark inner edge cells with at least one outside neighbor; explicitly specify outside-of-window semantics. Count internal transitions only for cropped fields. Never connect separate Lévy jumps or color-code time unless specified.
- **Density.** Accumulate integer H for each hit. For overlapping strokes deposit one coverage-weighted contribution per segment, keeping the time weighting. Use log(1+H), zero background, and clip against the 99.5th percentile of positive transformed bins before dividing by that percentile. Reject empty or invalid histograms. Use raw H/ΣH for measure diagnostics. Diagnostic TV is half the L1 distance between probability histograms on identical grids.
- **Height or concentration.** Use linear grayscale after winsorizing to empirical percentiles 1 and 99 of the full field, then clip to [0,1] and round 255×value to nearest integer. Reject coincident percentiles. Store raw extrema, variance and clipping fraction. For a cascade, the field given to the display transform is log mass. Use original masses for all moment exponents. For physical fields keep a fixed-unit display as an audit view.
- **Interchange.** A support, contour, tracer density and scalar field have different mathematical meanings. Preserve the observable ID. To test renderer leakage, also produce comparable support/edge and contrast-matched diagnostic views wherever both mechanisms admit that observable.

## Randomness, lineage and retries

Use a versioned base seed and a deterministic 128-bit child seed from the first 16 bytes of SHA-256 over a UTF-8 canonical JSON array [version, master_seed, class_slug, parent_index, attempt, purpose]. Separately seed parameter draws, physical randomness, rendering, augmentation, and diagnostic replicates. Specify byte order (big-endian integer), generator (NumPy PCG64 for reference), and normal sampler/library version in metadata. Real-valued ranges are uniform unless otherwise indicated; integer intervals include both endpoints. A shared infinite-lattice randomness realization or repeated zoom defines one parent even when a new render seed is used.

For each proposed parent run a maximum of 100 attempts. Record failed attempts and reason codes; report exhausted strata. Never silently replace a hard regime with an easier one. Do determinism tests on the same backend. Floating-point differences on another backend are assessed using fixture invariants, mass conservation and image distances. Document float precision, solver residuals, burn-in, clipping and machine/library versions.

## Measurements and storage

For an N-square image and box side b=2,4,8,16,32, count nonempty boxes across four grid offsets (0 or b/2 per axis), padding only the support mask by zeros and counting partial boundary boxes. Regress log mean count on log(N/b). Use 8-connectivity for plotted curves and 4-connectivity for background, unless the model supplies lattice adjacency. For curve endpoints and junctions thin the mask to a one-pixel, 8-connected skeleton; merge touching junction pixels before counting. For grid or turtle topology use the native graph when it is specified. Shannon entropy is over the 256 intensity bins. Ratios with zero denominator fail explicitly. Occupancy IoU is intersection size divided by union size.

Store class, parent ID, family and profile, seed ancestry, full parameter JSON, simulator version, numerical stopping reason, viewport transform, native size, output hash, threshold version, acceptance diagnostics and split. Hash the pre-augmentation parent separately from its views. Plan splits before augmenting. Write a sample and its metadata atomically; rerunning the same parent with the same settings must reproduce its manifest entry.
