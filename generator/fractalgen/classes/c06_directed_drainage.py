"""06 · Directed coalescing drainage network (Scheidegger).

Spec: classes/06_directed-drainage.md.  Tilted square lattice (x+y even), 256 rows x
512 columns periodic laterally; each site steps to (x +- 1 mod 512, y + 1) with
probability 1/2; A(v) = 1 + sum of upstream areas.  Edges whose upstream endpoint has
A >= threshold (integer 8..48) are drawn as 1-px strokes in a 256 x 256 window at unit
aspect.  Flow is downward (common orientation); views = cylinder translation of the
window + horizontal mirror.
"""
from __future__ import annotations

import numpy as np

from .. import gates as G
from ..catalogue import record_by_slug
from ..draw import stroke_segments
from ..raster import fixed_viewport
from .base import Generator, RenderOut


def scheidegger(rows, width, rng):
    """Returns eps (rows, width) in {-1,+1} (only valid sites meaningful) and areas A."""
    eps = np.where(rng.random((rows, width)) < 0.5, -1, 1).astype(np.int64)
    valid = (np.add.outer(np.arange(rows), np.arange(width)) % 2) == 0
    A = valid.astype(np.int64)
    for y in range(rows - 1):
        xs = np.flatnonzero(valid[y])
        np.add.at(A[y + 1], (xs + eps[y, xs]) % width, A[y, xs])
    return eps, A, valid


class DirectedDrainage(Generator):
    class_id = 6
    slug = "directed-drainage"
    observable_kind = "support"
    augmentations = ("id", "fh")
    version = "06.2"
    WINDOW = 256                    # spec: "View 256x256 central window" (cells)
    T_BINS = 4

    def __init__(self, thr=None):
        super().__init__(thr)
        s = record_by_slug(self.slug)["proposed_sampler_settings"]
        self.rows, self.width = int(s["rows"]), int(s["width"])
        self.T = tuple(int(v) for v in s["threshold_area"])

    def sample_stratum(self, rng, parent_index=0):
        return {"threshold_bin": int(rng.integers(self.T_BINS))}

    def sample_params(self, rng, stratum, n):
        edges = np.linspace(self.T[0], self.T[1] + 1, self.T_BINS + 1).round().astype(int)
        b = stratum["threshold_bin"]
        return {"rows": self.rows, "width": self.width,
                "threshold": int(rng.integers(edges[b], edges[b + 1]))}

    def simulate(self, params, rng):
        eps, A, valid = scheidegger(params["rows"], params["width"], rng)
        return {"eps": eps, "A": A, "valid": valid}

    def _window(self, native, params, x0, n, mirror=False):
        """Spec window of WINDOW x WINDOW cells drawn at n / WINDOW px per cell (the
        cell window, not the pixel count, fixes the field of view)."""
        eps, A, valid = native["eps"], native["A"], native["valid"]
        W, thr, w = params["width"], params["threshold"], self.WINDOW
        k = n / w
        ys, xs = np.nonzero(valid[:-1] & (A[:-1] >= thr))
        rel = (xs - x0) % W
        keep = rel < w + 1                     # include edges entering from the right
        keep |= rel >= W - 1                   # and from the left (wrap)
        keep &= ys < w                         # rows inside the window
        ys, xs, rel = ys[keep], xs[keep], rel[keep]
        rel = np.where(rel >= W - 1, rel - W, rel)
        c0 = (rel + 0.5) * k
        c1 = (rel + eps[ys, xs] + 0.5) * k     # split at the seam: drawn in unwrapped coords
        r0, r1 = (ys + 0.5) * k, (ys + 1.5) * k
        if mirror:
            c0, c1 = n - c0, n - c1
        return stroke_segments(c0, r0, c1, r1, n), (ys, xs)

    def render(self, native, params, n):
        x0 = (params["width"] - self.WINDOW) // 2
        img, _ = self._window(native, params, x0, n)
        vp = fixed_viewport(float(x0), 0.0, float(self.WINDOW))
        return RenderOut(image=img, viewport=vp, observable="support:channels", mask=img >= 128,
                         stats={"x0": x0})

    def render_view(self, native, params, parent, n, rng, view_index):
        x0 = int(rng.integers(params["width"]))
        mirror = bool(rng.integers(2))
        img, _ = self._window(native, params, x0, n, mirror)
        return img, {"x0": x0, "mirror": mirror}

    def native_stats(self, native):
        A = native["A"]
        return {"native_shape": list(A.shape), "stopping_reason": "all_rows",
                "max_area": int(A.max()), "last_row_area": int(A[-1].sum())}

    def validate(self, native, out, params, thr):
        r = G.GateResult()
        r.merge(G.gate_S(out.image, thr.shared["S"]), prefix="S")
        A, eps, valid = native["A"], native["eps"], native["valid"]
        W, t = params["width"], params["threshold"]
        total = int(valid.sum())
        last = int(A[-1][valid[-1]].sum())
        r.diag.update(last_row_area=last, valid_sites=total)
        if last != total:
            r.fail("06.area_conservation")
        # native graph inside the crop: confluences = sites with 2 drawn incoming edges
        x0 = out.stats["x0"]
        drawn = valid[:-1] & (A[:-1] >= t)
        indeg = np.zeros_like(A)
        ys, xs = np.nonzero(drawn)
        np.add.at(indeg, (ys + 1, (xs + eps[ys, xs]) % W), 1)
        inside = ((np.arange(W) - x0) % W) < self.WINDOW
        conf = int((indeg[:, inside] == 2).sum())
        r.diag["confluences_in_crop"] = conf
        if conf < 8:
            r.fail("06.confluences")
        if indeg.max() > 2 or not np.all(np.abs(eps) == 1):
            r.fail("06.graph")              # outdegree <= 1 and acyclic hold by construction
        return r

    def revalidate_view(self, img, thr):
        return G.gate_S(img, thr.shared["S"])
