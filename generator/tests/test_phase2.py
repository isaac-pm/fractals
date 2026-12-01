"""Phase-2 fixtures (spec-stated analytic/numerical checks) and per-class determinism."""
import math

import numpy as np
import pytest

from fractalgen import measures as M
from fractalgen.classes import available, get
from fractalgen.pipeline import generate_parent
from fractalgen.seeds import rng_from_seed

N = 256
FAST = [s for s in available() if s not in ("laplacian-growth",)]


@pytest.mark.parametrize("slug", FAST)
def test_determinism_all_classes(slug, thr):
    a = generate_parent(slug, 1, 5, N, 100, thr.data, 2)
    b = generate_parent(slug, 1, 5, N, 100, thr.data, 2)
    assert a["accepted"], a["failures"][-1]["reasons"] if a["failures"] else None
    assert a["params"] == b["params"]
    assert M.image_hash(a["image"]) == M.image_hash(b["image"])
    assert [v["hash"] for v in a["views"]] == [v["hash"] for v in b["views"]]


# ---------------------------------------------------------------- 01 affine IFS
def test_gasket_and_koch_fixtures(thr):
    from fractalgen.classes.c01_affine_ifs import TRI, affine_scan, koch_segments
    from fractalgen.kernels import chaos_diag
    g = get("affine-ifs")
    maps = [(0.5, 0.5 * vx, 0.5, 0.5 * vy) for vx, vy in TRI]
    p = {"profile": "triangle", "r": 0.5, "maps": maps}
    nat = g.simulate(p, rng_from_seed(0))
    out = g.render(nat, p, N)
    slope = M.box_dimension_fit(out.mask)["slope"]
    assert abs(slope - math.log(3) / math.log(2)) < 0.18
    assert g.validate(nat, out, p, thr).ok
    # numba loop == prefix-scan formulation
    idx = rng_from_seed(1).integers(0, 3, 5000)
    m = np.asarray(maps)
    x, _ = chaos_diag(m, idx, 0)
    assert np.allclose(x, affine_scan(m[idx, 0], m[idx, 1], 0.0))
    # Koch fixture: box slope near log 4 / log 3 on its own rendering
    from fractalgen.draw import fit_points, stroke_segments
    segs = np.array(koch_segments(5))
    xs, ys = np.r_[segs[:, 0].real, segs[:, 1].real], np.r_[segs[:, 0].imag, segs[:, 1].imag]
    vp = fit_points(xs, ys)
    a, b = vp.to_px(segs[:, 0].real, segs[:, 0].imag, N)
    c, d = vp.to_px(segs[:, 1].real, segs[:, 1].imag, N)
    img = stroke_segments(a, b, c, d, N)
    assert abs(M.box_dimension_fit(img >= 128)["slope"] - math.log(4) / math.log(3)) < 0.2


def test_carpet_canonical_key_is_d4_invariant():
    g = get("affine-ifs")
    cells = [(0, 0), (1, 0), (2, 0), (0, 1), (0, 2)]
    flipped = [(2 - i, j) for i, j in cells]
    k1 = g.canonical_key({"profile": "carpet", "grid": [3, 3], "cells": cells})
    k2 = g.canonical_key({"profile": "carpet", "grid": [3, 3], "cells": flipped})
    assert k1 == k2


# ------------------------------------------------------------ 03 Weierstrass
def test_weierstrass_harmonics_and_spectrum(thr):
    from fractalgen.classes.c03_weierstrass import harmonics
    assert harmonics(2, 1.0, 256) == 8          # 2^7 = 128 <= 128
    g = get("weierstrass-graph")
    p = {"b": 3, "D": 1.5, "lam": 3 ** -0.5}
    out = g.render({}, p, N)
    r = g.validate({}, out, p, thr)
    assert r.ok and r.diag["spectral_peaks_found"] >= 2


# ------------------------------------------------------- 06 directed drainage
def test_scheidegger_conservation():
    from fractalgen.classes.c06_directed_drainage import scheidegger
    eps, A, valid = scheidegger(64, 128, rng_from_seed(2))
    assert A[-1][valid[-1]].sum() == valid.sum()
    assert set(np.unique(eps)) == {-1, 1}


