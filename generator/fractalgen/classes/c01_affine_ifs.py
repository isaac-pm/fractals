"""01 · Affine iterated function systems (chaos game, support observable).

Spec: classes/01_affine-ifs.md.  K = U_i S_i(K), S_i(x) = A_i x + t_i.
All maps the spec samples are diagonal (A_i = diag(ax, ay)); chains run in a numba
loop over map indices pre-drawn from the PCG64 physics stream (``affine_scan`` is an
equivalent prefix-scan formulation kept for tests).

Profiles (chosen equally): triangle (3 maps toward the vertices, common r), dust
(4 corners, independent r_i), carpet (sub-grid 3x3 / 4x4 / anisotropic 4x3 chosen
equally; ISSUES 01-1).  Owns the Sierpinski gasket / Rule 90 / Pascal-parity support.
"""
from __future__ import annotations

import itertools
import math

import numpy as np

from .. import gates as G
from .. import measures as M
from ..catalogue import record_by_slug
from ..draw import fit_points, hist_points
from .base import Generator, RenderOut

TRI = [(0.0, 0.0), (1.0, 0.0), (0.5, 0.8660254)]
CORNERS = [(0.0, 0.0), (1.0, 0.0), (0.0, 1.0), (1.0, 1.0)]
D4_CELL = {  # cell maps on an n x n grid (square grids only)
    "id": lambda i, j, n, m: (i, j), "fh": lambda i, j, n, m: (n - 1 - i, j),
    "fv": lambda i, j, n, m: (i, m - 1 - j), "r180": lambda i, j, n, m: (n - 1 - i, m - 1 - j),
    "tr": lambda i, j, n, m: (j, i), "r90": lambda i, j, n, m: (m - 1 - j, i),
    "r270": lambda i, j, n, m: (j, n - 1 - i), "atr": lambda i, j, n, m: (m - 1 - j, n - 1 - i),
}


def affine_scan(a: np.ndarray, b: np.ndarray, x0: float) -> np.ndarray:
    """x_t = a_t x_{t-1} + b_t for t=1..T (1-D), by Hillis-Steele scan of affine maps."""
    A, B = a.astype(float).copy(), b.astype(float).copy()
    s = 1
    while s < len(A):
        A2, B2 = A.copy(), B.copy()
        A2[s:] = A[s:] * A[:-s]
        B2[s:] = A[s:] * B[:-s] + B[s:]
        A, B = A2, B2
        s *= 2
    return A * x0 + B


def chaos_game(maps, rng, chains, burn, hits):
    """maps: list of (ax, bx, ay, by).  Returns retained (x, y)."""
    from ..kernels import chaos_diag
    m = np.asarray(maps, float)
    xs, ys = [], []
    for _ in range(chains):
        idx = rng.integers(0, len(m), size=burn + hits)
        x, y = chaos_diag(m, idx, burn)
        xs.append(x)
        ys.append(y)
    return np.concatenate(xs), np.concatenate(ys)


def collinear(cells) -> bool:
    p = np.asarray(cells, float)
    if len(p) < 3:
        return True
    d = p[1:] - p[0]
    return bool(np.all(np.abs(d[:, 0] * d[0, 1] - d[:, 1] * d[0, 0]) < 1e-12))


def koch_segments(depth: int = 5):
    """Deterministic Koch fixture: complex vertices 0,1/3,1/2+i sqrt3/6,2/3,1."""
    v = [0, 1 / 3, 0.5 + 1j * math.sqrt(3) / 6, 2 / 3, 1]
    maps = [(v[k], v[k + 1] - v[k]) for k in range(4)]
    segs = [(0j, 1 + 0j)]
    for _ in range(depth):
        segs = [(a + s * p, a + s * q) for (p, q) in segs for (a, s) in maps]
    return segs


