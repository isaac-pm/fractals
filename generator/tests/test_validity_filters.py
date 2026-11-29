"""Shared gates and class-specific validity filters, on constructed positives/negatives."""
import math

import numpy as np
import pytest

from fractalgen import gates as G
from fractalgen import measures as M
from fractalgen.classes import get
from fractalgen.classes.c02_recursive_percolation import depth_for, simulate_levels
from fractalgen.classes.c05_multiplicative_cascade import cascade, tau
from fractalgen.classes.c29_additive_ca import evolve
from fractalgen.seeds import rng_from_seed

N = 256


def carpet(level=5, n=243):
    """Sierpinski carpet on 3^level cells (dimension log 8 / log 3 = 1.893)."""
    g = np.ones((1, 1), bool)
    hole = np.ones((3, 3), bool)
    hole[1, 1] = False
    for _ in range(level):
        g = np.kron(g, hole)
    img = np.zeros((N, N), np.uint8)
    img[:n, :n] = np.where(g, 255, 0)
    return img


# ------------------------------------------------------------------ shared gates
def test_gate_S(thr):
    cfg = thr.shared["S"]
    assert not G.gate_S(np.zeros((N, N), np.uint8), cfg).ok                   # empty
    assert "S.occupancy" in G.gate_S(np.full((N, N), 255, np.uint8), cfg).reasons
    small = np.zeros((N, N), np.uint8); small[100:120, 100:120] = 255
    r = G.gate_S(small, cfg)
    assert {"S.bbox_long", "S.bbox_short"} <= set(r.reasons)
    thin = np.zeros((N, N), np.uint8); thin[10:15, 0:250] = 255               # long but flat
    assert G.gate_S(thin, cfg).reasons == ["S.bbox_short"]
    assert G.gate_S(carpet(), cfg).ok
    half = np.full((N, N), 127, np.uint8)                                     # coverage < .5
    assert "S.occupancy" in G.gate_S(half, cfg).reasons


def test_gate_F(thr):
    cfg = thr.shared["F"]
    rng = rng_from_seed(0)
    f = rng.standard_normal((N, N))
    img = np.clip(np.rint((f - f.min()) / np.ptp(f) * 255), 0, 255).astype(np.uint8)
    assert G.gate_F(f, img, cfg).ok
    assert "F.zero_variance" in G.gate_F(np.zeros((N, N)), np.zeros((N, N), np.uint8), cfg).reasons
    bad = f.copy(); bad[0, 0] = np.nan
    assert G.gate_F(bad, img, cfg).reasons == ["F.nonfinite"]
    two = (f > 0).astype(float)
    two_img = (two * 255).astype(np.uint8)
    assert {"F.display_levels", "F.entropy"} <= set(G.gate_F(two, two_img, cfg).reasons)
    sparse = np.zeros((N, N)); sparse[:2, :2] = 1          # p1 == p99
    assert "F.coincident_percentiles" in G.gate_F(sparse, (sparse * 255).astype(np.uint8), cfg).reasons


def test_box_counting_and_gate_L(thr):
    cfg = thr.shared["L"]
    c = carpet()
    fit = M.box_dimension_fit(c >= 128)
    assert abs(fit["slope"] - math.log(8) / math.log(3)) < 0.1
    assert G.gate_L(c >= 128, cfg).ok
    # Solids must fail (ISSUES.md G2): the slope window alone passes the first two
    # (full canvas ~1.96, disk ~1.88); the fill cap + convex-hull gap test reject them.
    sq = np.zeros((N, N), bool); sq[28:228, 28:228] = True
    holed = sq.copy(); holed[120:128, 120:128] = False
    solids = {"full": np.ones((N, N), bool),
              "disk": np.hypot(*np.mgrid[-128:128, -128:128]) < 100,
              "square": sq, "square_one_hole": holed}
    for name, m in solids.items():
        r = G.gate_L(m, cfg)
        assert not r.ok, name
        assert "L.hull_gaps" in r.reasons, name
    assert "L.fill_cap" in G.gate_L(solids["full"], cfg).reasons
    assert M._gate_L_slope(solids["disk"], cfg)[0]       # documents why (a)/(b) are needed
    line = np.zeros((N, N), bool); line[128, :] = True
    assert not G.gate_L(line, cfg).ok                                   # slope 1
    assert not G.gate_L(np.zeros((N, N), bool), cfg).ok
    with pytest.raises(M.MeasurementError):
        M.box_dimension_fit(np.zeros((N, N), bool))
    with pytest.raises(M.MeasurementError):
        M.iou(np.zeros((4, 4)), np.zeros((4, 4)))


