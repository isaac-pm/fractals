"""29 · Additive cellular-automaton spacetime (Rule 150).

Spec: classes/29_additive-cellular-automata.md.

    s_{t+1}(x) = s_t(x-1) XOR s_t(x) XOR s_t(x+1)        (Rule 150)

Rule 90 (centre omitted) is implemented only for fixtures (Pascal-parity identity and
the registered gasket used by the IoU rejection); its single-seed support is owned by
affine IFS and the spec admits no other rule for this label (ISSUES 29-7).

Rendering (Phase-1 review): always binary, an integer s in {1,2,3} px per cell, no
fractional resampling.  The parent is a deep spacetime diagram (``rows`` steps on a
zero-exterior lattice wide enough never to touch the edge).  A view is a window of
ceil(256/s) cells:

* ``interior`` window: placed entirely inside the light cone, so the cone outline is
  not visible (most views);
* ``apex`` window: top row t=0, centred on the seed block, shows the cone outline
  (probability ``apex_view_prob``, the review caps these at 20 %).
"""
from __future__ import annotations

import math

import numpy as np
from scipy import ndimage as ndi

from .. import gates as G
from .. import measures as M
from .. import raster as R
from ..catalogue import record_by_slug
from .base import Generator, RenderOut

RULE_KERNELS = {150: np.array([1, 1, 1]), 90: np.array([1, 0, 1])}


def evolve(rule: int, columns: int, rows: int, sites) -> np.ndarray:
    """Spacetime array (rows, columns) of uint8; zero exterior; time increases downward."""
    if rule not in RULE_KERNELS:
        raise ValueError(f"rule {rule} not additive here")
    centre = columns // 2
    st = np.zeros((rows, columns), dtype=np.uint8)
    for s in sites:
        st[0, centre + int(s)] ^= 1
    row = st[0].copy()
    for t in range(1, rows):
        new = np.zeros_like(row)
        new[1:] ^= row[:-1]          # s(x-1), zero beyond the left edge
        new[:-1] ^= row[1:]          # s(x+1), zero beyond the right edge
        if rule == 150:
            new ^= row
        st[t] = row = new
    return st


def recurrence_mismatches(rule: int, st: np.ndarray) -> int:
    """Independent check of the whole evolution against the one-step rule (convolution mod 2)."""
    k = RULE_KERNELS[rule].astype(np.int32)
    pred = ndi.convolve1d(st[:-1].astype(np.int32), k, axis=1, mode="constant", cval=0) % 2
    return int(np.count_nonzero(pred != st[1:]))


def spacetime_render(st: np.ndarray, n: int, raster: str = "nearest"):
    """Fitted full-cone render (diagnostic only: gasket comparison)."""
    vp = R.grid_bbox_viewport(st)
    if raster == "nearest":
        img = R.mask_to_u8(R.nearest_sample(st.astype(bool), vp, n))
    else:
        img = R.coverage_to_u8(R.area_coverage(st, vp, n))
    return img, vp


def window_image(st: np.ndarray, t0: int, x0: int, cells: int, s: int, n: int,
                 px_off: tuple[int, int] = (0, 0)) -> np.ndarray:
    """Binary image of the cell window [t0, t0+cells) x [x0, x0+cells) at s px/cell,
    cropped to n x n starting at pixel offset px_off (only nonzero when cells*s > n)."""
    win = st[t0:t0 + cells, x0:x0 + cells]
    if win.shape != (cells, cells):
        raise ValueError("window outside the simulated lattice")
    up = np.kron(win, np.ones((s, s), dtype=np.uint8)) if s > 1 else win
    oy, ox = px_off
    up = up[oy:oy + n, ox:ox + n]
    if up.shape != (n, n):
        raise ValueError("window smaller than the canvas")
    return np.where(up > 0, 255, 0).astype(np.uint8)


