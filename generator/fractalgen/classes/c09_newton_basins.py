"""09 · Polynomial Newton basin boundaries.

Spec: classes/09_newton-basins.md.  N_p(z) = z - p(z)/p'(z), p monic with d ~ U{3..6}
distinct roots uniform in the unit disk (min separation .22), window width 3.4 around
the mean root.  Per pixel up to 200 iterations (labels recorded at 100 and 200); a
pixel converges when within 1e-6 of a root (tested before dividing); unresolved if
|p'| < 1e-12, |z| > 1e12 or not converged.  Render pixels separating two different
resolved root IDs (in-window 4-neighbours).  Gate L applied to that boundary.  GPU
(CuPy) when available.
"""
from __future__ import annotations

import math

import numpy as np

from .. import backend as B
from .. import gates as G
from ..catalogue import record_by_slug
from ..draw import PointViewport, label_boundaries
from .base import Generator, RenderOut
from .c08_quadratic_escape import pixel_grid


def newton_labels(grid, roots, caps=(100, 200), tol=1e-6):
    xp = B.xp()
    roots_x = xp.asarray(np.asarray(roots, complex))
    coef = xp.asarray(np.poly(roots).astype(complex))       # monic
    dcoef = xp.asarray(np.polyder(np.poly(roots)).astype(complex))
    z = xp.asarray(grid, dtype=xp.complex128)
    lab = xp.full(z.shape, -1, dtype=xp.int32)
    bad = xp.zeros(z.shape, dtype=bool)
    out = {}
    for k in range(1, max(caps) + 1):
        active = (lab < 0) & ~bad
        d = xp.abs(z[..., None] - roots_x)                     # (n, n, d)
        near = d.min(axis=-1) < tol
        lab = xp.where(active & near, d.argmin(axis=-1).astype(xp.int32), lab)
        active &= ~near
        p = xp.zeros_like(z)
        for a in coef:
            p = p * z + a
        dp = xp.zeros_like(z)
        for a in dcoef:
            dp = dp * z + a
        sing = active & (xp.abs(dp) < 1e-12)
        bad |= sing
        step = active & ~sing
        z = xp.where(step, z - p / xp.where(step, dp, 1), z)
        bad |= step & (xp.abs(z) > 1e12)
        if k in caps:
            # a pixel that reaches a root exactly at this iterate is assigned now
            d = xp.abs(z[..., None] - roots_x)
            fin = (lab < 0) & ~bad & (d.min(axis=-1) < tol)
            snap = xp.where(fin, d.argmin(axis=-1).astype(xp.int32), lab)
            out[k] = B.to_np(snap)
    return out


class NewtonBasins(Generator):
    class_id = 9
    slug = "newton-basins"
    observable_kind = "curve"
    augmentations = ("id", "r90", "r180", "r270", "fh", "fv", "tr", "atr")
    version = "09.1"
    uses_gpu = True

    def __init__(self, thr=None):
        super().__init__(thr)
        s = record_by_slug(self.slug)["proposed_sampler_settings"]
        self.deg = tuple(int(v) for v in s["degree_integer"])
        self.sep = float(s["min_separation"])
        self.tol = float(s["root_tolerance"])
        self.caps = tuple(int(v) for v in s["iteration_caps"])

    def sample_stratum(self, rng, parent_index=0):
        return {"d": int(rng.integers(self.deg[0], self.deg[1] + 1))}

    def sample_params(self, rng, stratum, n):
        d = stratum["d"]
        for _ in range(10000):
            rad = np.sqrt(rng.random(d))
            ang = 2 * np.pi * rng.random(d)
            z = rad * np.exp(1j * ang)
            dist = np.abs(z[:, None] - z[None, :]) + np.eye(d) * 9
            if dist.min() >= self.sep:
                break
        else:
            raise ValueError("root sampler exhausted")
        return {"d": d, "roots": [[float(v.real), float(v.imag)] for v in z], "width": 3.4}

    def _viewport(self, params):
        z = np.array([complex(*r) for r in params["roots"]])
        m = z.mean()
        w = params["width"]
        return PointViewport(m.real - w / 2, m.imag - w / 2, w, "fixed-window")

    def simulate(self, params, rng):
        return {}

    def render(self, native, params, n):
        vp = self._viewport(params)
        roots = [complex(*r) for r in params["roots"]]
        labs = newton_labels(pixel_grid(vp, n), roots, self.caps, self.tol)
        L = labs[self.caps[1]]
        bd = label_boundaries(L, valid=L >= 0)
        img = np.where(bd, 255, 0).astype(np.uint8)
        return RenderOut(image=img, viewport=vp, observable="curve:basin-boundaries", mask=bd,
                         stats={"labels": labs, "backend": B.name()})

    def native_stats(self, native):
        return {"native_shape": None, "stopping_reason": "budget"}

    def validate(self, native, out, params, thr):
        r = G.gate_C(out.image, thr.shared["C"])
        labs = out.stats.pop("labels")
        L1, L2 = labs[self.caps[0]], labs[self.caps[1]]
        unres = float((L2 < 0).mean())
        agree = float((L1 == L2).mean())
        fr = np.bincount(L2[L2 >= 0].ravel(), minlength=params["d"]) / L2.size
        big = int((fr >= 0.03).sum())
        r.diag.update(unresolved=unres, agreement_100_200=agree, basins_ge3pct=big,
                      basin_fractions=fr.round(4).tolist(), backend=out.stats["backend"])
        if big < 3:
            r.fail("09.basins")
        if unres >= 0.02:
            r.fail("09.unresolved")
        if agree < 0.98:
            r.fail("09.budget_agreement")
        z = np.array([complex(*v) for v in params["roots"]])
        if (np.abs(z[:, None] - z[None, :]) + np.eye(len(z)) * 9).min() < self.sep:
            r.fail("09.repeated_roots")
        r.merge(G.gate_L(out.mask, thr.shared["L"]), prefix="L_boundary")
        return r

    def revalidate_view(self, img, thr):
        return G.gate_C(img, thr.shared["C"])
