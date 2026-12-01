"""19 · Chordal Schramm-Loewner traces (vertical-slit approximation).

Spec: classes/19_loewner-trace.md.  U_j = cumulative sqrt(kappa dt) N(0,1), U_0 = 0;
f_j(z) = U_j + sqrt((z - U_j)^2 - 4 dt) with the root in the closed upper half plane;
tip j = f_0 o ... o f_j (U_j).  kappa ~ U[1.5, 6.5], T = 1, m = 2048.  Quality check
against a coupled 2m refinement (Brownian-bridge midpoints of the same driver).
"""
from __future__ import annotations

import numpy as np
from scipy.spatial import cKDTree

from .. import gates as G
from ..catalogue import record_by_slug
from ..draw import fit_points, stroke_polylines
from .base import Generator, RenderOut


def sqrt_upper(w):
    s = np.sqrt(w.astype(complex))
    return np.where(s.imag < 0, -s, s)


def sle_tips(U: np.ndarray, dt: float) -> np.ndarray:
    """U: driving values U_0..U_{m-1}.  Returns the m tips (vectorised backward maps)."""
    m = U.size
    Z = U.astype(complex).copy()
    for k in range(m - 1, -1, -1):
        Z[k:] = U[k] + sqrt_upper((Z[k:] - U[k]) ** 2 - 4 * dt)
    return Z


def refine_driver(U_full: np.ndarray, kappa: float, dt: float, rng) -> np.ndarray:
    """Brownian-bridge midpoints: U_full has m+1 values; returns 2m+1 values."""
    mid = 0.5 * (U_full[:-1] + U_full[1:]) + np.sqrt(kappa * dt / 4) * rng.standard_normal(U_full.size - 1)
    out = np.empty(2 * U_full.size - 1)
    out[0::2] = U_full
    out[1::2] = mid
    return out


def curve_distance(a: np.ndarray, b: np.ndarray) -> float:
    """Symmetric mean nearest-point distance between two densely sampled curves."""
    pa, pb = np.c_[a.real, a.imag], np.c_[b.real, b.imag]
    da, _ = cKDTree(pb).query(pa)
    db, _ = cKDTree(pa).query(pb)
    return float(0.5 * (da.mean() + db.mean()))


class LoewnerTrace(Generator):
    class_id = 19
    slug = "loewner-trace"
    observable_kind = "curve"
    augmentations = ("id", "fh")
    version = "19.1"
    N_BINS = 5

    def __init__(self, thr=None):
        super().__init__(thr)
        s = record_by_slug(self.slug)["proposed_sampler_settings"]
        self.k = tuple(float(v) for v in s["kappa"])
        self.T, self.m = float(s["T"]), int(s["steps"])

    def sample_stratum(self, rng, parent_index=0):
        return {"kappa_bin": int(rng.integers(self.N_BINS))}

    def sample_params(self, rng, stratum, n):
        lo, hi = self.k
        w = (hi - lo) / self.N_BINS
        a = lo + stratum["kappa_bin"] * w
        return {"kappa": float(rng.uniform(a, a + w)), "T": self.T, "m": self.m}

    def simulate(self, params, rng):
        m, dt = params["m"], params["T"] / params["m"]
        U = np.concatenate([[0.0], np.cumsum(np.sqrt(params["kappa"] * dt) * rng.standard_normal(m))])
        tips = sle_tips(U[:m], dt)
        return {"U": U, "tips": np.concatenate([[0j], tips]), "rng": rng}

    def render(self, native, params, n):
        z = native["tips"]
        vp = fit_points(z.real, z.imag)
        c, r = vp.to_px(z.real, z.imag, n)
        img = stroke_polylines([(c, r)], n)
        return RenderOut(image=img, viewport=vp, observable="curve:sle-trace", mask=img >= 128)

    def native_stats(self, native):
        return {"native_shape": [int(native["tips"].size)], "stopping_reason": "T_reached",
                "min_imag": float(native["tips"].imag.min())}

    def validate(self, native, out, params, thr):
        r = G.gate_C(out.image, thr.shared["C"])
        z = native["tips"]
        mi = float(z.imag.min())
        m, dt = params["m"], params["T"] / params["m"]
        U2 = refine_driver(native["U"], params["kappa"], dt, native["rng"])
        z2 = np.concatenate([[0j], sle_tips(U2[:2 * m], dt / 2)])
        ext = max(np.ptp(z.real), np.ptp(z.imag))
        d = curve_distance(z, z2) / ext
        r.diag.update(min_imag=mi, refinement_distance=d)
        if mi < -1e-9:
            r.fail("19.lower_half_plane")
        if d > 0.02:
            r.fail("19.refinement")
        return r

    def revalidate_view(self, img, thr):
        return G.gate_C(img, thr.shared["C"])
