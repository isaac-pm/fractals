"""10 · Bracketed branching grammars (L-systems with a turtle).

Spec: classes/10_branching-grammar.md.  Profiles (Prusinkiewicz-Lindenmayer):
  1.24a  F -> F[+F]F[-F]F        1.24b  F -> F[+F]F[-F][F]
delta ~ U[15, 42] deg, depth ~ U{3..6}, axiom F, turtle from the origin pointing up,
unit steps.  Optional stochastic stratum: each F rewrites with 1.24a w.p. q
(q ~ U[.2,.8]) else 1.24b (inferred sampler; ISSUES 10-1).  Segments are deduplicated
before the degree tests; fit with margin, 1-px stroke.  Views: rigid rotation by a
random angle (+ mirror), re-fitted, as the spec allows rotations as augmentations.
"""
from __future__ import annotations

import math

import numpy as np

from .. import gates as G
from ..catalogue import record_by_slug
from ..draw import fit_points, stroke_segments
from .base import Generator, RenderOut

RULES = {"1.24a": "F[+F]F[-F]F", "1.24b": "F[+F]F[-F][F]"}


def expand(depth: int, profile: str, q: float | None, rng) -> str:
    s = "F"
    for _ in range(depth):
        out = []
        for ch in s:
            if ch == "F":
                if profile == "stochastic":
                    out.append(RULES["1.24a"] if rng.random() < q else RULES["1.24b"])
                else:
                    out.append(RULES[profile])
            else:
                out.append(ch)
        s = "".join(out)
    return s


def turtle(s: str, delta_deg: float):
    """Segments (x0, y0, x1, y1) and the maximum stack depth."""
    d = math.radians(delta_deg)
    x = y = 0.0
    h = math.pi / 2
    stack, segs, maxd = [], [], 0
    for ch in s:
        if ch == "F":
            nx, ny = x + math.cos(h), y + math.sin(h)
            segs.append((x, y, nx, ny))
            x, y = nx, ny
        elif ch == "+":
            h += d
        elif ch == "-":
            h -= d
        elif ch == "[":
            stack.append((x, y, h))
            maxd = max(maxd, len(stack))
        elif ch == "]":
            x, y, h = stack.pop()
    return np.asarray(segs), maxd


def dedup_segments(segs: np.ndarray, decimals=6) -> np.ndarray:
    a = np.round(segs, decimals)
    # undirected: order endpoints
    swap = (a[:, 0] > a[:, 2]) | ((a[:, 0] == a[:, 2]) & (a[:, 1] > a[:, 3]))
    a[swap] = a[swap][:, [2, 3, 0, 1]]
    _, idx = np.unique(a, axis=0, return_index=True)
    return segs[np.sort(idx)]


def graph_degrees(segs: np.ndarray, decimals=6):
    pts = np.round(np.concatenate([segs[:, :2], segs[:, 2:]]), decimals)
    _, inv, cnt = np.unique(pts, axis=0, return_inverse=True, return_counts=True)
    root = np.flatnonzero((np.abs(pts[:, 0]) < 1e-9) & (np.abs(pts[:, 1]) < 1e-9))
    root_id = inv[root[0]] if root.size else -1
    tips = int(((cnt == 1) & (np.arange(cnt.size) != root_id)).sum())
    junctions = int((cnt >= 3).sum())
    return tips, junctions


class BranchingGrammar(Generator):
    class_id = 10
    slug = "branching-grammar"
    observable_kind = "curve"
    augmentations = ("id", "fh")
    version = "10.1"

    def __init__(self, thr=None):
        super().__init__(thr)
        s = record_by_slug(self.slug)["proposed_sampler_settings"]
        self.angle = tuple(float(v) for v in s["angle_degrees"])
        self.depth = tuple(int(v) for v in s["depth"])
        self.q = tuple(float(v) for v in s["stochastic_a_probability"])
        self.stoch_frac = float(self.cfg.get("stochastic_fraction", 1 / 3))

    def sample_stratum(self, rng, parent_index=0):
        if rng.random() < self.stoch_frac:
            return {"profile": "stochastic"}
        return {"profile": "1.24a" if rng.random() < 0.5 else "1.24b"}

    def sample_params(self, rng, stratum, n):
        p = {"profile": stratum["profile"], "delta": float(rng.uniform(*self.angle)),
             "depth": int(rng.integers(self.depth[0], self.depth[1] + 1))}
        if p["profile"] == "stochastic":
            p["q"] = float(rng.uniform(*self.q))
        return p

    def split_key(self, params):
        if params["profile"] == "stochastic":
            return None
        # depth variants share ancestry; nearby angles are near-duplicates
        return f"{params['profile']},delta~{int(params['delta'])}"

    def simulate(self, params, rng):
        s = expand(params["depth"], params["profile"], params.get("q"), rng)
        segs, maxd = turtle(s, params["delta"])
        return {"segs": dedup_segments(segs), "raw_segments": len(segs), "max_stack": maxd}

    def _draw(self, segs, n, theta=0.0, mirror=False):
        c, s_ = math.cos(theta), math.sin(theta)
        x0 = c * segs[:, 0] - s_ * segs[:, 1]
        y0 = s_ * segs[:, 0] + c * segs[:, 1]
        x1 = c * segs[:, 2] - s_ * segs[:, 3]
        y1 = s_ * segs[:, 2] + c * segs[:, 3]
        if mirror:
            x0, x1 = -x0, -x1
        vp = fit_points(np.r_[x0, x1], np.r_[y0, y1])
        a, b = vp.to_px(x0, y0, n)
        cc, d = vp.to_px(x1, y1, n)
        return stroke_segments(a, b, cc, d, n), vp

    def render(self, native, params, n):
        img, vp = self._draw(native["segs"], n)
        return RenderOut(image=img, viewport=vp, observable="curve:branches", mask=img >= 128)

    def render_view(self, native, params, parent, n, rng, view_index):
        if view_index == 0:
            return parent.image, {"theta_deg": 0.0, "mirror": False}
        th = float(rng.uniform(0, 2 * math.pi))
        mirror = bool(rng.integers(2))
        img, _ = self._draw(native["segs"], n, th, mirror)
        return img, {"theta_deg": round(math.degrees(th), 3), "mirror": mirror}

    def native_stats(self, native):
        return {"native_shape": [int(len(native["segs"])), 4], "stopping_reason": "depth",
                "raw_segments": native["raw_segments"], "max_stack": native["max_stack"]}

    def validate(self, native, out, params, thr):
        r = G.gate_C(out.image, thr.shared["C"])
        segs = native["segs"]
        tips, junc = graph_degrees(segs)
        xs, ys = np.r_[segs[:, 0], segs[:, 2]], np.r_[segs[:, 1], segs[:, 3]]
        trans = float(np.ptp(xs) / np.ptp(ys)) if np.ptp(ys) > 0 else 0.0
        r.diag.update(tips=tips, junctions=junc, max_stack=native["max_stack"],
                      transverse_ratio=trans)
        if junc < 8:
            r.fail("10.junctions")
        if tips < 8:
            r.fail("10.tips")
        if native["max_stack"] < 2:
            r.fail("10.stack_depth")
        if trans < 0.15:
            r.fail("10.transverse_span")
        return r

    def revalidate_view(self, img, thr):
        return G.gate_C(img, thr.shared["C"])
