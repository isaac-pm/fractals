"""02 · Recursive fractal (Mandelbrot) percolation.

Spec: classes/02_recursive-percolation.md.  Every live cell splits into M^2 equal
children; each child is retained independently with probability p.  Fresh
Bernoulli decisions at every node (a fixed carpet repeats one digit mask: class 01).
"""
from __future__ import annotations

import numpy as np

from .. import gates as G
from .. import raster as R
from ..catalogue import record_by_slug
from .base import Generator, RenderOut


def depth_for(n: int, m: int) -> int:
    """floor(log(n)/log(m)) computed exactly in integers."""
    d, v = 0, 1
    while v * m <= n:
        v *= m
        d += 1
    return d


def simulate_levels(m: int, p: float, depth: int, rng: np.random.Generator):
    """Return the final leaf grid (M^depth square, bool) and per-level diagnostics.

    The full M^l x M^l uniform field is drawn at each level (also under dead
    parents), so RNG consumption per level is independent of the outcome and a
    deeper run is a coupled refinement of a shallower one.
    """
    grid = np.ones((1, 1), dtype=bool)
    distinct_masks, live_counts = [], [1]
    for level in range(1, depth + 1):
        keep = rng.random((m ** level, m ** level)) < p
        children = np.kron(grid, np.ones((m, m), dtype=bool)) & keep
        # child masks of live parents: (parents_r, m, parents_c, m) -> per-parent pattern
        side = m ** (level - 1)
        pat = children.reshape(side, m, side, m).transpose(0, 2, 1, 3).reshape(side * side, m * m)
        live = grid.ravel()
        pats = pat[live]
        nonempty = pats[pats.any(axis=1)]
        distinct_masks.append(int(np.unique(nonempty, axis=0).shape[0]) if len(nonempty) else 0)
        grid = children
        live_counts.append(int(grid.sum()))
        if not grid.any():
            break
    return grid, {"distinct_child_masks": distinct_masks, "live_counts": live_counts}


class RecursivePercolation(Generator):
    class_id = 2
    slug = "recursive-percolation"
    observable_kind = "support"
    augmentations = ("id", "r90", "r180", "r270", "fh", "fv", "tr", "atr")  # D4
    version = "02.1"
    P_BIN = 0.05

    def __init__(self):
        s = record_by_slug(self.slug)["proposed_sampler_settings"]
        self.m_choices = [int(v) for v in s["M_choices"]]
        self.p_range = tuple(float(v) for v in s["retention_p"])
        self.base_side = int(s["side"])

    def _bins(self):
        lo, hi = self.p_range
        nb = int(round((hi - lo) / self.P_BIN))
        return [(lo + i * (hi - lo) / nb, lo + (i + 1) * (hi - lo) / nb) for i in range(nb)]

    def sample_stratum(self, rng, parent_index=0):
        return {"M": int(rng.choice(self.m_choices)), "p_bin": int(rng.integers(len(self._bins())))}

    def sample_params(self, rng, stratum, n):
        lo, hi = self._bins()[stratum["p_bin"]]
        m = stratum["M"]
        # depth uses the spec's literal 256 (base side), not the render size
        return {"M": m, "p": float(rng.uniform(lo, hi)), "depth": depth_for(self.base_side, m)}

    def simulate(self, params, rng):
        grid, diag = simulate_levels(params["M"], params["p"], params["depth"], rng)
        return {"grid": grid, "diag": diag}

    def render(self, native, params, n):
        g = native["grid"]
        vp = R.fixed_viewport(0.0, 0.0, float(g.shape[0]))   # shared unit-square viewport
        img = R.mask_to_u8(R.nearest_sample(g, vp, n))
        return RenderOut(image=img, viewport=vp, observable="support:retained-leaves",
                         mask=img >= 128)

    def native_stats(self, native):
        g = native["grid"]
        return {"native_shape": list(g.shape),
                "stopping_reason": "depth_reached" if g.any() else "extinct",
                "mass_fraction": float(g.mean()),
                **native["diag"]}

    def validate(self, native, out, params, thr):
        c = thr.cls(self.slug)
        g, diag = native["grid"], native["diag"]
        r = G.GateResult()
        m = params["M"]
        if not g.any() or g.shape[0] != m ** params["depth"]:
            r.fail("02.extinct")
            return r
        mass = float(g.mean())
        r.diag["mass_fraction"] = mass
        lo, hi = c["mass_fraction"]
        if not lo <= mass <= hi:
            r.fail("02.mass_fraction")
        sub = g.shape[0] // m
        roots = int(g.reshape(m, sub, m, sub).any(axis=(1, 3)).sum())
        r.diag["occupied_root_children"] = roots
        if roots < c["min_occupied_root_children"]:
            r.fail("02.root_children")
        dm = diag["distinct_child_masks"][1:]  # levels 2..depth
        r.diag["distinct_child_masks"] = diag["distinct_child_masks"]
        if any(v < c["min_distinct_child_masks"] for v in dm):
            r.fail("02.child_mask_diversity")
        r.merge(G.gate_S(out.image, thr.shared["S"]), prefix="S")
        return r

    def revalidate_view(self, img, thr):
        return G.gate_S(img, thr.shared["S"])