# ------------------------------------------------------ 07 / 15 percolation
def test_largest_cluster_tie_break():
    from fractalgen.classes.c07_critical_percolation import largest_cluster
    X = np.zeros((6, 6), bool)
    X[0, 3:5] = True        # size 2, first pixel (0,3)
    X[4, 0:2] = True        # size 2, first pixel (4,0)
    C, _, _ = largest_cluster(X)
    assert C[0, 3] and not C[4, 0]


def test_invasion_replay():
    from fractalgen.classes.c15_invasion_percolation import replay_check
    from fractalgen.kernels import invasion
    u = rng_from_seed(3).random((64, 64))
    order = invasion(u, 32, 32, 20.0)
    assert replay_check(u, order, range(1, len(order))) == 0
    bad = order.copy()
    bad[[5, 6]] = bad[[6, 5]]
    assert replay_check(u, bad, [5]) == 1


# ------------------------------------------------------------- 09 Newton
def test_newton_regular_polygon_fixture(thr):
    g = get("newton-basins")
    roots = [[math.cos(2 * math.pi * k / 3), math.sin(2 * math.pi * k / 3)] for k in range(3)]
    p = {"d": 3, "roots": roots, "width": 3.4}
    out = g.render({}, p, N)
    r = g.validate({}, out, p, thr)
    fr = r.diag["basin_fractions"]
    # the square window is mirror- but not 3-fold symmetric: conjugate basins match
    assert abs(fr[1] - fr[2]) < 1e-3 and abs(fr[0] - fr[1]) < 0.03
    assert r.diag["unresolved"] < 0.02


# --------------------------------------------------------- 11 Henon anchor
def test_henon_anchor_fixture(thr):
    g = get("henon-map")
    p = {"a": 1.4, "b": 0.3, "burn": 4096, "retained": 131072}
    nat = g.simulate(p, None)
    assert g.validate(nat, g.render(nat, p, N), p, thr).ok


# --------------------------------------------------------- 13 graph-directed
def test_gdifs_dimension_and_affine_replay(thr):
    from fractalgen.classes.c13_graph_directed_ifs import BASE, fixed_mask_carpet, gd_render
    img = gd_render(BASE, 8)
    slope = M.box_dimension_fit(img)["slope"]
    assert abs(slope - math.log2((3 + math.sqrt(5)) / 2)) < 0.2
    g = get("graph-directed-ifs")
    carpet = fixed_mask_carpet((0, 1, 3), 8)                # a fixed digit mask everywhere
    p = {"depth": 8}
    from fractalgen.raster import fixed_viewport
    from fractalgen.classes.base import RenderOut
    out = RenderOut(np.where(carpet, 255, 0).astype(np.uint8), fixed_viewport(0, 0, 256), "x")
    r = g.validate({"img": carpet}, out, p, thr)
    assert "13.affine_replay" in r.reasons and "13.depth2_masks" in r.reasons


# ---------------------------------------------------------- 14 Apollonian
def test_apollonian_tangency_and_symmetry():
    from fractalgen.classes.c14_apollonian import pack, root_quadruple
    b, z = root_quadruple(0.3)
    assert abs(abs(z[3]) - (1 - 1 / b[3])) < 1e-12          # internally tangent to unit circle
    circles, err, capped = pack(0.3, 0.01, 200000)
    assert err < 1e-7 and not capped and len(circles) > 35


# ------------------------------------------------------------ 16 ballistic
def test_ballistic_kernel_matches_reference():
    from fractalgen.kernels import ballistic
    cols = rng_from_seed(4).integers(0, 16, 500)
    h = np.zeros(16, int)
    for i in cols:
        h[i] = max(h[i - 1], h[i] + 1, h[(i + 1) % 16])
    assert np.array_equal(ballistic(16, cols), h)


