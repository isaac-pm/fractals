"""07 · Critical site-percolation clusters (largest 4-connected cluster).

Spec: classes/07_critical-percolation.md.  X_v = 1{U_v < p}, p = 0.59274621, open
256 x 256 square; render the largest four-connected component on the original square
(ties -> lexicographically smallest occupied coordinate).  Pooled production label
``percolation-cluster-mass`` with 15 (catalogue pilot_label).
"""
from __future__ import annotations

import numpy as np
from scipy import ndimage as ndi

from .. import gates as G
from .. import measures as M
from ..catalogue import record_by_slug
from ..raster import fixed_viewport, mask_to_u8
from .base import Generator, RenderOut


def largest_cluster(X: np.ndarray):
    lab, n = ndi.label(X, structure=M.FOUR)
    if n == 0:
        return np.zeros_like(X, bool), 0, np.zeros(0, int)
    sizes = np.bincount(lab.ravel())[1:]
    # labels are assigned in raster order: argmax picks the first (lexicographically
    # smallest first pixel) among equal sizes
    k = int(np.argmax(sizes)) + 1
    return lab == k, n, sizes


class CriticalPercolation(Generator):
    class_id = 7
    slug = "critical-percolation"
    observable_kind = "support"
    augmentations = ("id", "r90", "r180", "r270", "fh", "fv", "tr", "atr")
    version = "07.1"

    def __init__(self, thr=None):
        super().__init__(thr)
        s = record_by_slug(self.slug)["proposed_sampler_settings"]
        self.p = float(s["site_p"])
        self.side = int(s["side"])

    def sample_params(self, rng, stratum, n):
        return {"p": self.p, "side": self.side}

    def simulate(self, params, rng):
        X = rng.random((params["side"], params["side"])) < params["p"]
        C, ncomp, sizes = largest_cluster(X)
        return {"X": X, "C": C, "n_components": ncomp,
                "size_hist": np.bincount(np.minimum(np.log2(np.maximum(sizes, 1)).astype(int), 20),
                                         minlength=21).tolist()}

    def render(self, native, params, n):
        C = native["C"]
        vp = fixed_viewport(0.0, 0.0, float(C.shape[0]))
        from ..raster import nearest_sample
        img = mask_to_u8(nearest_sample(C, vp, n))
        return RenderOut(image=img, viewport=vp, observable="support:largest-cluster",
                         mask=img >= 128)

    def native_stats(self, native):
        C = native["C"]
        b = M.bbox(C)
        span = [b[1] - b[0] + 1, b[3] - b[2] + 1] if b else [0, 0]
        return {"native_shape": list(C.shape), "stopping_reason": "static",
                "cluster_size": int(C.sum()), "cluster_span": span,
                "n_components": native["n_components"],
                "log2_size_hist": native["size_hist"]}

    def validate(self, native, out, params, thr):
        r = G.GateResult()
        C = native["C"]
        n = C.shape[0]
        r.merge(G.gate_S(out.image, thr.shared["S"]), prefix="S")
        nc = M.n_components(C, 4)
        r.diag["components4"] = nc
        if nc != 1:
            r.fail("07.components")
        b = M.bbox(C)
        span = max(b[1] - b[0] + 1, b[3] - b[2] + 1) if b else 0
        r.diag["max_span"] = span
        if span < 0.45 * n:
            r.fail("07.span")
        return r

    def revalidate_view(self, img, thr):
        return G.gate_S(img, thr.shared["S"])
