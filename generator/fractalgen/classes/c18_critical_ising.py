"""18 · Critical Ising spin clusters (largest geometric same-spin cluster, torus).

Spec: classes/18_critical-ising.md.  K = K_c = log(1+sqrt 2)/2, 256^2 torus, random
+-1 start, Wolff updates until >= 200 lattice-equivalent sweeps (cumulative flipped
sites / N^2).  The largest four-connected same-spin cluster with periodic adjacency is
rendered in a periodic window (views: random periodic translation + D4).  Each parent
is an independent chain.
"""
from __future__ import annotations

import math

import numpy as np
from scipy import ndimage as ndi

from .. import augment as A
from .. import gates as G
from .. import measures as M
from ..catalogue import record_by_slug
from ..dedup import UnionFind
from ..kernels import NUMBA_RNG, wolff
from ..raster import fixed_viewport
from .base import Generator, RenderOut

K_C = math.log(1 + math.sqrt(2)) / 2


def periodic_components(mask: np.ndarray):
    """4-connected components of a boolean array on a torus: (labels, n)."""
    lab, n = ndi.label(mask, structure=M.FOUR)
    if n == 0:
        return lab, 0
    uf = UnionFind(n + 1)
    a, b = lab[0, :], lab[-1, :]
    for x, y in zip(a[(a > 0) & (b > 0)], b[(a > 0) & (b > 0)]):
        uf.union(int(x), int(y))
    a, b = lab[:, 0], lab[:, -1]
    for x, y in zip(a[(a > 0) & (b > 0)], b[(a > 0) & (b > 0)]):
        uf.union(int(x), int(y))
    root = np.array([uf.find(i) for i in range(n + 1)])
    lab2 = root[lab]
    lab2[lab == 0] = 0
    uniq = np.unique(lab2[lab2 > 0])
    remap = np.zeros(n + 1, int)
    remap[uniq] = np.arange(1, len(uniq) + 1)
    return remap[lab2], len(uniq)


def largest_spin_cluster(spins: np.ndarray):
    best, best_size, sign = None, -1, 0
    for s in (1, -1):
        lab, n = periodic_components(spins == s)
        if n == 0:
            continue
        sizes = np.bincount(lab.ravel())[1:]
        k = int(np.argmax(sizes))
        if sizes[k] > best_size:
            best, best_size, sign = lab == k + 1, int(sizes[k]), s
    return best, sign


def energy_per_bond(spins):
    return float(-(spins * np.roll(spins, 1, 0)).mean() / 2 - (spins * np.roll(spins, 1, 1)).mean() / 2)


def pilot_equilibration(L=256, burn_sweeps=200, measure_sweeps=200, seed=0):
    """Ordered vs disordered start: mean energy per bond and mean |m| after burn."""
    rng = np.random.default_rng(seed)
    out = {}
    for start in ("ordered", "disordered"):
        s = np.ones((L, L), np.int8) if start == "ordered" else \
            rng.choice(np.array([-1, 1], np.int8), (L, L))
        wolff(s, K_C, burn_sweeps * L * L, int(rng.integers(2 ** 31)))
        es, ms = [], []
        for _ in range(measure_sweeps):
            wolff(s, K_C, L * L, int(rng.integers(2 ** 31)))
            es.append(energy_per_bond(s))
            ms.append(abs(float(s.mean())))
        out[start] = {"energy_per_bond": float(np.mean(es)), "abs_m": float(np.mean(ms))}
    out["d_energy"] = abs(out["ordered"]["energy_per_bond"] - out["disordered"]["energy_per_bond"])
    out["d_abs_m"] = abs(out["ordered"]["abs_m"] - out["disordered"]["abs_m"])
    return out


class CriticalIsing(Generator):
    class_id = 18
    slug = "critical-ising"
    observable_kind = "support"
    augmentations = ("id", "r90", "r180", "r270", "fh", "fv", "tr", "atr")
    version = "18.1"

    def __init__(self, thr=None):
        super().__init__(thr)
        s = record_by_slug(self.slug)["proposed_sampler_settings"]
        self.side = int(s["side"])
        self.burn = int(s["min_burn_sweeps"])

    def sample_params(self, rng, stratum, n):
        return {"K": K_C, "side": self.side, "burn_sweeps": self.burn}

    def simulate(self, params, rng):
        L = params["side"]
        spins = rng.choice(np.array([-1, 1], np.int8), (L, L))
        nc, flipped = wolff(spins, params["K"], params["burn_sweeps"] * L * L,
                            int(rng.integers(2 ** 31)))
        C, sign = largest_spin_cluster(spins)
        return {"spins": spins, "C": C, "sign": sign, "clusters": nc, "flipped": flipped}

    def render(self, native, params, n):
        C = native["C"]
        vp = fixed_viewport(0.0, 0.0, float(C.shape[0]))
        img = np.where(C, 255, 0).astype(np.uint8)
        if n != C.shape[0]:
            from ..raster import nearest_sample
            img = np.where(nearest_sample(C, vp, n), 255, 0).astype(np.uint8)
        return RenderOut(image=img, viewport=vp, observable="support:largest-spin-cluster",
                         mask=img >= 128)

    def render_view(self, native, params, parent, n, rng, view_index):
        dy, dx = (int(v) for v in rng.integers(0, parent.image.shape[0], size=2))
        img = np.roll(parent.image, (dy, dx), axis=(0, 1))
        op = A.choose_op(rng, self.augmentations, view_index)
        return A.apply(op, img), {"roll": [dy, dx], "op": op}

    def native_stats(self, native):
        L = native["spins"].shape[0]
        return {"native_shape": [L, L], "stopping_reason": "burn_sweeps_reached",
                "wolff_clusters": int(native["clusters"]),
                "sweeps": native["flipped"] / L / L, "cluster_mass": int(native["C"].sum()),
                "cluster_sign": int(native["sign"]), "rng_kernel": NUMBA_RNG}

    def validate(self, native, out, params, thr):
        r = G.GateResult()
        r.merge(G.gate_S(out.image, thr.shared["S"]), prefix="S")
        s = native["spins"]
        if not ((s == 1).any() and (s == -1).any()):
            r.fail("18.one_sign")
        _, n = periodic_components(native["C"])
        r.diag.update(periodic_components=n, cluster_mass=int(native["C"].sum()),
                      sweeps=native["flipped"] / s.size)
        if n != 1:
            r.fail("18.components")
        return r

    def revalidate_view(self, img, thr):
        return G.gate_S(img, thr.shared["S"])
