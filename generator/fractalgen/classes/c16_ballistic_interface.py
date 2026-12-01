"""16 · Ballistic deposition interfaces.

Spec: classes/16_ballistic-interface.md.  h_i <- max(h_{i-1}, h_i + 1, h_{i+1}) on a
periodic substrate L = 256, t sweeps log-uniform in [256, 2048] (L events each).
Render the polyline of h_i vs i with the fixed vertical gain 2 after subtracting the
mean height, centred vertically (1 px per column).  Views: periodic translation +
horizontal mirror (gravity fixes the vertical axis).
"""
from __future__ import annotations

import math

import numpy as np

from .. import gates as G
from ..catalogue import record_by_slug
from ..draw import stroke_polylines
from ..kernels import ballistic
from ..raster import Viewport
from .base import Generator, RenderOut


def structure_slope(h: np.ndarray, lags=(2, 4, 8, 16)) -> float:
    s2 = [np.mean((np.roll(h, -l) - h).astype(float) ** 2) for l in lags]
    if min(s2) <= 0:
        return float("nan")
    return float(np.polyfit(np.log(lags), np.log(s2), 1)[0])


class BallisticInterface(Generator):
    class_id = 16
    slug = "ballistic-interface"
    observable_kind = "curve"
    augmentations = ("id", "fh")
    version = "16.2"
    T_BINS = 3

    def __init__(self, thr=None):
        super().__init__(thr)
        s = record_by_slug(self.slug)["proposed_sampler_settings"]
        self.L = int(s["columns"])
        self.t = tuple(int(v) for v in s["sweep_count"])
        self.gain = float(s["vertical_gain"])

    def sample_stratum(self, rng, parent_index=0):
        return {"sweep_bin": int(rng.integers(self.T_BINS))}

    def sample_params(self, rng, stratum, n):
        lo, hi = math.log(self.t[0]), math.log(self.t[1])
        w = (hi - lo) / self.T_BINS
        a = lo + stratum["sweep_bin"] * w
        return {"L": self.L, "sweeps": int(round(math.exp(rng.uniform(a, a + w)))),
                "gain": self.gain}

    def simulate(self, params, rng):
        L = params["L"]
        cols = rng.integers(0, L, size=L * params["sweeps"])
        return {"h": ballistic(L, cols)}

    def _draw(self, h, params, n, shift=0, mirror=False):
        h = np.roll(h, -shift)
        # gain is in px per height unit at 1 px per column; scale with the column pitch so
        # the 2N render is the same picture (identical output at n == L)
        y = params["gain"] * (n / h.size) * (h - h.mean())
        cols = (np.arange(h.size) + 0.5) * n / h.size
        rows = n / 2 - y
        if mirror:
            cols = n - cols
        clipped = float(np.mean((rows < 0) | (rows >= n)))
        return stroke_polylines([(cols, rows)], n), clipped

    def render(self, native, params, n):
        img, clipped = self._draw(native["h"], params, n)
        return RenderOut(image=img, viewport=Viewport(0, 0, params["L"], "fixed-gain"),
                         observable="curve:height-profile", mask=img >= 128,
                         stats={"clipped_frac": clipped})

    def render_view(self, native, params, parent, n, rng, view_index):
        shift = int(rng.integers(params["L"]))
        mirror = bool(rng.integers(2))
        img, clipped = self._draw(native["h"], params, n, shift, mirror)
        return img, {"shift": shift, "mirror": mirror, "clipped_frac": clipped}

    def native_stats(self, native):
        h = native["h"]
        return {"native_shape": [int(h.size)], "stopping_reason": "fixed_sweeps",
                "mean_height": float(h.mean()), "height_std": float(h.std())}

    def validate(self, native, out, params, thr):
        h = native["h"]
        r = G.gate_C(out.image, thr.shared["C"], span_short_override=0.06)
        sd = float(h.std())
        slope = structure_slope(h)
        nd = int(np.unique(h).size)
        r.diag.update(height_std=sd, s2_slope=slope, distinct_heights=nd, **out.stats)
        if sd < 2:
            r.fail("16.roughness")
        if not slope > 0:
            r.fail("16.structure_slope")
        if nd < 8:
            r.fail("16.distinct_heights")
        if out.stats["clipped_frac"] > 0:
            r.fail("16.clipped")
        return r

    def revalidate_view(self, img, thr):
        return G.gate_C(img, thr.shared["C"], span_short_override=0.06)
