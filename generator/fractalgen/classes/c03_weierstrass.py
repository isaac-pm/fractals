"""03 · Classical Weierstrass graph.

Spec: classes/03_weierstrass-graph.md.  W(x) = sum_n lambda^n cos(2 pi b^n x),
b in {2..5}, lambda = b^(D-2), D ~ U[1.2, 1.75].  Band-limited rendering: harmonics
kept while b^n w <= N/2, 4N samples on [u, u+w], 1-px antialiased stroke.

Parent = (b, lambda) (the spec groups all views of one (b, lambda) in one split);
views draw the domain (w ~ U[.3,1], u ~ U[0,1)) and optionally mirror x (evenness).
Framing (ISSUES 03-1): x-interval -> full canvas width, y fitted with the 1.10 margin.
"""
from __future__ import annotations

import math

import numpy as np

from .. import gates as G
from ..catalogue import record_by_slug
from ..draw import stroke_polylines
from ..raster import Viewport
from .base import Generator, RenderOut


def harmonics(b: int, w: float, n: int) -> int:
    """Number of harmonics with b^k w <= N/2."""
    k = 0
    while b ** k * w <= n / 2:
        k += 1
    return k


def weierstrass(x: np.ndarray, b: int, lam: float, n_harm: int) -> np.ndarray:
    y = np.zeros_like(x)
    for k in range(n_harm):
        y += lam ** k * np.cos(2 * np.pi * b ** k * x)
    return y


class WeierstrassGraph(Generator):
    class_id = 3
    slug = "weierstrass-graph"
    observable_kind = "curve"
    augmentations = ("id", "fh")
    version = "03.1"
    D_BIN = 0.05

    def __init__(self, thr=None):
        super().__init__(thr)
        s = record_by_slug(self.slug)["proposed_sampler_settings"]
        self.b_choices = [int(v) for v in s["b_choices"]]
        self.D_range = tuple(float(v) for v in s["target_dimension"])
        self.w_range = tuple(float(v) for v in s["viewport_width"])
        self.ss = int(s["supersample"])

    def sample_stratum(self, rng, parent_index=0):
        return {"b": int(rng.choice(self.b_choices))}

    def sample_params(self, rng, stratum, n):
        D = float(rng.uniform(*self.D_range))
        b = stratum["b"]
        return {"b": b, "D": D, "lam": b ** (D - 2)}

    def split_key(self, params):
        return f"b={params['b']},D~{math.floor(params['D'] / self.D_BIN)}"

    def simulate(self, params, rng):
        return {}

    def draw(self, params, u, w, n, mirror=False):
        m = self.ss * n
        x = u + w * (np.arange(m) + 0.5) / m
        k = harmonics(params["b"], w, n)
        y = weierstrass(x, params["b"], params["lam"], k)
        lo, hi = float(y.min()), float(y.max())
        if not hi > lo:
            raise ValueError("flat graph")
        side = 1.10 * (hi - lo)
        cols = (np.arange(m) + 0.5) / m * n
        rows = ((hi + lo) / 2 + side / 2 - y) / side * n
        if mirror:
            cols = n - cols
        img = stroke_polylines([(cols, rows)], n)
        meta = {"u": u, "w": w, "harmonics": k, "y_range": [lo, hi], "y_scale_px": n / side,
                "mirror": mirror}
        return img, meta

    def render(self, native, params, n):
        img, meta = self.draw(params, 0.0, 1.0, n)
        vp = Viewport(0.0, 0.0, 1.0, "graph:x-full-width,y-fit")
        return RenderOut(image=img, viewport=vp, observable="curve:graph", stats=meta,
                         mask=img >= 128)

    def render_view(self, native, params, parent, n, rng, view_index):
        w = float(rng.uniform(*self.w_range))
        u = float(rng.uniform(0, 1))
        mirror = bool(rng.integers(2))
        img, meta = self.draw(params, u, w, n, mirror)
        return img, meta

    def _view_checks(self, img, meta, thr) -> G.GateResult:
        n = img.shape[0]
        r = G.gate_C(img, thr.shared["C"])
        if meta["harmonics"] < 3:
            r.fail("03.harmonics")
        mask = img >= 128
        cols = np.flatnonzero(mask.any(axis=0))
        rows = np.flatnonzero(mask.any(axis=1))
        hs = (cols[-1] - cols[0] + 1) / n if cols.size else 0
        vs = (rows[-1] - rows[0] + 1) if rows.size else 0
        r.diag.update(h_span=hs, v_span=int(vs), harmonics=meta["harmonics"])
        if not 0.5 <= hs <= 1:
            r.fail("03.h_span")
        if vs < 0.35 * n:
            r.fail("03.v_span")
        return r

    def validate(self, native, out, params, thr):
        r = self._view_checks(out.image, out.stats, thr)
        # unwindowed full-period calibration fixture: spectral peaks at b^k
        m = 4096
        x = np.arange(m) / m
        k = harmonics(params["b"], 1.0, out.image.shape[0])
        y = weierstrass(x, params["b"], params["lam"], k)
        P = np.abs(np.fft.rfft(y)) ** 2
        found = 0
        for j in range(k):
            f = params["b"] ** j
            lo, hi = max(1, f - 1), min(len(P) - 2, f + 1)
            win = range(lo, hi + 1)
            if any(P[i] >= P[i - 1] and P[i] >= P[i + 1] and P[i] > 1e-9 for i in win):
                found += 1
        r.diag["spectral_peaks_found"] = found
        if found < 2:
            r.fail("03.spectral_fixture")
        return r

    def revalidate_view(self, img, thr):
        # harmonics/span rules are re-applied here on the pixels alone
        r = G.gate_C(img, thr.shared["C"])
        n = img.shape[0]
        mask = img >= 128
        cols = np.flatnonzero(mask.any(axis=0))
        rows = np.flatnonzero(mask.any(axis=1))
        if not cols.size or (cols[-1] - cols[0] + 1) < 0.5 * n:
            r.fail("03.h_span")
        if not rows.size or (rows[-1] - rows[0] + 1) < 0.35 * n:
            r.fail("03.v_span")
        return r
