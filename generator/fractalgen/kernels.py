"""Sequential kernels compiled with numba.

Randomness: kernels with a fixed, known number of draws receive arrays drawn from
the parent's NumPy PCG64 physics stream.  Kernels whose number of draws is
open-ended (DLA walks, Wolff clusters, OCN proposals) are seeded with a 32-bit seed
drawn from that same stream and use numba's internal per-thread MT19937 (recorded
in metadata as ``rng_kernel``).  Both are deterministic on one backend.
"""
from __future__ import annotations

import math

import numba
import numpy as np

NUMBA_RNG = "numba-internal MT19937 seeded from PCG64 physics stream (32-bit)"


# ----------------------------------------------------------------- Henon (11)
@numba.njit(cache=True)
def henon_orbit(a, b, burn, keep, x0, y0):
    xs = np.empty(keep)
    ys = np.empty(keep)
    x, y = x0, y0
    for i in range(burn + keep):
        x, y = 1.0 + y - a * x * x, b * x
        if not (math.isfinite(x) and math.isfinite(y)) or x * x + y * y > 1e8:
            return xs, ys, i + 1          # diverged at step i+1
        if i >= burn:
            xs[i - burn] = x
            ys[i - burn] = y
    return xs, ys, 0


# ------------------------------------------------------ ballistic deposition (16)
@numba.njit(cache=True)
def ballistic(L, cols):
    h = np.zeros(L, np.int64)
    for i in cols:
        left = h[i - 1] if i > 0 else h[L - 1]
        right = h[i + 1] if i < L - 1 else h[0]
        v = h[i] + 1
        if left > v:
            v = left
        if right > v:
            v = right
        h[i] = v
    return h


# ------------------------------------------------------- invasion percolation (15)
@numba.njit(cache=True)
def _less(ka, ia, kb, ib):
    return ka < kb or (ka == kb and ia < ib)


@numba.njit(cache=True)
def invasion(u, cr, cc, radius):
    """Nontrapping site invasion from (cr, cc) on an open n x n lattice.

    Min-heap keyed by (threshold, site index).  Stops after invading the first site at
    Euclidean distance >= radius.  Returns the invasion order (flat indices)."""
    n0, n1 = u.shape
    N = n0 * n1
    inq = np.zeros(N, np.bool_)
    inv = np.zeros(N, np.bool_)
    hk = np.empty(N)
    hi = np.empty(N, np.int64)
    hs = 0
    order = np.empty(N, np.int64)
    no = 0
    start = cr * n1 + cc
    inv[start] = True
    order[no] = start
    no += 1
    cur = start
    while True:
        r, c = cur // n1, cur % n1
        for dr, dc in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            rr, c2 = r + dr, c + dc
            if 0 <= rr < n0 and 0 <= c2 < n1:
                j = rr * n1 + c2
                if not inq[j] and not inv[j]:
                    inq[j] = True
                    k = hs
                    hs += 1
                    hk[k] = u[rr, c2]
                    hi[k] = j
                    while k > 0:                         # sift up
                        p = (k - 1) // 2
                        if _less(hk[k], hi[k], hk[p], hi[p]):
                            hk[k], hk[p] = hk[p], hk[k]
                            hi[k], hi[p] = hi[p], hi[k]
                            k = p
                        else:
                            break
        if hs == 0:
            break
        cur = hi[0]
        hs -= 1
        hk[0] = hk[hs]
        hi[0] = hi[hs]
        k = 0
        while True:                                      # sift down
            l, rgt, m = 2 * k + 1, 2 * k + 2, k
            if l < hs and _less(hk[l], hi[l], hk[m], hi[m]):
                m = l
            if rgt < hs and _less(hk[rgt], hi[rgt], hk[m], hi[m]):
                m = rgt
            if m == k:
                break
            hk[k], hk[m] = hk[m], hk[k]
            hi[k], hi[m] = hi[m], hi[k]
            k = m
        inv[cur] = True
        order[no] = cur
        no += 1
        r, c = cur // n1, cur % n1
        if (r - cr) ** 2 + (c - cc) ** 2 >= radius * radius:
            break
    return order[:no]


