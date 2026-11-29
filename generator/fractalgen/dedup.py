"""Parent- and view-level deduplication and split grouping (distinguishability.md step 7).

1. Exact parents: ``Generator.canonical_key(params)`` when the parameters determine the
   output (e.g. CA seed sets up to translation/mirror), else the minimum SHA-256 of the
   reference render over the class's permitted symmetries.  Later duplicates are dropped.
2. Views of all kept parents: byte-identical views in different parents and verified
   near-duplicates (pHash Hamming <= threshold over the permitted symmetries as a
   retrieval trigger, then aligned mask IoU >= iou_verify for support/curve or
   SSIM >= ssim_verify for field/density) join their parents by union-find.
3. Each connected component is one split group ("distinct parent").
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


def deduplicate(parent_keys: list[str], views: list[tuple[int, np.ndarray]],
                allowed: tuple[str, ...], kind: str, cfg: dict) -> dict:
    n = len(parent_keys)
    keep = [True] * n
    exact_of = [-1] * n
    seen: dict[str, int] = {}
    for i, key in enumerate(parent_keys):
        if key in seen:
            keep[i] = False
            exact_of[i] = seen[key]
        else:
            seen[key] = i
    uf = UnionFind(n)
    for i in range(n):
        if not keep[i]:
            uf.union(i, exact_of[i])

    vidx = [k for k, (owner, _) in enumerate(views) if keep[owner]]
    drop_view = [False] * len(views)
    # cross-parent byte-identical views
    vh: dict[str, int] = {}
    for k in vidx:
        h = M.image_hash(views[k][1])
        if h in vh and views[vh[h]][0] != views[k][0]:
            uf.union(views[vh[h]][0], views[k][0])
            drop_view[k] = True
        vh.setdefault(h, k)
    vidx = [k for k in vidx if not drop_view[k]]

    pairs = []
    if vidx:
        owners = np.array([views[k][0] for k in vidx])
        ph_id = np.array([M.phash64(views[k][1]) for k in vidx], dtype=np.uint64)
        ph_var = np.array([[M.phash64(v) for v in A.canonical_variants(views[k][1], allowed)]
                           for k in vidx], dtype=np.uint64)
        thr = int(cfg["phash_hamming_max"])
        for a in range(len(vidx) - 1):
            d = M.hamming64(ph_id[a], ph_var[a + 1:])
            best = d.min(axis=1)
            cand = np.flatnonzero((best <= thr) & (owners[a + 1:] != owners[a]))
            for off in cand:
                b = a + 1 + int(off)
                pa, pb = int(owners[a]), int(owners[b])
                if uf.find(pa) == uf.find(pb):
                    continue
                op = allowed[int(np.argmin(d[off]))]
                ia, ib = views[vidx[a]][1], A.apply(op, views[vidx[b]][1])
                if kind in ("support", "curve"):
                    ma, mb = ia >= 128, ib >= 128
                    score = M.iou(ma, mb) if (ma.any() or mb.any()) else 1.0
                    verified, metric = score >= cfg["mask_iou_verify"], "iou"
                else:
                    score = M.ssim(ia, ib)
                    verified, metric = score >= cfg["field_ssim_verify"], "ssim"
                pairs.append({"parent_a": pa, "parent_b": pb, "hamming": int(best[off]),
                              "op": op, metric: round(float(score), 4),
                              "verified": bool(verified)})
                if verified:
                    uf.union(pa, pb)
    group = [uf.find(i) for i in range(n)]
    return {"keep": keep, "exact_dup_of": exact_of, "group": group, "pairs": pairs,
            "drop_view": drop_view}
