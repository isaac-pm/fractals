"""05 · Conservative multiplicative mass cascade (planar p-model + trinomial profile).

Spec: classes/05_multiplicative-cascade.md.  Each 2x2 split assigns a uniformly
random permutation of a weight vector w (sum 1), so mass is conserved exactly.

* ``binomial`` (spec): w = {p/2, p/2, (1-p)/2, (1-p)/2}, p ~ U[.58,.84].
* ``trinomial`` (ISSUES 05-3): w = {a, b, b, c}, a > b > c, the 2D microcanonical
  analogue of the three-valued multiplier law of Meneveau & Sreenivasan 1991,
  Eq. (4.4).  Its range is confined to the binomial profile's extreme weights so
  that one display interval serves both.

Moments: sum_i m_i^q at level n equals (sum_j w_j^q)^n exactly, so
tau(q) = -log2(sum_j w_j^q); for the binomial weights this is Eq. (2.37) with d=2.

Display (Phase-1 review, ISSUES 05-1): (log m)/depth is mapped linearly onto ONE
interval shared by every parent, [log((1-p_max)/2), log(p_max/2)], and clipped.
p therefore changes contrast (and mean level) visibly.
"""
from __future__ import annotations

import math

import numpy as np

from .. import gates as G
from .. import raster as R
from ..catalogue import record_by_slug
from .base import Generator, RenderOut


def tau(q: float, p: float, d: int = 2) -> float:
    """Meneveau-Sreenivasan Eq. (2.37)."""
    return -math.log2(p ** q + (1 - p) ** q) + (d - 1) * (q - 1)


def tau_weights(q: float, w) -> float:
    return -math.log2(float(np.sum(np.asarray(w, float) ** q)))


def binomial_weights(p: float) -> list[float]:
    return [p / 2, p / 2, (1 - p) / 2, (1 - p) / 2]


def cascade_w(w, depth: int, rng: np.random.Generator):
    """Leaf masses (2^depth square, float64) and |sum-1| per level."""
    w = np.asarray(w, float)
    mass = np.ones((1, 1))
    errs = [abs(float(w.sum()) - 1.0)]
    for _ in range(depth):
        s = mass.shape[0]
        perm = rng.random((s * s, 4)).argsort(axis=1)        # uniform over 24 permutations
        blocks = w[perm].reshape(s, s, 2, 2).transpose(0, 2, 1, 3).reshape(2 * s, 2 * s)
        mass = np.repeat(np.repeat(mass, 2, axis=0), 2, axis=1) * blocks
        errs.append(abs(float(mass.sum()) - 1.0))
    return mass, errs


def cascade(p: float, depth: int, rng: np.random.Generator):
    return cascade_w(binomial_weights(p), depth, rng)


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
    version = "05.2"
    N_BINS = 5
    MIN_GAP = 0.02

    def __init__(self, thr=None):
        super().__init__(thr)
        s = record_by_slug(self.slug)["proposed_sampler_settings"]
        self.p_range = tuple(float(v) for v in s["p"])
        self.depth = int(s["depth"])
        p_max = self.p_range[1]
        # shared display interval for (log m)/depth, from the spec's p range
        self.display_lo = math.log((1 - p_max) / 2)
        self.display_hi = math.log(p_max / 2)
        self.trinomial_fraction = float(self.cfg.get("trinomial_fraction", 0.0))

    def sample_stratum(self, rng, parent_index=0):
        prof = "trinomial" if rng.random() < self.trinomial_fraction else "binomial"
        return {"profile": prof, "bin": int(rng.integers(self.N_BINS))}

    def sample_params(self, rng, stratum, n):
        lo, hi = self.p_range
        width = (hi - lo) / self.N_BINS
        a0 = lo + stratum["bin"] * width
        if stratum["profile"] == "binomial":
            p = float(rng.uniform(a0, a0 + width))
            return {"profile": "binomial", "p": p, "weights": binomial_weights(p),
                    "depth": self.depth}
        # trinomial: heaviest weight a in the binomial's heavy range p/2 (bin-stratified),
        # lightest c in its light range (1-p)/2, b = (1-a-c)/2, require a > b > c.
        for _ in range(1000):
            a = float(rng.uniform(a0, a0 + width)) / 2
            c = float(rng.uniform((1 - hi) / 2, (1 - lo) / 2))
            b = (1 - a - c) / 2
            if a - b >= self.MIN_GAP and b - c >= self.MIN_GAP:
                return {"profile": "trinomial", "weights": [a, b, b, c], "depth": self.depth}
        raise ValueError("trinomial sampler: no admissible weights in this bin")

    def simulate(self, params, rng):
        mass, errs = cascade_w(params["weights"], params["depth"], rng)
        return {"mass": mass, "level_sum_errors": errs}

    def render(self, native, params, n):
        mass = native["mass"]
        vp = R.fixed_viewport(0.0, 0.0, float(mass.shape[0]))
        f = R.nearest_sample(np.log(mass) / params["depth"], vp, n)
        v = (f - self.display_lo) / (self.display_hi - self.display_lo)
        clip = float(np.mean((v < 0) | (v > 1)))
        img = np.rint(255 * np.clip(v, 0, 1)).astype(np.uint8)
        stats = {"display": "fixed-log-mass-per-depth", "interval": [self.display_lo,
                 self.display_hi], "clip_frac": clip, "raw_min": float(f.min()),
                 "raw_max": float(f.max()), "raw_var": float(f.var())}
        return RenderOut(image=img, viewport=vp, observable="field:log-mass-per-depth",
                         stats=stats, raw=f)

    def native_stats(self, native):
        m = native["mass"]
        return {"native_shape": list(m.shape), "stopping_reason": "depth_reached",
                "mass_min": float(m.min()), "mass_max": float(m.max()),
                "distinct_masses": int(np.unique(m).size),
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
        theo = {q: tau_weights(q, params["weights"]) for q in c["tau_q"]}
        r.diag["tau_fit"] = {str(q): slopes[q] for q in slopes}
        r.diag["tau_theory"] = {str(q): theo[q] for q in theo}
        if any(abs(slopes[q] - theo[q]) > c["tau_abs_err_max"] for q in slopes):
            r.fail("05.tau")
        r.merge(G.gate_F(out.raw, out.image, thr.shared["F"]), prefix="F")
        if r.diag["F"]["display_levels"] < c["min_distinct_output_levels"]:
            r.fail("05.output_levels")
        r.diag["display"] = out.stats
        return r

    def revalidate_view(self, img, thr):
        return G.gate_F(img.astype(float), img, thr.shared["F"])
