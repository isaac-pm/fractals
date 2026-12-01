"""14 · Apollonian circle packings (Descartes reflections, circumferences).

Spec: classes/14_apollonian-packing.md.  Unit enclosing circle (b = -1); inner circles of
radii s and t = 1-s at real centres s-1 and s; third curvature -1 + 1/s + 1/t; fourth
centre x + iy (upper solution).  Breadth-first Descartes reflections
    b'_i = 2 sum_{j != i} b_j - b_i,   w'_i = 2 sum_{j != i} w_j - w_i,   w = b z
(all four indices at the root, j != last replaced afterwards); keep a new circle only if
its radius >= 0.6 final pixels; dedupe centres/radii within 1e-8; cap 200000 nodes.
Unit-disk frame (fixed viewport, 1.10 margin).  Views: rigid rotation + mirror of the
geometry (Moebius views not implemented, ISSUES 14-1).
"""
from __future__ import annotations

import math
from collections import deque

import numpy as np

from .. import gates as G
from ..catalogue import record_by_slug
from ..draw import PointViewport, stroke_circles
from .base import Generator, RenderOut

FRAME = 1.10  # unit-disk frame side = 2 * 1.10


def root_quadruple(s: float):
    t = 1 - s
    b3 = -1 + 1 / s + 1 / t
    r = 1 / b3
    x = ((s + r) ** 2 - (t + r) ** 2 + 1) / 2 + s - 1
    y = math.sqrt(max(0.0, (s + r) ** 2 - (x - s + 1) ** 2))
    b = np.array([-1.0, 1 / s, 1 / t, b3])
    z = np.array([0j, complex(s - 1, 0), complex(s, 0), complex(x, y)])
    return b, z


def pack(s: float, r_min: float, max_nodes: int):
    b, z = root_quadruple(s)
    circles = [(b[k], z[k]) for k in range(4)]
    seen = {(round(z[k].real, 8), round(z[k].imag, 8), round(1 / b[k], 8)) for k in range(4)}
    tang_err = 0.0
    q = deque([(b, b * z, -1)])
    nodes = 0
    while q:
        bb, ww, last = q.popleft()
        for i in range(4):
            if i == last:
                continue
            nb = 2 * (bb.sum() - bb[i]) - bb[i]
            nw = 2 * (ww.sum() - ww[i]) - ww[i]
            if nb <= 0 or 1 / nb < r_min:
                continue
            nz = nw / nb
            key = (round(nz.real, 8), round(nz.imag, 8), round(1 / nb, 8))
            if key in seen:
                continue
            seen.add(key)
            for j in range(4):                      # signed tangency with the other three
                if j != i:
                    zj = ww[j] / bb[j]
                    tang_err = max(tang_err, abs(abs(nz - zj) - abs(1 / nb + 1 / bb[j])))
            circles.append((nb, nz))
            nodes += 1
            if nodes >= max_nodes:
                return circles, tang_err, True
            b2, w2 = bb.copy(), ww.copy()
            b2[i], w2[i] = nb, nw
            q.append((b2, w2, i))
    return circles, tang_err, False


class ApollonianPacking(Generator):
    class_id = 14
    slug = "apollonian-packing"
    observable_kind = "curve"
    augmentations = ("id", "fh")
    version = "14.1"

    def __init__(self, thr=None):
        super().__init__(thr)
        s = record_by_slug(self.slug)["proposed_sampler_settings"]
        self.s_range = tuple(float(v) for v in s["root_s"])
        self.min_px = float(s["minimum_radius_px"])
        self.max_nodes = int(s["max_nodes"])

    def sample_params(self, rng, stratum, n):
        return {"s": float(rng.uniform(*self.s_range)), "min_radius_px": self.min_px,
                "max_nodes": self.max_nodes, "n": n}

    def split_key(self, params):
        return f"s~{int(min(params['s'], 1 - params['s']) / 0.01)}"   # s and 1-s mirror

    def simulate(self, params, rng):
        side = 2 * FRAME
        r_min = params["min_radius_px"] * side / params["n"]
        circles, err, capped = pack(params["s"], r_min, params["max_nodes"])
        b = np.array([c[0] for c in circles])
        z = np.array([c[1] for c in circles])
        return {"b": b, "z": z, "tangency_err": err, "capped": capped}

    def _draw(self, native, n, theta=0.0, mirror=False):
        vp = PointViewport(-FRAME, -FRAME, 2 * FRAME, "unit-disk")
        z = native["z"] * np.exp(1j * theta)
        if mirror:
            z = -z.conjugate()
        rad = np.abs(1 / native["b"])
        c, r = vp.to_px(z.real, z.imag, n)
        return stroke_circles(c, r, rad / vp.side * n, n), vp

    def render(self, native, params, n):
        img, vp = self._draw(native, n)
        return RenderOut(image=img, viewport=vp, observable="curve:circumferences", mask=img >= 128)

    def render_view(self, native, params, parent, n, rng, view_index):
        if view_index == 0:
            return parent.image, {"theta_deg": 0.0, "mirror": False}
        th = float(rng.uniform(0, 2 * math.pi))
        mirror = bool(rng.integers(2))
        img, _ = self._draw(native, n, th, mirror)
        return img, {"theta_deg": round(math.degrees(th), 3), "mirror": mirror}

    def native_stats(self, native):
        return {"native_shape": [int(native["b"].size)], "stopping_reason":
                "capped" if native["capped"] else "min_radius", "circles": int(native["b"].size)}

    def validate(self, native, out, params, thr):
        r = G.gate_C(out.image, thr.shared["C"])
        rad = np.abs(1 / native["b"])
        bins = np.unique(np.floor(np.log2(rad))).size
        r.diag.update(circles=int(rad.size), dyadic_bins=int(bins),
                      tangency_err=native["tangency_err"], capped=native["capped"])
        if rad.size < 35:
            r.fail("14.circles")
        if bins < 4:
            r.fail("14.radius_bins")
        if native["tangency_err"] >= 1e-7:
            r.fail("14.tangency")
        if native["capped"]:
            r.fail("14.capped")
        return r

    def revalidate_view(self, img, thr):
        return G.gate_C(img, thr.shared["C"])