class AdditiveCA(Generator):
    class_id = 29
    slug = "additive-cellular-automata"
    observable_kind = "support"
    augmentations = ("id", "fh")      # mirror the seed; reversing time is not an invariance
    version = "29.2"

    def __init__(self, thr=None):
        super().__init__(thr)
        s = record_by_slug(self.slug)["proposed_sampler_settings"]
        self.n_sites_range = tuple(int(v) for v in s["sparse_seed_count"])
        self.offset_range = tuple(int(v) for v in s["seed_offset"])
        self.rows = int(self.cfg.get("rows", s["rows"]))
        self.window_cells = int(self.cfg.get("window_cells", 256))
        self.ppc = tuple(int(v) for v in self.cfg.get("pixel_per_cell", [1]))
        self.apex_prob = float(self.cfg.get("apex_view_prob", 0.0))
        reach = max(abs(v) for v in self.offset_range)
        self.columns = 2 * (self.rows + reach) + 3
        self._gasket_cache: dict[int, np.ndarray] = {}

    # ----------------------------------------------------------- sampling
    def sample_stratum(self, rng, parent_index: int = 0) -> dict:
        # Parent 0 is the single canonical single-seed parent (ISSUES 29-1).
        if parent_index == 0:
            return {"n_sites": 1}
        lo, hi = self.n_sites_range
        return {"n_sites": int(rng.integers(lo, hi + 1))}

    def sample_params(self, rng, stratum, n):
        k = stratum["n_sites"]
        lo, hi = self.offset_range
        others = []
        if k > 1:
            pool = np.array([x for x in range(lo, hi + 1) if x != 0])
            others = sorted(int(v) for v in rng.choice(pool, size=k - 1, replace=False))
        return {"rule": 150, "rows": self.rows, "columns": self.columns,
                "sites": sorted([0] + others)}

    def canonical_key(self, params):
        """Seed sets equal up to translation and mirror give the same diagram."""
        s = np.asarray(params["sites"])
        a = tuple((s - s.min()).tolist())
        b = tuple(sorted((s.max() - s).tolist()))
        return f"rule{params['rule']}:{min(a, b)}"

    # ---------------------------------------------------------- simulation
    def simulate(self, params, rng):
        return {"spacetime": evolve(params["rule"], params["columns"], params["rows"],
                                    params["sites"])}

    def _apex(self, st, params, s, n):
        cells = math.ceil(n / s)
        centre = params["columns"] // 2 + (min(params["sites"]) + max(params["sites"])) // 2
        x0 = centre - cells // 2
        return window_image(st, 0, x0, cells, s, n), {"kind": "apex", "s": s, "t0": 0, "x0": x0}

    def render(self, native, params, n):
        """Reference parent image: the apex window of ``window_cells`` cells at
        n/window_cells px per cell (integer for n = 256, 512, ...)."""
        st = native["spacetime"]
        s = max(1, n // self.window_cells)
        img, meta = self._apex(st, params, s, n)
        vp = R.fixed_viewport(meta["x0"], 0.0, n / s)
        return RenderOut(image=img, viewport=vp, observable="support:spacetime-window",
                         mask=img >= 128, stats={"reference_view": meta})

    def render_view(self, native, params, parent, n, rng, view_index):
        st = native["spacetime"]
        s = int(self.ppc[int(rng.integers(len(self.ppc)))])
        cells = math.ceil(n / s)
        mirror = bool(rng.integers(2))
        if rng.random() < self.apex_prob:
            img, meta = self._apex(st, params, s, n)
        else:
            lo_site, hi_site = min(params["sites"]), max(params["sites"])
            span = hi_site - lo_site
            c = params["columns"] // 2
            # top row t0 must already be wider than the window: (R+t0)-(L-t0)+1 >= cells
            t_min = max(0, math.ceil((cells - 1 - span) / 2) + 1)
            t_max = params["rows"] - cells
            if t_max < t_min:
                raise ValueError("spacetime too shallow for an interior window")
            t0 = int(rng.integers(t_min, t_max + 1))
            x_lo = c + lo_site - t0 + 1
            x_hi = c + hi_site + t0 - cells
            x0 = int(rng.integers(x_lo, x_hi + 1))
            off = (int(rng.integers(cells * s - n + 1)), int(rng.integers(cells * s - n + 1)))
            img = window_image(st, t0, x0, cells, s, n, off)
            meta = {"kind": "interior", "s": s, "t0": t0, "x0": x0, "px_off": list(off)}
        if mirror:
            img = np.ascontiguousarray(img[:, ::-1])
        meta["mirror"] = mirror
        return img, meta

    def native_stats(self, native):
        st = native["spacetime"]
        pop = st.sum(axis=1)
        b = M.bbox(st.astype(bool))
        return {"native_shape": list(st.shape), "stopping_reason": "fixed_steps",
                "population_first8": pop[:8].tolist(), "total_occupied": int(st.sum()),
                "native_bbox_rows": [b[0], b[1]], "native_bbox_cols": [b[2], b[3]]}

    def gasket_mask(self, n: int, rows: int, columns: int) -> np.ndarray:
        key = (n, rows, columns)
        if key not in self._gasket_cache:
            st = evolve(90, columns, rows, [0])
            self._gasket_cache[key] = spacetime_render(st, n)[0] >= 128
        return self._gasket_cache[key]

    def validate(self, native, out, params, thr):
        st = native["spacetime"]
        c = thr.cls(self.slug)
        r = G.GateResult()
        mism = recurrence_mismatches(params["rule"], st)
        r.diag["recurrence_mismatches"] = mism
        if mism:
            r.fail("29.recurrence")
        if st[:, 0].any() or st[:, -1].any():
            r.fail("29.edge_contact")
        r.merge(G.gate_S(out.image, thr.shared["S"]), prefix="S")
        # parent-level diagnostics on the first 256 steps (the spec's diagram)
        head = st[:256]
        if params["sites"] == [0]:
            pop = st.sum(axis=1)[:4].tolist()
            r.diag["population_first4"] = pop
            if pop != [1, 3, 3, 5]:
                r.fail("29.population_fixture")
            # box slope on the native lattice (1 cell = 1 px), cone of 256 steps
            cc = params["columns"] // 2
            cone = head[:, cc - 256:cc + 256].astype(bool)
            fit = M.box_dimension_fit(cone, thr.shared["L"]["box_sizes"])
            r.diag["box_fit_native"] = fit
            if abs(fit["slope"] - c["single_seed_box_slope_target"]) > c["single_seed_box_slope_tol"]:
                r.fail("29.single_seed_slope")
        else:
            m = int(c["gasket_compare_px"])
            mine = spacetime_render(head, m)[0] >= 128
            gm = self.gasket_mask(m, head.shape[0], head.shape[1])
            gi = max(M.iou(mine, gm), M.iou(mine[:, ::-1], gm))
            r.diag["gasket_iou"] = gi
            if gi > c["gasket_iou_max"]:
                r.fail("29.gasket_iou")
        return r

    def revalidate_view(self, img, thr):
        return G.gate_S(img, thr.shared["S"])
