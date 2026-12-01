"""20 · Harmonic-measure aggregation: walker DLA and dielectric breakdown (DBM).

Spec: classes/20_laplacian-growth.md.  Balanced profiles.
* walker: one centre seed; launch on a rounded uniform angle at radius R+8; 4-neighbour
  walk; attach at the first empty site adjacent to the cluster; relaunch beyond 2R+32 or
  after 1e6 steps; stop at target radius ~ U{48..90}.  Lattice 448^2 (holds the kill
  radius), rendered as the central 256^2 window.
* dbm: disk electrode radius 110 (phi = 1), cluster grounded (phi = 0); four-neighbour
  mean-potential equation solved to max |residual| < 1e-6 (warm-started conjugate
  gradients); p_e ~ phi(v_e)^eta over cluster->free bonds (multiple bonds counted
  separately); eta ~ U[.7, 2]; stop at radius 60.
"""
from __future__ import annotations

import numpy as np

from .. import gates as G
from .. import measures as M
from ..catalogue import record_by_slug
from ..draw import skeleton_stats
from ..kernels import NUMBA_RNG, dla
from ..raster import fixed_viewport
from .base import Generator, RenderOut

NB = ((1, 0), (-1, 0), (0, 1), (0, -1))


def _lap(phi, free):
    """(4 phi - sum of neighbours) on free sites, 0 elsewhere (Dirichlet values in phi)."""
    s = np.zeros_like(phi)
    s[1:, :] += phi[:-1, :]
    s[:-1, :] += phi[1:, :]
    s[:, 1:] += phi[:, :-1]
    s[:, :-1] += phi[:, 1:]
    return np.where(free, 4 * phi - s, 0.0)


def solve_potential(phi, free, tol=1e-6, max_iter=20000):
    """CG on free sites for 4 phi - sum nbr = 0 with Dirichlet phi elsewhere (in place).

    Returns the max |phi - mean(nbrs)| residual (numba kernel; ``solve_potential_np``
    is the NumPy reference used in tests)."""
    from ..kernels import cg_laplace
    _, res = cg_laplace(phi, free, tol, max_iter)
    return float(res)


def solve_potential_np(phi, free, tol=1e-6, max_iter=20000):
    r = -_lap(phi, free)
    p = r.copy()
    rs = float((r * r).sum())
    for _ in range(max_iter):
        if np.abs(r).max() / 4 < tol:
            break
        Ap = _lap(p, free)
        a = rs / float((p * Ap).sum())
        phi += a * p
        r -= a * Ap
        rs2 = float((r * r).sum())
        p = r + (rs2 / rs) * p
        rs = rs2
    return float(np.abs(_lap(phi, free)).max() / 4)


def dbm(side, electrode_r, eta, stop_r, rng):
    full_side, c_full = side, side // 2
    side = 2 * (electrode_r + 2) + 1             # work on the electrode's bounding square
    c = side // 2
    yy, xx = np.mgrid[0:side, 0:side]
    dist = np.hypot(yy - c, xx - c)
    occ = np.zeros((side, side), bool)
    occ[c, c] = True
    electrode = dist >= electrode_r
    phi = np.where(electrode, 1.0, 0.0)
    phi[~electrode & ~occ] = np.clip(np.log(np.maximum(dist[~electrode & ~occ], 1)) /
                                     np.log(electrode_r), 0, 1)
    R, steps, max_res, max_psum_err = 0.0, 0, 0.0, 0.0
    while R < stop_r:
        free = ~electrode & ~occ
        phi[occ] = 0.0
        max_res = max(max_res, solve_potential(phi, free))
        # candidate bonds cluster -> free neighbour, counted once per incident bond
        cand_r, cand_c = [], []
        for dr, dc in NB:
            sh = np.roll(occ, (dr, dc), axis=(0, 1)) & free
            r_, c_ = np.nonzero(sh)
            cand_r.append(r_)
            cand_c.append(c_)
        cr, cc = np.concatenate(cand_r), np.concatenate(cand_c)
        w = np.clip(phi[cr, cc], 0, None) ** eta
        tot = w.sum()
        if not tot > 0:
            raise ValueError("dbm: zero growth probability")
        p = w / tot
        max_psum_err = max(max_psum_err, abs(float(p.sum()) - 1.0))
        k = int(np.searchsorted(np.cumsum(p), rng.random() * p.sum(), side="right"))
        k = min(k, len(p) - 1)
        occ[cr[k], cc[k]] = True
        R = max(R, float(dist[cr[k], cc[k]]))
        steps += 1
    out = np.zeros((full_side, full_side), bool)
    o = c_full - c
    out[o:o + side, o:o + side] = occ
    return out, {"steps": steps, "max_residual": max_res, "max_prob_sum_err": max_psum_err,
                 "R": R}


