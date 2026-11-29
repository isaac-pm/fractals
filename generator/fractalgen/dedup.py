"""Parent-level deduplication and split grouping (distinguishability.md step 7).

1. Exact: canonicalise each parent image under the class's permitted symmetries
   (min SHA-256 over the variants); identical canonical hashes are duplicates and
   the later parent is dropped.
2. Near: perceptual-hash Hamming <= threshold over all permitted symmetries is a
   retrieval trigger only; a pair is a verified near-duplicate if aligned mask IoU
   >= iou_verify (support/curve) or SSIM >= ssim_verify (field/density).
3. Verified near-duplicates are kept but joined by union-find; each connected
   component is one split group.  Large components are reported (chaining).
"""
from __future__ import annotations

import numpy as np

from . import augment as A
from . import measures as M


class UnionFind:
    def __init__(self, n):
        self.p = list(range(n))

    def find(self, i):
        while self.p[i] != i:
            self.p[i] = self.p[self.p[i]]
            i = self.p[i]
        return i

    def union(self, a, b):
        ra, rb = self.find(a), self.find(b)
        if ra != rb:
            self.p[max(ra, rb)] = min(ra, rb)


def canonical_hash(img: np.ndarray, allowed: tuple[str, ...]) -> str:
    return min(M.image_hash(v) for v in A.canonical_variants(img, allowed))


def deduplicate(images: list[np.ndarray], allowed: tuple[str, ...], kind: str,
                cfg: dict) -> dict:
    """Return {"keep": [...bool], "exact_dup_of": [...], "group": [...], "pairs": [...]}"""
    n = len(images)
    keep = [True] * n
    exact_of = [-1] * n
    seen: dict[str, int] = {}
    for i, img in enumerate(images):
        h = canonical_hash(img, allowed)
        if h in seen:
            keep[i] = False
            exact_of[i] = seen[h]
        else:
            seen[h] = i
    idx = [i for i in range(n) if keep[i]]
    # phash of every symmetry variant; compare variant-set of j against identity of i
    ph_id = np.array([M.phash64(images[i]) for i in idx], dtype=np.uint64)
    ph_var = np.array([[M.phash64(v) for v in A.canonical_variants(images[i], allowed)]
                       for i in idx], dtype=np.uint64)            # (k, n_ops)
    uf = UnionFind(n)
    pairs = []
    thr = int(cfg["phash_hamming_max"])
    for a in range(len(idx)):
        if a + 1 >= len(idx):
            break
        d = M.hamming64(ph_id[a], ph_var[a + 1:])                # (rest, n_ops)
        best = d.min(axis=1)
        for off in np.flatnonzero(best <= thr):
            b = a + 1 + int(off)
            op = allowed[int(np.argmin(d[off]))]
            ia, ib = idx[a], idx[b]
            other = A.apply(op, images[ib])
            if kind in ("support", "curve"):
                ma, mb = images[ia] >= 128, other >= 128
                score = M.iou(ma, mb) if (ma.any() or mb.any()) else 1.0
                verified = score >= cfg["mask_iou_verify"]
                metric = "iou"
            else:
                score = M.ssim(images[ia], other)
                verified = score >= cfg["field_ssim_verify"]
                metric = "ssim"
            pairs.append({"a": ia, "b": ib, "hamming": int(best[off]), "op": op,
                          metric: round(float(score), 4), "verified": bool(verified)})
            if verified:
                uf.union(ia, ib)
    for i in range(n):
        if not keep[i]:
            uf.union(i, exact_of[i])
    group = [uf.find(i) for i in range(n)]
    return {"keep": keep, "exact_dup_of": exact_of, "group": group, "pairs": pairs}
