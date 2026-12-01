"""15 · Invasion percolation (nontrapping site invasion).

Spec: classes/15_invasion-percolation.md.  v_{n+1} = argmin_{v in frontier} u_v with
iid U[0,1) thresholds on a 256 x 256 open lattice, seed at the centre, target radius
~ U{75..110}; stop on the first invaded site at the target radius.  Binary mass on
the original lattice.  Trapping is an optional stratum (not implemented; ISSUES 15-1).
Pooled production label ``percolation-cluster-mass`` with 07.
"""
from __future__ import annotations

import numpy as np

from .. import gates as G
from .. import measures as M
from ..catalogue import record_by_slug
from ..kernels import invasion
from ..raster import fixed_viewport, mask_to_u8, nearest_sample
from .base import Generator, RenderOut


def replay_check(u: np.ndarray, order: np.ndarray, steps) -> int:
    """For each sampled step k, recompute the frontier of the first k invaded sites and
    verify site k is its minimum (threshold, index).  Returns the number of failures."""
    n0, n1 = u.shape
    bad = 0
    for k in steps:
        inv = np.zeros(n0 * n1, bool)
        inv[order[:k]] = True
        im = inv.reshape(n0, n1)
        fr = np.zeros_like(im)
        fr[1:, :] |= im[:-1, :]
        fr[:-1, :] |= im[1:, :]
        fr[:, 1:] |= im[:, :-1]
        fr[:, :-1] |= im[:, 1:]
        fr &= ~im
        idx = np.flatnonzero(fr.ravel())
        best = idx[np.lexsort((idx, u.ravel()[idx]))[0]]
        bad += int(best != order[k])
    return bad


class InvasionPercolation(Generator):
    class_id = 15
    slug = "invasion-percolation"
    observable_kind = "support"
    augmentations = ("id", "r90", "r180", "r270", "fh", "fv", "tr", "atr")
    version = "15.1"

    def __init__(self, thr=None):
        super().__init__(thr)
        s = record_by_slug(self.slug)["proposed_sampler_settings"]
        self.side = int(s["side"])
        self.R = tuple(int(v) for v in s["target_radius"])

    R_BINS = 4

    def sample_stratum(self, rng, parent_index=0):
        return {"radius_bin": int(rng.integers(self.R_BINS))}

    def sample_params(self, rng, stratum, n):
        lo, hi = self.R
        edges = np.linspace(lo, hi + 1, self.R_BINS + 1).round().astype(int)
        b = stratum["radius_bin"]
        return {"side": self.side,
                "target_radius": int(rng.integers(edges[b], edges[b + 1])), "trapping": False}

    def simulate(self, params, rng):
        u = rng.random((params["side"], params["side"]))
        c = params["side"] // 2
        order = invasion(u, c, c, float(params["target_radius"]))
        mask = np.zeros(u.size, bool)
        mask[order] = True
        return {"u": u, "order": order, "mask": mask.reshape(u.shape), "rng": rng}

    def render(self, native, params, n):
        m = native["mask"]
        vp = fixed_viewport(0.0, 0.0, float(m.shape[0]))
        img = mask_to_u8(nearest_sample(m, vp, n))
        return RenderOut(image=img, viewport=vp, observable="support:invaded-mass",
                         mask=img >= 128)

    def native_stats(self, native):
        return {"native_shape": list(native["mask"].shape),
                "stopping_reason": "target_radius", "sites": int(native["order"].size),
                "trapped_fraction": 0.0}

    def validate(self, native, out, params, thr):
        r = G.GateResult()
        r.merge(G.gate_S(out.image, thr.shared["S"]), prefix="S")
        m = native["mask"]
        nc = M.n_components(m, 4)
        r.diag.update(components4=nc, sites=int(m.sum()), trapped_fraction=0.0)
        if nc != 1:
            r.fail("15.components")
        if m.sum() < 300:
            r.fail("15.sites")
        order = native["order"]
        k = len(order)
        steps = np.unique(native["rng"].integers(1, k, size=min(64, k - 1)))
        bad = replay_check(native["u"], order, steps)
        r.diag["replay_failures"] = bad
        if bad:
            r.fail("15.replay")
        return r

    def revalidate_view(self, img, thr):
        return G.gate_S(img, thr.shared["S"])
