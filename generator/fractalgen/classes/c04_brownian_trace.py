"""04 · Planar Brownian trace.

Spec: classes/04_brownian-trace.md.  B_{t+h} - B_t ~ N(0, h I_2), T = 1,
n ~ U{32768..131072}, h = T/n, B_0 = 0.  Consecutive positions are linked and the
trace occupancy is rendered (1-px antialiased stroke, isotropic fit with margin).
"""
from __future__ import annotations

import numpy as np

from .. import gates as G
from ..catalogue import record_by_slug
from ..draw import fit_points, stroke_polylines
from .base import Generator, RenderOut


class BrownianTrace(Generator):
    class_id = 4
    slug = "brownian-trace"
    observable_kind = "support"
    augmentations = ("id", "r90", "r180", "r270", "fh", "fv", "tr", "atr")
    version = "04.1"

    def __init__(self, thr=None):
        super().__init__(thr)
        s = record_by_slug(self.slug)["proposed_sampler_settings"]
        self.T = float(s["horizon"])
        self.n_range = tuple(int(v) for v in s["steps"])

    def sample_params(self, rng, stratum, n):
        return {"T": self.T, "steps": int(rng.integers(self.n_range[0], self.n_range[1] + 1))}

    def simulate(self, params, rng):
        m = params["steps"]
        d = rng.standard_normal((m, 2)) * np.sqrt(params["T"] / m)
        path = np.vstack([np.zeros((1, 2)), np.cumsum(d, axis=0)])
        return {"path": path}

    def render(self, native, params, n):
        p = native["path"]
        vp = fit_points(p[:, 0], p[:, 1])
        c, r = vp.to_px(p[:, 0], p[:, 1], n)
        img = stroke_polylines([(c, r)], n)
        steps = np.hypot(np.diff(c), np.diff(r))
        return RenderOut(image=img, viewport=vp, observable="support:trace",
                         mask=img >= 128,
                         stats={"max_step_px": float(steps.max()),
                                "frac_steps_below_2px": float((steps < 2).mean())})

    def native_stats(self, native):
        p = native["path"]
        return {"native_shape": list(p.shape), "stopping_reason": "fixed_horizon"}

    def validate(self, native, out, params, thr):
        r = G.GateResult()
        p = native["path"]
        w, h = np.ptp(p[:, 0]), np.ptp(p[:, 1])
        ar = w / h if h > 0 else np.inf
        r.diag.update(aspect=float(ar), **out.stats)
        if not 0.25 <= ar <= 4:
            r.fail("04.aspect")
        if out.stats["frac_steps_below_2px"] < 0.80:
            r.fail("04.step_resolution")
        occ1 = float((out.image >= 128).mean())
        r.diag["one_px_occupied_frac"] = occ1
        if occ1 < 0.02:
            r.fail("04.occupied")
        r.merge(G.gate_S(out.image, thr.shared["S"]), prefix="S")
        return r

    def revalidate_view(self, img, thr):
        return G.gate_S(img, thr.shared["S"])
