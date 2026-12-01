"""22 · Optimal channel networks (OCN).

Spec: classes/22_optimal-drainage.md.  96 x 96 lattice, outlet at the middle of the
bottom edge (row 95, col 48, as specified; rendering ISSUES 22-1), four neighbours, unit links.  Initial tree:
each site picks uniformly a neighbour with strictly smaller Manhattan distance to the
outlet.  Single-link rewiring accepted iff H = sum A_i^gamma strictly falls; stop after
5*area consecutive rejections or 200*area proposals (rejected at the cap unless the last
10*area proposals changed H by < 0.1 %).  Edges with A_i >= threshold (12..32) drawn at
fixed aspect (whole lattice -> canvas).  Views: horizontal mirror (keeps the outlet).
"""
from __future__ import annotations

import numpy as np

from .. import gates as G
from ..catalogue import record_by_slug
from ..draw import stroke_segments
from ..kernels import NUMBA_RNG, ocn_optimize
from ..raster import fixed_viewport
from .base import Generator, RenderOut


def initial_tree(side, outlet, rng):
    orow, ocol = divmod(outlet, side)
    parent = np.full(side * side, -1, np.int64)
    for v in range(side * side):
        if v == outlet:
            continue
        r, c = divmod(v, side)
        d = abs(r - orow) + abs(c - ocol)
        opts = []
        for dr, dc in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            rr, cc = r + dr, c + dc
            if 0 <= rr < side and 0 <= cc < side and abs(rr - orow) + abs(cc - ocol) < d:
                opts.append(rr * side + cc)
        parent[v] = opts[int(rng.integers(len(opts)))]
    return parent


def areas(parent, outlet):
    V = parent.size
    A = np.ones(V)
    # order sites by depth (distance to outlet along the tree), accumulate leaves first
    depth = np.zeros(V, np.int64)
    for v in range(V):
        d, u = 0, v
        while u != outlet:
            u = parent[u]
            d += 1
            if d > V:
                raise ValueError("cycle in drainage tree")
        depth[v] = d
    for v in np.argsort(-depth, kind="stable"):
        if v != outlet:
            A[parent[v]] += A[v]
    return A, depth


def energy(A, outlet, gamma):
    m = np.ones(A.size, bool)
    m[outlet] = False
    return float((A[m] ** gamma).sum())


class OptimalDrainage(Generator):
    class_id = 22
    slug = "optimal-drainage"
    observable_kind = "support"
    augmentations = ("id", "fh")
    version = "22.1"

    def __init__(self, thr=None):
        super().__init__(thr)
        s = record_by_slug(self.slug)["proposed_sampler_settings"]
        self.side = int(s["side"])
        self.g = tuple(float(v) for v in s["gamma"])
        self.T = tuple(int(v) for v in s["min_channel_area"])

    def sample_params(self, rng, stratum, n):
        return {"side": self.side, "outlet": [self.side - 1, self.side // 2],
                "gamma": float(rng.uniform(*self.g)),
                "threshold": int(rng.integers(self.T[0], self.T[1] + 1))}

    def simulate(self, params, rng):
        side = params["side"]
        outlet = params["outlet"][0] * side + params["outlet"][1]
        parent = initial_tree(side, outlet, rng)
        A, _ = areas(parent, outlet)
        H0 = energy(A, outlet, params["gamma"])
        area = side * side
        H, k, acc, stalled, snaps = ocn_optimize(parent, A, side, outlet, params["gamma"],
                                                 int(rng.integers(2 ** 31)), 5 * area,
                                                 200 * area, area)
        return {"parent": parent, "A": A, "H0": H0, "H": H, "proposals": int(k),
                "accepted": int(acc), "stalled": bool(stalled), "snaps": snaps,
                "outlet": outlet}

    def _draw(self, native, params, n, mirror=False):
        side, t = params["side"], params["threshold"]
        A, parent = native["A"], native["parent"]
        ch = np.flatnonzero((A >= t) & (np.arange(A.size) != native["outlet"]))
        s = n / side
        r0, c0 = np.divmod(ch, side)
        r1, c1 = np.divmod(parent[ch], side)
        cc0, cc1 = (c0 + 0.5) * s, (c1 + 0.5) * s
        if mirror:
            cc0, cc1 = n - cc0, n - cc1
        return stroke_segments(cc0, (r0 + 0.5) * s, cc1, (r1 + 0.5) * s, n)

    def render(self, native, params, n):
        img = self._draw(native, params, n)
        return RenderOut(image=img, viewport=fixed_viewport(0, 0, params["side"]),
                         observable="support:channels", mask=img >= 128)

    def render_view(self, native, params, parent, n, rng, view_index):
        mirror = view_index > 0
        return (self._draw(native, params, n, mirror) if mirror else parent.image), {"mirror": mirror}

    def native_stats(self, native):
        area = native["A"].size
        return {"native_shape": [int(np.sqrt(area))] * 2,
                "stopping_reason": "stall" if native["stalled"] else "cap",
                "H0_per_area": native["H0"] / area, "H_per_area": native["H"] / area,
                "proposals": native["proposals"], "accepted": native["accepted"],
                "rng_kernel": NUMBA_RNG}

    def validate(self, native, out, params, thr):
        r = G.GateResult()
        r.merge(G.gate_S(out.image, thr.shared["S"]), prefix="S")
        A, parent, outlet = native["A"], native["parent"], native["outlet"]
        try:
            A2, _ = areas(parent, outlet)           # independent recomputation
        except ValueError:
            r.fail("22.cycle")
            return r
        area = A.size
        r.diag.update(A_out=float(A2[outlet]), H_ratio=native["H"] / native["H0"],
                      proposals=native["proposals"], stalled=native["stalled"])
        if A2[outlet] != area or not np.allclose(A2, A):
            r.fail("22.areas")
        if native["H"] >= 0.99 * native["H0"]:
            r.fail("22.energy_drop")
        if not native["stalled"]:
            snaps = native["snaps"]
            if len(snaps) > 11 and abs(snaps[-1] - snaps[-11]) / snaps[-11] >= 1e-3:
                r.fail("22.not_converged")
        ch = (A >= params["threshold"])
        ch[outlet] = True
        kids = np.bincount(parent[ch & (np.arange(area) != outlet)], minlength=area)
        conf = int((kids >= 2).sum())
        r.diag["confluences"] = conf
        if conf < 8:
            r.fail("22.confluences")
        return r

    def revalidate_view(self, img, thr):
        return G.gate_S(img, thr.shared["S"])