# ------------------------------------------------------------------- DLA (20)
@numba.njit(cache=True)
def dla(side, target_radius, seed, max_steps):
    """On-lattice walker DLA (4-neighbour, site sticking on first adjacent empty site).

    Launch on a rounded uniform angle at radius R+8 (R = current max radius); kill and
    relaunch beyond 2R+32 or after max_steps.  Returns the cluster mask and counters."""
    np.random.seed(seed)
    occ = np.zeros((side, side), np.bool_)
    c0 = side // 2
    occ[c0, c0] = True
    R = 0.0
    n_particles = 1
    relaunches = 0
    while R < target_radius:
        th = np.random.random() * 2 * math.pi
        rl = R + 8.0
        r = c0 + int(round(rl * math.sin(th)))
        c = c0 + int(round(rl * math.cos(th)))
        kill2 = (2 * R + 32) ** 2
        steps = 0
        while True:
            if (occ[r + 1, c] or occ[r - 1, c] or occ[r, c + 1] or occ[r, c - 1]) and not occ[r, c]:
                occ[r, c] = True
                n_particles += 1
                d = math.sqrt((r - c0) ** 2 + (c - c0) ** 2)
                if d > R:
                    R = d
                break
            k = np.random.randint(4)
            if k == 0:
                r += 1
            elif k == 1:
                r -= 1
            elif k == 2:
                c += 1
            else:
                c -= 1
            steps += 1
            if (r - c0) ** 2 + (c - c0) ** 2 > kill2 or steps >= max_steps \
                    or r < 1 or c < 1 or r > side - 2 or c > side - 2:
                relaunches += 1
                th = np.random.random() * 2 * math.pi
                r = c0 + int(round(rl * math.sin(th)))
                c = c0 + int(round(rl * math.cos(th)))
                steps = 0
    return occ, n_particles, relaunches, R


# ------------------------------------------------------------------ Wolff (18)
@numba.njit(cache=True)
def wolff(spins, K, min_flipped, seed):
    """Wolff cluster updates on a periodic L x L lattice until the cumulative number of
    flipped sites reaches min_flipped.  Returns (n_clusters, flipped)."""
    np.random.seed(seed)
    L = spins.shape[0]
    padd = 1.0 - math.exp(-2.0 * K)
    stack = np.empty(L * L * 4 + 4, np.int64)
    mark = np.zeros((L, L), np.int64)
    stamp = 0
    flipped = 0
    nc = 0
    while flipped < min_flipped:
        stamp += 1
        r0, c0 = np.random.randint(L), np.random.randint(L)
        s0 = spins[r0, c0]
        sp = 0
        stack[sp] = r0 * L + c0
        sp += 1
        mark[r0, c0] = stamp
        size = 0
        while sp > 0:
            sp -= 1
            v = stack[sp]
            r, c = v // L, v % L
            spins[r, c] = -s0
            size += 1
            for dr, dc in ((1, 0), (L - 1, 0), (0, 1), (0, L - 1)):
                rr, cc = (r + dr) % L, (c + dc) % L
                if mark[rr, cc] != stamp and spins[rr, cc] == s0:
                    if np.random.random() < padd:
                        mark[rr, cc] = stamp
                        stack[sp] = rr * L + cc
                        sp += 1
        flipped += size
        nc += 1
    return nc, flipped


# -------------------------------------------------------------------- OCN (22)
@numba.njit(cache=True)
def ocn_optimize(parent, A, side, outlet, gamma, seed, stall, cap, snap):
    """Single-link rewiring accepted iff H = sum_{i != outlet} A_i^gamma strictly falls.

    Stops after `stall` consecutive rejections or `cap` proposals.  H is snapshotted
    every `snap` proposals.  Returns (H, proposals, accepted, stopped_by_stall, Hsnaps)."""
    np.random.seed(seed)
    V = side * side
    onpath = np.zeros(V, np.int64)
    stamp = 0
    H = 0.0
    for v in range(V):
        if v != outlet:
            H += A[v] ** gamma
    nsnap = cap // snap + 2
    snaps = np.empty(nsnap)
    ns = 0
    snaps[ns] = H
    ns += 1
    rej = 0
    acc = 0
    k = 0
    pathp = np.empty(V, np.int64)
    pathj = np.empty(V, np.int64)
    while k < cap and rej < stall:
        k += 1
        if k % snap == 0:
            snaps[ns] = H
            ns += 1
        i = np.random.randint(V)
        if i == outlet:
            rej += 1
            continue
        d = np.random.randint(4)
        r, c = i // side, i % side
        if d == 0:
            r += 1
        elif d == 1:
            r -= 1
        elif d == 2:
            c += 1
        else:
            c -= 1
        if r < 0 or c < 0 or r >= side or c >= side:
            rej += 1
            continue
        j = r * side + c
        p = parent[i]
        if j == p or j == i:
            rej += 1
            continue
        # path from j to outlet; reject if it passes through i (j descendant of i)
        stamp += 1
        nj = 0
        v = j
        bad = False
        while True:
            if v == i:
                bad = True
                break
            onpath[v] = stamp
            pathj[nj] = v
            nj += 1
            if v == outlet:
                break
            v = parent[v]
        if bad:
            rej += 1
            continue
        # path from old parent p up to the lowest common ancestor
        npth = 0
        v = p
        while onpath[v] != stamp:
            pathp[npth] = v
            npth += 1
            v = parent[v]
        lca = v
        ai = A[i]
        dH = 0.0
        for t in range(npth):
            u = pathp[t]
            if u != outlet:
                dH += (A[u] - ai) ** gamma - A[u] ** gamma
        for t in range(nj):
            u = pathj[t]
            if u == lca:
                break
            if u != outlet:
                dH += (A[u] + ai) ** gamma - A[u] ** gamma
        if dH < 0.0:
            for t in range(npth):
                A[pathp[t]] -= ai
            for t in range(nj):
                u = pathj[t]
                if u == lca:
                    break
                A[u] += ai
            parent[i] = j
            H += dH
            acc += 1
            rej = 0
        else:
            rej += 1
    snaps[ns] = H
    ns += 1
    return H, k, acc, rej >= stall, snaps[:ns]


