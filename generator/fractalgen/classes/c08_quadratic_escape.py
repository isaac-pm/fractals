"""08 · Quadratic complex escape sets (Mandelbrot parameter plane, Julia planes).

Spec: classes/08_quadratic-escape.md.  P_c(z) = z^2 + c.  Equal plane strata.
* parameter plane: scout a 512^2 grid over [-2.25,.75] x [-1.5,1.5]; candidate centres
  are cells where escaped and unresolved cells are adjacent; window width log-uniform
  [.04, 1.5]; z0 = 0, c = pixel.
* dynamical plane: c ~ U([-1.4,.35] x [-.75,.75]), view width 3.2 centred at 0.
Iterate until |z| > max(2, |c|+1) or the budget; budgets 512 and 1024 from one pass.
Render the inside/outside interface (one-pixel inner boundary of the 1024-budget
non-escape set, in-window neighbours only).  GPU (CuPy) when available.
"""
from __future__ import annotations

import math

import numpy as np

from .. import backend as B
from .. import gates as G
from ..catalogue import record_by_slug
from ..draw import PointViewport, inner_boundary, mean_nearest_distance
from .base import Generator, RenderOut

_SCOUT = {}


def escape_counts(z0, c, budget):
    """Iteration of first escape (budget if never), elementwise on the backend."""
    xp = B.xp()
    z = xp.asarray(z0, dtype=xp.complex128)
    c = xp.asarray(c, dtype=xp.complex128) * xp.ones_like(z)
    R2 = xp.maximum(2.0, xp.abs(c) + 1.0) ** 2
    it = xp.full(z.shape, budget, dtype=xp.int32)
    alive = xp.ones(z.shape, dtype=bool)
    for k in range(budget):
        z = xp.where(alive, z * z + c, z)
        esc = alive & ((z.real ** 2 + z.imag ** 2) > R2)
        it = xp.where(esc, k + 1, it)
        alive &= ~esc
        if k % 64 == 63 and not bool(alive.any()):
            break
    return B.to_np(it)


def pixel_grid(vp: PointViewport, n):
    t = (np.arange(n) + 0.5) / n * vp.side
    x = vp.x0 + t
    y = vp.y0 + vp.side - t            # row 0 at the top (+y up)
    return x[None, :] + 1j * y[:, None]


def scout_candidates():
    if "c" not in _SCOUT:
        n = 512
        vp = PointViewport(-2.25, -1.5, 3.0, "scout")
        g = pixel_grid(vp, n)
        inside = escape_counts(np.zeros_like(g), g, 512) >= 512
        adj = np.zeros_like(inside)
        adj[1:, :] |= inside[1:, :] != inside[:-1, :]
        adj[:-1, :] |= inside[1:, :] != inside[:-1, :]
        adj[:, 1:] |= inside[:, 1:] != inside[:, :-1]
        adj[:, :-1] |= inside[:, 1:] != inside[:, :-1]
        _SCOUT["c"] = g[adj]
    return _SCOUT["c"]


class QuadraticEscape(Generator):
    class_id = 8
    slug = "quadratic-escape"
    observable_kind = "curve"
    augmentations = ("id", "r90", "r180", "r270", "fh", "fv", "tr", "atr")
    version = "08.1"
    uses_gpu = True

    def __init__(self, thr=None):
        super().__init__(thr)
        self.s = record_by_slug(self.slug)["proposed_sampler_settings"]
        self.budgets = tuple(int(v) for v in self.s["iteration_caps"])

    def sample_stratum(self, rng, parent_index=0):
        return {"plane": "parameter" if rng.random() < 0.5 else "dynamical"}

    def sample_params(self, rng, stratum, n):
        if stratum["plane"] == "parameter":
            cand = scout_candidates()
            c0 = complex(cand[int(rng.integers(len(cand)))])
            lo, hi = self.s["parameter_window_width"]
            w = float(math.exp(rng.uniform(math.log(lo), math.log(hi))))
            return {"plane": "parameter", "center": [c0.real, c0.imag], "width": w}
        c = [float(rng.uniform(*self.s["julia_real_c"])), float(rng.uniform(*self.s["julia_imag_c"]))]
        return {"plane": "dynamical", "c": c, "center": [0.0, 0.0], "width": 3.2}

    def split_key(self, params):
        if params["plane"] == "dynamical":
            return f"julia:{math.floor(params['c'][0] / .05)},{math.floor(params['c'][1] / .05)}"
        return f"mandel:{math.floor(params['center'][0] / .1)},{math.floor(params['center'][1] / .1)}"

    def _viewport(self, params):
        (cx, cy), w = params["center"], params["width"]
        return PointViewport(cx - w / 2, cy - w / 2, w, "fixed-window")

    def simulate(self, params, rng):
        return {}

    def _counts(self, params, n):
        g = pixel_grid(self._viewport(params), n)
        if params["plane"] == "parameter":
            return escape_counts(np.zeros_like(g), g, self.budgets[1])
        return escape_counts(g, complex(*params["c"]), self.budgets[1])

    def render(self, native, params, n):
        it = self._counts(params, n)
        inside = {b: it >= b for b in self.budgets}
        bd = inner_boundary(inside[self.budgets[1]])
        img = np.where(bd, 255, 0).astype(np.uint8)
        return RenderOut(image=img, viewport=self._viewport(params), observable="curve:escape-boundary",
                         mask=bd, stats={"inside": inside, "backend": B.name()})

    def native_stats(self, native):
        return {"native_shape": None, "stopping_reason": "budget"}

    def validate(self, native, out, params, thr):
        from scipy.spatial import ConvexHull, QhullError
        r = G.gate_C(out.image, thr.shared["C"])
        inside = out.stats.pop("inside")
        lo, hi = self.budgets
        unres = float(inside[hi].mean())
        d = mean_nearest_distance(inner_boundary(inside[lo]), inner_boundary(inside[hi]))
        r.diag.update(unresolved_frac=unres, budget_edge_distance=d, backend=out.stats["backend"])
        if not 0.01 <= unres <= 0.95:
            r.fail("08.unresolved")
        if d > 1.5:
            r.fail("08.budget_convergence")
        pts = np.argwhere(out.mask)
        try:
            hp = ConvexHull(pts).area if len(pts) >= 3 else 0.0     # 2-D "area" = perimeter
        except QhullError:
            hp = 0.0
        ratio = float(len(pts) / hp) if hp > 0 else 0.0
        r.diag["perimeter_over_hull"] = ratio
        if ratio < 1.1:
            r.fail("08.round")
        r.merge(G.gate_L(out.mask, thr.shared["L"]), prefix="L_boundary")
        return r

    def revalidate_view(self, img, thr):
        return G.gate_C(img, thr.shared["C"])