# ------------------------------------------------------------------ 17 fBm
@pytest.mark.parametrize("H", [0.25, 0.75])
def test_fbm_variogram_and_exact_reference(H):
    from fractalgen.classes.c17_fbm_field import exact_fbm, spectral_fbm, variogram
    Z = spectral_fbm(H, 512, 256, rng_from_seed(5))
    vx, vy = variogram(Z, (2, 4, 8, 16, 32))
    lags = np.log([2, 4, 8, 16, 32])
    assert abs(np.polyfit(lags, np.log(vx), 1)[0] - 2 * H) < 0.4
    # exact small-grid reference: ensemble variogram slope at lags 1,2,4
    vs = []
    for s in range(20):
        E = exact_fbm(H, 24, rng_from_seed(100 + s))
        vs.append([np.mean((E[:, l:] - E[:, :-l]) ** 2) for l in (1, 2, 4)])
    sl = np.polyfit(np.log([1, 2, 4]), np.log(np.mean(vs, axis=0)), 1)[0]
    assert abs(sl - 2 * H) < 0.15


# ----------------------------------------------------------------- 18 Ising
def test_periodic_components_wrap():
    from fractalgen.classes.c18_critical_ising import periodic_components
    m = np.zeros((8, 8), bool)
    m[3, 0:2] = True
    m[3, 6:8] = True
    _, n = periodic_components(m)
    assert n == 1


# ------------------------------------------------------------------- 19 SLE
def test_sle_straight_drive_fixture():
    from fractalgen.classes.c19_sle import sle_tips
    m, T = 2048, 1.0
    tips = sle_tips(np.zeros(m), T / m)
    assert abs(tips[-1] - 2j * math.sqrt(T)) < 1e-8
    assert tips.imag.min() >= -1e-9


# ------------------------------------------------------------- 20 DBM / DLA
def test_dbm_solver_and_probabilities():
    from fractalgen.classes.c20_laplacian_growth import dbm, solve_potential, solve_potential_np
    occ, info = dbm(256, 110, 1.2, 12, rng_from_seed(6))
    assert info["max_prob_sum_err"] < 1e-10 and info["max_residual"] < 1e-6
    assert M.n_components(occ, 4) == 1
    # numba CG == NumPy CG on a small problem
    free = np.ones((40, 40), bool)
    free[0, :] = free[-1, :] = free[:, 0] = free[:, -1] = False
    free[20, 20] = False
    a = np.zeros((40, 40))
    a[0, :] = 1.0
    b = a.copy()
    solve_potential(a, free, 1e-9)
    solve_potential_np(b, free, 1e-9)
    assert np.abs(a - b).max() < 1e-7


def test_dla_connected():
    from fractalgen.kernels import dla
    occ, n, _, R = dla(448, 30.0, 3, 10 ** 6)
    assert occ.sum() == n and M.n_components(occ, 4) == 1 and R >= 30


# ------------------------------------------------------------- 21 Levy
def test_stable_sampler_scaling():
    from fractalgen.classes.c21_levy_flight import iqr, symmetric_stable
    for a in (1.2, 1.8):
        d = symmetric_stable(a, (200000,), rng_from_seed(7))
        m8 = d[: len(d) // 8 * 8].reshape(-1, 8).sum(axis=1)
        assert abs(iqr(m8) / iqr(d) / 8 ** (1 / a) - 1) < 0.1


# ------------------------------------------------------------------- 22 OCN
def test_ocn_lowers_energy_and_keeps_tree():
    from fractalgen.classes.c22_optimal_drainage import areas, energy, initial_tree
    from fractalgen.kernels import ocn_optimize
    side = 24
    outlet = (side - 1) * side + side // 2
    parent = initial_tree(side, outlet, rng_from_seed(8))
    A, _ = areas(parent, outlet)
    H0 = energy(A, outlet, 0.5)
    H, *_ = ocn_optimize(parent, A, side, outlet, 0.5, 1, 5 * side * side, 200 * side * side,
                         side * side)
    A2, _ = areas(parent, outlet)
    assert np.allclose(A, A2) and A2[outlet] == side * side
    assert H < H0 and abs(energy(A2, outlet, 0.5) - H) < 1e-6 * H