def test_degeneracy_audit(thr):
    cfg = thr["audit"]
    block = np.zeros((N, N), np.uint8); block[:200, :200] = 255
    assert "uniform_block" in G.degeneracy_audit(block, cfg, "support")
    assert "nearly_full" in G.degeneracy_audit(np.full((N, N), 255, np.uint8), cfg, "support")
    assert G.degeneracy_audit(carpet(), cfg, "support") == []


# ------------------------------------------------------- 29 additive CA
def test_rule150_population_fixture():
    st = evolve(150, 1025, 256, [0])
    assert st.sum(axis=1)[:4].tolist() == [1, 3, 3, 5]


def test_rule150_trinomial_parity():
    """Single-seed Rule 150 cell (t, x) = coefficient of z^x in (z^-1 + 1 + z)^t mod 2."""
    st = evolve(150, 257, 64, [0])
    poly = np.array([1], dtype=np.int64)
    for t in range(64):
        row = np.zeros(257, np.int64)
        row[128 - t:128 + t + 1] = poly % 2
        assert np.array_equal(row, st[t]), t
        poly = np.convolve(poly, [1, 1, 1]) % 2


def test_rule90_equals_pascal_parity():
    """Rule 90 single seed: cell (t, 2k - t) = C(t, k) mod 2 (equivalence map)."""
    st = evolve(90, 513, 128, [0])
    c = 256
    for t in range(128):
        expect = np.zeros(513, np.uint8)
        for k in range(t + 1):
            expect[c + 2 * k - t] = math.comb(t, k) % 2
        assert np.array_equal(expect, st[t]), t


def test_ca_validate(thr):
    g = get("additive-cellular-automata")
    params = {"rule": 150, "rows": 256, "columns": 1025, "sites": [0]}
    nat = g.simulate(params, None)
    assert g.validate(nat, g.render(nat, params, N), params, thr).ok
    # corrupted evolution is caught by the one-step recurrence check
    bad = {"spacetime": nat["spacetime"].copy()}
    bad["spacetime"][100, 512] ^= 1
    assert "29.recurrence" in g.validate(bad, g.render(bad, params, N), params, thr).reasons
    # a gasket must be rejected even if it arrives as a "multisite" parent
    p90 = dict(params, rule=90, sites=[0, 1])
    gasket = {"spacetime": evolve(90, 1025, 256, [0])}
    r = g.validate(gasket, g.render(gasket, p90, N), p90, thr)
    assert "29.gasket_iou" in r.reasons and r.diag["gasket_iou"] > 0.99
    # exterior contact (would be a wrap/boundary regime)
    near_edge = dict(params, columns=301, sites=[0])
    nat2 = g.simulate(near_edge, None)
    assert "29.edge_contact" in g.validate(nat2, g.render(nat2, near_edge, N), near_edge, thr).reasons


# ------------------------------------------------- 02 recursive percolation
def test_depth_rule():
    assert [depth_for(256, m) for m in (2, 3, 4)] == [8, 5, 4]