# -------------------------------------------------------- chaos game (01, 13)
@numba.njit(cache=True)
def chaos_diag(maps, idx, burn):
    """Diagonal affine chaos game from (0,0): maps[k] = (ax, bx, ay, by)."""
    n = idx.size - burn
    xs = np.empty(n)
    ys = np.empty(n)
    x = 0.0
    y = 0.0
    for t in range(idx.size):
        k = idx[t]
        x = maps[k, 0] * x + maps[k, 1]
        y = maps[k, 2] * y + maps[k, 3]
        if t >= burn:
            xs[t - burn] = x
            ys[t - burn] = y
    return xs, ys


# ----------------------------------------------------------- DBM potential (20)
@numba.njit(cache=True)
def _lap_free(x, free, out):
    n0, n1 = x.shape
    for i in range(n0):
        for j in range(n1):
            if free[i, j]:
                s = 0.0
                if i > 0:
                    s += x[i - 1, j]
                if i < n0 - 1:
                    s += x[i + 1, j]
                if j > 0:
                    s += x[i, j - 1]
                if j < n1 - 1:
                    s += x[i, j + 1]
                out[i, j] = 4.0 * x[i, j] - s
            else:
                out[i, j] = 0.0


@numba.njit(cache=True)
def cg_laplace(phi, free, tol, max_iter):
    """Conjugate gradients for 4 phi - sum(nbrs) = 0 on free sites, Dirichlet elsewhere
    (values already in phi).  Stops when max |phi - mean(nbrs)| < tol.  In place.
    Returns (iterations, final max residual)."""
    n0, n1 = phi.shape
    r = np.empty_like(phi)
    _lap_free(phi, free, r)
    for i in range(n0):
        for j in range(n1):
            r[i, j] = -r[i, j]
    p = r.copy()
    Ap = np.empty_like(phi)
    rs = 0.0
    for i in range(n0):
        for j in range(n1):
            rs += r[i, j] * r[i, j]
    it = 0
    while it < max_iter:
        mx = 0.0
        for i in range(n0):
            for j in range(n1):
                a = abs(r[i, j])
                if a > mx:
                    mx = a
        if mx / 4.0 < tol:
            break
        _lap_free(p, free, Ap)
        pAp = 0.0
        for i in range(n0):
            for j in range(n1):
                pAp += p[i, j] * Ap[i, j]
        alpha = rs / pAp
        rs2 = 0.0
        for i in range(n0):
            for j in range(n1):
                phi[i, j] += alpha * p[i, j]
                r[i, j] -= alpha * Ap[i, j]
                rs2 += r[i, j] * r[i, j]
        beta = rs2 / rs
        for i in range(n0):
            for j in range(n1):
                p[i, j] = r[i, j] + beta * p[i, j]
        rs = rs2
        it += 1
    _lap_free(phi, free, Ap)
    mx = 0.0
    for i in range(n0):
        for j in range(n1):
            a = abs(Ap[i, j])
            if a > mx:
                mx = a
    return it, mx / 4.0
