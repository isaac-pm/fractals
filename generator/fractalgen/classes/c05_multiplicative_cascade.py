"""05 · Conservative multiplicative mass cascade (planar p-model).

Spec: classes/05_multiplicative-cascade.md.  Each 2x2 split assigns the weights
{p/2, p/2, (1-p)/2, (1-p)/2} in an independently, uniformly permuted arrangement,
so mass is conserved exactly.  Theory (Meneveau & Sreenivasan 1991, Eq. 2.37, d=2):

    tau(q) = -log2[p^q + (1-p)^q] + (d-1)(q-1)
"""
from __future__ import annotations

import itertools
import math

import numpy as np

from .. import gates as G
from .. import raster as R
from ..catalogue import record_by_slug
from .base import Generator, RenderOut

# the 6 distinct arrangements of {a,a,b,b} on a 2x2 block; uniform over these is
# the same law as a uniform shuffle of the four weights
ARRANGEMENTS = np.array(sorted(set(itertools.permutations((0, 0, 1, 1)))), dtype=np.int8)


def tau(q: float, p: float, d: int = 2) -> float:
    return -math.log2(p ** q + (1 - p) ** q) + (d - 1) * (q - 1)


def cascade(p: float, depth: int, rng: np.random.Generator):
    """Leaf masses (2^depth square, float64) and |sum-1| per level."""
    w = np.array([p / 2, (1 - p) / 2])
    mass = np.ones((1, 1))
    errs = [0.0]
    for level in range(1, depth + 1):
        s = mass.shape[0]
        idx = rng.integers(0, len(ARRANGEMENTS), size=s * s)
        blocks = w[ARRANGEMENTS[idx]].reshape(s, s, 2, 2).transpose(0, 2, 1, 3).reshape(2 * s, 2 * s)
        mass = np.repeat(np.repeat(mass, 2, axis=0), 2, axis=1) * blocks
        errs.append(abs(float(mass.sum()) - 1.0))
    return mass, errs


def moment_slopes(mass: np.ndarray, qs) -> dict:
    """Fit log(sum m_i^q) against log(cell side) over all dyadic coarse-grainings."""
    n = mass.shape[0]
    levels = int(round(math.log2(n)))
    out = {}
    for q in qs:
        xs, ys = [], []
        for k in range(levels + 1):          # box side 2^k leaves
            b = 2 ** k
            boxes = mass.reshape(n // b, b, n // b, b).sum(axis=(1, 3))
            xs.append(math.log(b / n))
            ys.append(math.log(float((boxes ** q).sum())))
        out[q] = float(np.polyfit(xs, ys, 1)[0])
    return out


class MultiplicativeCascade(Generator):
    class_id = 5
    slug = "multiplicative-cascade"
    observable_kind = "field"
    augmentations = ("id", "r90", "r180", "r270", "fh", "fv", "tr", "atr")  # D4
    version = "05.1"
    N_BINS = 5

    def __init__(self):
        s = record_by_slug(self.slug)["proposed_sampler_settings"]
        self.p_range = tuple(float(v) for v in s["p"])
        self.depth = int(s["depth"])

    def sample_stratum(self, rng, parent_index=0):
        return {"p_bin": int(rng.integers(self.N_BINS))}

    def sample_params(self, rng, stratum, n):
        lo, hi = self.p_range
        w = (hi - lo) / self.N_BINS
        a = lo + stratum["p_bin"] * w
        return {"p": float(rng.uniform(a, a + w)), "depth": self.depth}

    def simulate(self, params, rng):
        mass, errs = cascade(params["p"], params["depth"], rng)
        return {"mass": mass, "level_sum_errors": errs}

    def render(self, native, params, n):
        mass = native["mass"]
        vp = R.fixed_viewport(0.0, 0.0, float(mass.shape[0]))
        logm = R.nearest_sample(np.log(mass), vp, n)   # leaves without interpolation
        img, stats = R.field_display(logm)
        return RenderOut(image=img, viewport=vp, observable="field:log-mass",
                         stats=stats, raw=logm)

    def native_stats(self, native):
        m = native["mass"]
        return {"native_shape": list(m.shape), "stopping_reason": "depth_reached",
                "mass_min": float(m.min()),
                "mass_max": float(m.max()), "distinct_masses": int(np.unique(m).size),
                "max_level_sum_error": float(max(native["level_sum_errors"]))}

    def validate(self, native, out, params, thr):
        c = thr.cls(self.slug)
        r = G.GateResult()
        errs = native["level_sum_errors"]
        r.diag["max_level_sum_error"] = float(max(errs))
        if max(errs) > c["mass_conservation_tol"]:
            r.fail("05.mass_conservation")
        mass = native["mass"]
        if not np.all(np.isfinite(mass)) or not np.all(mass > 0):
            r.fail("05.nonpositive_mass")
            return r
        slopes = moment_slopes(mass, c["tau_q"])
        theo = {q: tau(q, params["p"]) for q in c["tau_q"]}
        r.diag["tau_fit"] = {str(q): slopes[q] for q in slopes}
        r.diag["tau_theory"] = {str(q): theo[q] for q in theo}
        if any(abs(slopes[q] - theo[q]) > c["tau_abs_err_max"] for q in slopes):
            r.fail("05.tau")
        r.merge(G.gate_F(out.raw, out.image, thr.shared["F"]), prefix="F")
        lv = r.diag["F"]["display_levels"]
        if lv < c["min_distinct_output_levels"]:
            r.fail("05.output_levels")
        r.diag["display"] = out.stats
        return r

    def revalidate_view(self, img, thr):
        # D4 permutes pixels only: the raw field is permuted identically
        return G.gate_F(img.astype(float), img, thr.shared["F"])