def test_recpercolation_validate(thr):
    g = get("recursive-percolation")
    params = {"M": 3, "p": 0.75, "depth": 5}
    nat = g.simulate(params, rng_from_seed(3))
    assert g.validate(nat, g.render(nat, params, N), params, thr).ok
    # extinction
    dead = {"M": 2, "p": 0.01, "depth": 8}
    nd = g.simulate(dead, rng_from_seed(1))
    assert "02.extinct" in g.validate(nd, g.render(nd, dead, N), dead, thr).reasons
    # a deterministic carpet (one digit mask everywhere) fails the diversity rule
    mask = np.array([[1, 1, 1], [1, 0, 1], [1, 1, 0]], bool)
    grid = np.ones((1, 1), bool)
    for _ in range(5):
        grid = np.kron(grid, mask)
    fixed = {"grid": grid, "diag": {"distinct_child_masks": [1, 1, 1, 1, 1]}}
    r = g.validate(fixed, g.render(fixed, params, N), params, thr)
    assert "02.child_mask_diversity" in r.reasons
    # recompute the child-mask diagnostic from the simulator for a fixed mask:
    # p = 1 keeps every child, so every level has a single distinct mask
    _, d = simulate_levels(3, 1.0, 3, rng_from_seed(0))
    assert d["distinct_child_masks"] == [1, 1, 1]
    # too few root children
    one = np.zeros((243, 243), bool); one[:81, :81] = True; one[81:162, :81] = True
    r = g.validate({"grid": one, "diag": {"distinct_child_masks": [1, 2, 2, 2, 2]}},
                   g.render({"grid": one}, params, N), params, thr)
    assert "02.root_children" in r.reasons


# ---------------------------------------------- 05 multiplicative cascade
def _cascade_params(p):
    from fractalgen.classes.c05_multiplicative_cascade import binomial_weights
    return {"profile": "binomial", "p": p, "weights": binomial_weights(p), "depth": 8}


def test_cascade_conservation_and_tau(thr):
    g = get("multiplicative-cascade")
    params = _cascade_params(0.7)
    nat = g.simulate(params, rng_from_seed(5))
    r = g.validate(nat, g.render(nat, params, N), params, thr)
    assert r.ok, r.reasons
    assert max(nat["level_sum_errors"]) < 1e-12
    assert abs(r.diag["tau_fit"]["2"] - tau(2, 0.7)) < 1e-9
    # tau(q) sanity: tau(1) = 0, uniform p=.5 gives tau(q) = 2(q-1)
    assert abs(tau(1, 0.7)) < 1e-12 and abs(tau(3, 0.5) - 4.0) < 1e-12
    # the general weight formula reproduces Eq. (2.37) for binomial weights
    from fractalgen.classes.c05_multiplicative_cascade import tau_weights
    for q in (0.5, 2, 3):
        assert abs(tau_weights(q, params["weights"]) - tau(q, 0.7)) < 1e-12
    # broken conservation is caught
    bad = {"mass": nat["mass"].copy(), "level_sum_errors": nat["level_sum_errors"][:-1] + [1e-3]}
    assert "05.mass_conservation" in g.validate(bad, g.render(bad, params, N), params, thr).reasons
    # wrong measure (moments of a different p) is caught by the tau check
    wrong = _cascade_params(0.6)
    assert "05.tau" in g.validate(nat, g.render(nat, wrong, N), wrong, thr).reasons


def test_cascade_trinomial_profile(thr):
    g = get("multiplicative-cascade")
    for b in range(5):
        params = g.sample_params(rng_from_seed(b), {"profile": "trinomial", "bin": b}, N)
        a_, b_, b2, c_ = params["weights"]
        assert a_ > b_ == b2 > c_ and abs(sum(params["weights"]) - 1) < 1e-15
        nat = g.simulate(params, rng_from_seed(10 + b))
        r = g.validate(nat, g.render(nat, params, N), params, thr)
        assert r.ok, r.reasons
        assert r.diag["display"]["clip_frac"] == 0.0     # inside the shared interval


def test_cascade_p_changes_display():
    """Phase-1 review: with the fixed display, same seed + different p must differ."""
    g = get("multiplicative-cascade")
    imgs = []
    for p in (0.6, 0.8):
        nat = g.simulate(_cascade_params(p), rng_from_seed(42))
        imgs.append(g.render(nat, _cascade_params(p), N).image.astype(int))
    assert np.abs(imgs[0] - imgs[1]).mean() > 10
    assert imgs[1].std() > 1.5 * imgs[0].std()            # higher p => more contrast
    assert np.corrcoef(imgs[0].ravel(), imgs[1].ravel())[0, 1] > 0.99   # same arrangement
