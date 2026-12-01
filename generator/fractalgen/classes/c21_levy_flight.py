"""21 · Symmetric Levy-flight ranges (endpoint visitation cloud).

Spec: classes/21_levy-flight.md.  E exp(ikX) = exp(-|k|^alpha); X_n, Y_n independent
symmetric stable (beta = 0, unit scale) via Chambers-Mallows-Stuck; S = prefix sum.
Viewport: isotropic square around the coordinate-wise 0.5-99.5 % percentile box
(1.10 margin); endpoints only are histogrammed, occupied bins rendered (jumps are
never joined).
"""
from __future__ import annotations

import numpy as np
from scipy import ndimage as ndi

from .. import gates as G
from ..catalogue import record_by_slug
from ..draw import box_viewport, hist_points
from .base import Generator, RenderOut


def symmetric_stable(alpha: float, size, rng) -> np.ndarray:
    """CMS sampler, characteristic function exp(-|k|^alpha) (beta = 0)."""
    V = rng.uniform(-np.pi / 2, np.pi / 2, size)
    W = rng.exponential(1.0, size)
    if abs(alpha - 1) < 1e-12:
        return np.tan(V)
    return (np.sin(alpha * V) / np.cos(V) ** (1 / alpha)
            * (np.cos(V - alpha * V) / W) ** ((1 - alpha) / alpha))


def iqr(x):
    q1, q3 = np.percentile(x, [25, 75])
    return float(q3 - q1)


class LevyFlight(Generator):
    class_id = 21
    slug = "levy-flight"
    observable_kind = "support"
    augmentations = ("id", "r90", "r180", "r270", "fh", "fv", "tr", "atr")
    version = "21.1"
    N_BINS = 5

    def __init__(self, thr=None):
        super().__init__(thr)
        s = record_by_slug(self.slug)["proposed_sampler_settings"]
        self.a_range = tuple(float(v) for v in s["alpha"])
        self.n_range = tuple(int(v) for v in s["steps"])
        self.pct = tuple(float(v) for v in s["viewport_percentiles"])

    def sample_stratum(self, rng, parent_index=0):
        return {"alpha_bin": int(rng.integers(self.N_BINS))}

    def sample_params(self, rng, stratum, n):
        lo, hi = self.a_range
        w = (hi - lo) / self.N_BINS
        a0 = lo + stratum["alpha_bin"] * w
        return {"alpha": float(rng.uniform(a0, a0 + w)),
                "steps": int(rng.integers(self.n_range[0], self.n_range[1] + 1))}

    def simulate(self, params, rng):
        d = symmetric_stable(params["alpha"], (params["steps"], 2), rng)
        S = np.vstack([np.zeros((1, 2)), np.cumsum(d, axis=0)])
        return {"steps": d, "S": S}

    def render(self, native, params, n):
        S = native["S"]
        lo, hi = self.pct
        (x0, x1), (y0, y1) = (np.percentile(S[:, k], [lo, hi]) for k in (0, 1))
        vp = box_viewport(x0, x1, y0, y1, kind="percentile-box")
        H, clipped = hist_points(S[:, 0], S[:, 1], vp, n)
        img = np.where(H > 0, 255, 0).astype(np.uint8)
        return RenderOut(image=img, viewport=vp, observable="support:endpoint-occupancy",
                         mask=H > 0, stats={"clipped_frac": clipped,
                                            "max_pixel_frac": float(H.max() / max(1, H.sum()))})

    def native_stats(self, native):
        return {"native_shape": list(native["S"].shape), "stopping_reason": "fixed_steps"}

    def validate(self, native, out, params, thr):
        r = G.GateResult()
        r.merge(G.gate_S(out.image, thr.shared["S"]), prefix="S")
        r.diag.update(out.stats)
        if out.stats["clipped_frac"] > 0.035:
            r.fail("21.clipped")
        lab, k = ndi.label(out.mask, structure=np.ones((3, 3), int))
        sizes = np.bincount(lab.ravel())[1:]
        big = int((sizes >= 4).sum())
        r.diag["components_ge4px"] = big
        if big < 4:
            r.fail("21.components")
        if out.stats["max_pixel_frac"] >= 0.05:
            r.fail("21.densest_pixel")
        d = native["steps"]
        m8 = d[: len(d) // 8 * 8].reshape(-1, 8, 2).sum(axis=1)
        target = 8 ** (1 / params["alpha"])
        ratios = [iqr(m8[:, k]) / iqr(d[:, k]) / target for k in (0, 1)]
        r.diag["iqr_ratio_over_8^(1/alpha)"] = ratios
        if not all(0.75 <= v <= 1.25 for v in ratios):
            r.fail("21.stable_scaling")
        return r

    def revalidate_view(self, img, thr):
        return G.gate_S(img, thr.shared["S"])