class AffineIFS(Generator):
    class_id = 1
    slug = "affine-ifs"
    observable_kind = "support"
    augmentations = ("id", "r90", "r180", "r270", "fh", "fv", "tr", "atr")
    version = "01.1"
    PROFILES = ("triangle", "dust", "carpet")
    GRIDS = ("3x3", "4x4", "4x3")

    def __init__(self, thr=None):
        super().__init__(thr)
        s = record_by_slug(self.slug)["proposed_sampler_settings"]
        self.s = s

    def sample_stratum(self, rng, parent_index=0):
        prof = self.PROFILES[int(rng.integers(3))]
        st = {"profile": prof}
        if prof == "carpet":
            st["grid"] = self.GRIDS[int(rng.integers(3))]
        return st

    def sample_params(self, rng, stratum, n):
        prof = stratum["profile"]
        if prof == "triangle":
            r = float(rng.uniform(*self.s["triangle_r"]))
            maps = [(r, (1 - r) * vx, r, (1 - r) * vy) for vx, vy in TRI]
            return {"profile": prof, "r": r, "maps": maps}
        if prof == "dust":
            rs = [float(v) for v in rng.uniform(*self.s["dust_r"], size=4)]
            maps = [(r, (1 - r) * cx, r, (1 - r) * cy) for r, (cx, cy) in zip(rs, CORNERS)]
            return {"profile": prof, "r": rs, "maps": maps}
        nx, ny = (int(v) for v in stratum["grid"].split("x"))
        cells_all = [(i, j) for j in range(ny) for i in range(nx)]
        for _ in range(1000):
            if nx == ny:      # remove 1-5 cells uniformly
                k = int(rng.integers(1, 6))
                drop = set(rng.choice(len(cells_all), size=k, replace=False).tolist())
                cells = [c for t, c in enumerate(cells_all) if t not in drop]
            else:             # anisotropic: select 6-10 cells
                k = int(rng.integers(6, 11))
                pick = sorted(rng.choice(len(cells_all), size=k, replace=False).tolist())
                cells = [cells_all[t] for t in pick]
            rows = {j for _, j in cells}
            cols = {i for i, _ in cells}
            if len(cells) >= 3 and not collinear(cells) and len(rows) >= 2 and len(cols) >= 2:
                break
        else:
            raise ValueError("carpet sampler exhausted")
        maps = [(1 / nx, i / nx, 1 / ny, j / ny) for i, j in cells]
        return {"profile": "carpet", "grid": [nx, ny], "cells": sorted(cells), "maps": maps}

    def canonical_key(self, params):
        if params["profile"] != "carpet":
            return None
        nx, ny = params["grid"]
        ops = D4_CELL if nx == ny else {k: D4_CELL[k] for k in ("id", "fh", "fv", "r180")}
        forms = [tuple(sorted(f(i, j, nx, ny) for i, j in params["cells"])) for f in ops.values()]
        return f"carpet{nx}x{ny}:{min(forms)}"

    def simulate(self, params, rng):
        x, y = chaos_game(params["maps"], rng, int(self.s["chains"]), int(self.s["burn"]),
                          int(self.s["hits_per_chain"]))
        return {"x": x, "y": y, "rng_state_after": None, "rng": rng}

    def render(self, native, params, n):
        vp = fit_points(native["x"], native["y"])
        H, _ = hist_points(native["x"], native["y"], vp, n)
        img = np.where(H > 0, 255, 0).astype(np.uint8)
        return RenderOut(image=img, viewport=vp, observable="support:chaos-game-occupancy",
                         mask=H > 0, stats={"hits": int(H.sum())})

    def native_stats(self, native):
        return {"native_shape": [int(native["x"].size), 2], "stopping_reason": "fixed_hits"}

    def validate(self, native, out, params, thr):
        r = G.GateResult()
        r.merge(G.gate_S(out.image, thr.shared["S"]), prefix="S")
        mask = out.mask
        b = M.bbox(mask)
        if b is None:
            r.fail("01.empty")
            return r
        rm, cm = (b[0] + b[1]) / 2, (b[2] + b[3]) / 2
        rr, cc = np.nonzero(mask)
        quads = {(int(y > rm), int(x > cm)) for y, x in zip(rr[::7], cc[::7])}
        r.diag["occupied_quadrants"] = len(quads)
        if len(quads) < 3:
            r.fail("01.quadrants")
        fit = M.box_dimension_fit(mask)
        r.diag["box_slope"] = fit["slope"]
        if not 0.8 <= fit["slope"] <= 1.98:
            r.fail("01.box_slope")
        # fourfold hit budget: aligned support IoU with the baseline
        x4, y4 = chaos_game(params["maps"], native["rng"], int(self.s["chains"]),
                            int(self.s["burn"]), 4 * int(self.s["hits_per_chain"]))
        H4, _ = hist_points(x4, y4, out.viewport, out.image.shape[0])
        iou4 = M.iou(mask, H4 > 0)
        r.diag["iou_4x_hits"] = iou4
        if iou4 < 0.92:
            r.fail("01.hit_budget_iou")
        return r

    def revalidate_view(self, img, thr):
        return G.gate_S(img, thr.shared["S"])