class LaplacianGrowth(Generator):
    class_id = 20
    slug = "laplacian-growth"
    observable_kind = "support"
    augmentations = ("id", "r90", "r180", "r270", "fh", "fv", "tr", "atr")
    version = "20.1"
    WALK_SIDE = 448

    def __init__(self, thr=None):
        super().__init__(thr)
        self.s = record_by_slug(self.slug)["proposed_sampler_settings"]

    def sample_stratum(self, rng, parent_index=0):
        return {"profile": "walker" if rng.random() < 0.5 else "dbm"}

    def sample_params(self, rng, stratum, n):
        if stratum["profile"] == "walker":
            lo, hi = self.s["walker_stop_radius"]
            return {"profile": "walker", "target_radius": int(rng.integers(lo, hi + 1)),
                    "launch_offset": 8, "kill": "2R+32", "max_steps": 1_000_000}
        return {"profile": "dbm", "eta": float(rng.uniform(*self.s["dbm_eta"])),
                "electrode_radius": int(self.s["electrode_radius"]),
                "stop_radius": int(self.s["dbm_stop_radius"]), "side": 256}

    def simulate(self, params, rng):
        if params["profile"] == "walker":
            occ, npart, rel, R = dla(self.WALK_SIDE, float(params["target_radius"]),
                                     int(rng.integers(2 ** 31)), params["max_steps"])
            o = (self.WALK_SIDE - 256) // 2
            return {"occ": occ[o:o + 256, o:o + 256], "full": occ,
                    "info": {"particles": int(npart), "relaunches": int(rel), "R": float(R),
                             "rng_kernel": NUMBA_RNG}}
        occ, info = dbm(params["side"], params["electrode_radius"], params["eta"],
                        params["stop_radius"], rng)
        return {"occ": occ, "full": occ, "info": info}

    def render(self, native, params, n):
        m = native["occ"]
        img = np.where(m, 255, 0).astype(np.uint8)
        if n != m.shape[0]:
            from ..raster import nearest_sample
            img = np.where(nearest_sample(m, fixed_viewport(0, 0, m.shape[0]), n), 255, 0).astype(np.uint8)
        return RenderOut(image=img, viewport=fixed_viewport(0, 0, m.shape[0]),
                         observable="support:aggregate", mask=img >= 128)

    def native_stats(self, native):
        return {"native_shape": list(native["occ"].shape), "stopping_reason": "target_radius",
                **native["info"]}

    def validate(self, native, out, params, thr):
        r = G.GateResult()
        r.merge(G.gate_S(out.image, thr.shared["S"]), prefix="S")
        m, full = native["occ"], native["full"]
        if full.sum() != m.sum():
            r.fail("20.window_clip")
        nc = M.n_components(m, 4)
        b = M.bbox(m)
        fill = float(m.sum() / ((b[1] - b[0] + 1) * (b[3] - b[2] + 1))) if b else 0.0
        sk = skeleton_stats(m)
        r.diag.update(components4=nc, occupied=int(m.sum()), bbox_fill=fill, **sk,
                      **{k: v for k, v in native["info"].items() if k != "rng_kernel"})
        if nc != 1:
            r.fail("20.components")
        if m.sum() < 250:
            r.fail("20.occupied")
        if not 0.04 <= fill <= 0.70:
            r.fail("20.bbox_fill")
        if sk["endpoints"] < 6:
            r.fail("20.tips")
        if params["profile"] == "dbm":
            if native["info"]["max_prob_sum_err"] > 1e-10:
                r.fail("20.prob_sum")
            if native["info"]["max_residual"] >= 1e-6:
                r.fail("20.solver_residual")
        return r

    def revalidate_view(self, img, thr):
        return G.gate_S(img, thr.shared["S"])
