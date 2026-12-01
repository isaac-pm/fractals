"""11 · Henon quadratic folding map (attractor support).

Spec: classes/11_henon-map.md.  x' = y + 1 - a x^2, y' = b x.  Half the trials broad
(a in [1.34,1.42], b in [.26,.32]), half narrow ([1.37,1.41] x [.29,.31]); start (0,0),
discard 4096, retain 131072; reject divergence.  Occupied support of the 2-D histogram
on an isotropic fit (the spec allows support or a fixed log-density stratum; support is
used, ISSUES 11-1).  Parameter neighbourhoods share a split (capacity 10-60).
"""
from __future__ import annotations

import math

import numpy as np

from .. import gates as G
from ..catalogue import record_by_slug
from ..draw import fit_points, hist_points
from ..kernels import henon_orbit
from .base import Generator, RenderOut


class HenonMap(Generator):
    class_id = 11
    slug = "henon-map"
    observable_kind = "support"
    augmentations = ("id", "r90", "r180", "r270", "fh", "fv", "tr", "atr")
    version = "11.1"
    NBHD = (0.01, 0.01)

    def __init__(self, thr=None):
        super().__init__(thr)
        self.s = record_by_slug(self.slug)["proposed_sampler_settings"]

    def sample_stratum(self, rng, parent_index=0):
        return {"band": "broad" if rng.random() < 0.5 else "narrow"}

    def sample_params(self, rng, stratum, n):
        k = stratum["band"]
        a = float(rng.uniform(*self.s[f"{k}_a"]))
        b = float(rng.uniform(*self.s[f"{k}_b"]))
        return {"a": a, "b": b, "burn": int(self.s["burn"]), "retained": int(self.s["retained"])}

    def split_key(self, params):
        return f"a~{math.floor(params['a'] / self.NBHD[0])},b~{math.floor(params['b'] / self.NBHD[1])}"

    def simulate(self, params, rng):
        xs, ys, div = henon_orbit(params["a"], params["b"], params["burn"], params["retained"],
                                  0.0, 0.0)
        if div:
            raise ValueError(f"diverged at step {div}")
        return {"x": xs, "y": ys}

    def render(self, native, params, n):
        vp = fit_points(native["x"], native["y"])
        H, _ = hist_points(native["x"], native["y"], vp, n)
        img = np.where(H > 0, 255, 0).astype(np.uint8)
        return RenderOut(image=img, viewport=vp, observable="support:orbit-occupancy",
                         mask=H > 0, stats={"H": H})

    def native_stats(self, native):
        return {"native_shape": [int(native["x"].size), 2], "stopping_reason": "fixed_steps"}

    def validate(self, native, out, params, thr):
        r = G.GateResult()
        r.merge(G.gate_S(out.image, thr.shared["S"]), prefix="S")
        H = out.stats.pop("H")
        p = H[H > 0] / H.sum()
        nb, eff = int((H > 0).sum()), float(1 / (p ** 2).sum())
        r.diag.update(nonempty_bins=nb, effective_bins=eff)
        if nb < 512:
            r.fail("11.bins")
        if eff < 150:
            r.fail("11.effective_bins")
        half = native["x"].size // 2
        hs = []
        for sl in (slice(0, half), slice(half, None)):
            h, _ = hist_points(native["x"][sl], native["y"][sl], out.viewport, 32)
            hs.append(h / h.sum())
        tv = float(0.5 * np.abs(hs[0] - hs[1]).sum())
        r.diag["split_half_tv"] = tv
        if tv > 0.18:
            r.fail("11.transient")
        return r

    def revalidate_view(self, img, thr):
        return G.gate_S(img, thr.shared["S"])
