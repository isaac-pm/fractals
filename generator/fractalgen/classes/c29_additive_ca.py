"""29 · Additive cellular-automaton spacetime (Rule 150).

Spec: classes/29_additive-cellular-automata.md.

    s_{t+1}(x) = s_t(x-1) XOR s_t(x) XOR s_t(x+1)        (Rule 150)

Rule 90 (centre omitted) is implemented only for fixtures (Pascal-parity identity
and the registered gasket used by the IoU rejection); its single-seed support is
owned by affine IFS and never gets a label here.
"""
from __future__ import annotations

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


def spacetime_render(st: np.ndarray, n: int, raster: str) -> tuple[np.ndarray, R.Viewport]:
    vp = R.grid_bbox_viewport(st)
    if raster == "nearest":
        img = R.mask_to_u8(R.nearest_sample(st.astype(bool), vp, n))
    elif raster == "area":
        img = R.coverage_to_u8(R.area_coverage(st, vp, n))
    else:
        raise ValueError(raster)
    return img, vp


class AdditiveCA(Generator):
    class_id = 29
    slug = "additive-cellular-automata"
    observable_kind = "support"
    augmentations = ("id", "fh")      # mirror the seed; reversing time is not an invariance
    version = "29.1"

    def __init__(self):
        s = record_by_slug(self.slug)["proposed_sampler_settings"]
        self.rows = int(s["rows"])
        self.columns = int(s["columns"])
        self.n_sites_range = tuple(int(v) for v in s["sparse_seed_count"])
        self.offset_range = tuple(int(v) for v in s["seed_offset"])
        self.raster = "nearest"
        self._gasket_cache: dict[int, np.ndarray] = {}

    # ----------------------------------------------------------- sampling
    def sample_stratum(self, rng, parent_index: int = 0) -> dict:
        # Parent 0 is the single canonical single-seed parent; all others are sparse
        # multisite seeds (ISSUES.md #29-1: the spec gives no single/multi mixing ratio).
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
        sites = sorted([0] + others)
        return {"rule": 150, "rows": self.rows, "columns": self.columns,
                "sites": sites, "raster": self.raster}

    # ---------------------------------------------------------- simulation
    def simulate(self, params, rng):
        st = evolve(params["rule"], params["columns"], params["rows"], params["sites"])
        return {"spacetime": st}

    def render(self, native, params, n):
        img, vp = spacetime_render(native["spacetime"], n, params["raster"])
        return RenderOut(image=img, viewport=vp, observable="support:spacetime",
                         mask=img >= 128)

    def native_stats(self, native):
        st = native["spacetime"]
        pop = st.sum(axis=1)
        b = M.bbox(st.astype(bool))
        return {"native_shape": list(st.shape), "stopping_reason": "fixed_steps",
                "population_first8": pop[:8].tolist(),
                "total_occupied": int(st.sum()),
                "native_bbox_rows": [b[0], b[1]], "native_bbox_cols": [b[2], b[3]]}

    def gasket_mask(self, n: int, params) -> np.ndarray:
        if n not in self._gasket_cache:
            st = evolve(90, params["columns"], params["rows"], [0])
            img, _ = spacetime_render(st, n, params["raster"])
            self._gasket_cache[n] = img >= 128
        return self._gasket_cache[n]

    def validate(self, native, out, params, thr):
        st = native["spacetime"]
        c = thr.cls(self.slug)
        r = G.GateResult()
        mism = recurrence_mismatches(params["rule"], st)
        r.diag["recurrence_mismatches"] = mism
        if mism:
            r.fail("29.recurrence")
        # zero-exterior: support must never touch the lattice edge (no wrap regime)
        if st[:, 0].any() or st[:, -1].any():
            r.fail("29.edge_contact")
        r.merge(G.gate_S(out.image, thr.shared["S"]), prefix="S")
        if params["sites"] == [0]:
            pop = st.sum(axis=1)[:4].tolist()
            r.diag["population_first4"] = pop
            if pop != [1, 3, 3, 5]:
                r.fail("29.population_fixture")
            fit = M.box_dimension_fit(out.image >= 128, thr.shared["L"]["box_sizes"])
            r.diag["box_fit"] = fit
            if abs(fit["slope"] - c["single_seed_box_slope_target"]) > c["single_seed_box_slope_tol"]:
                r.fail("29.single_seed_slope")
        else:
            m = int(c["gasket_compare_px"])
            mine, _ = spacetime_render(st, m, params["raster"])
            gi = M.iou(mine >= 128, self.gasket_mask(m, params))
            # mirror is an allowed view, so align against the mirrored gasket too
            gi = max(gi, M.iou(mine[:, ::-1] >= 128, self.gasket_mask(m, params)))
            r.diag["gasket_iou"] = gi
            if gi > c["gasket_iou_max"]:
                r.fail("29.gasket_iou")
        return r

    def revalidate_view(self, img, thr):
        return G.gate_S(img, thr.shared["S"])
