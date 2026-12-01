"""13 · Graph-directed similarity sets (two-state recurrent IFS on quadrants).

Spec: classes/13_graph-directed-ifs.md.  Quadrant digits 0..3 in row-major order (row 0
= top).  State A: digits {0,1,3} -> {A,B,A}; state B: digits {0,2} -> {B,A}; a random
permutation of digit names is applied separately in each row; optionally one unused
digit is added to B leading to B (B has 2 or 3 children, catalogue).  Start (A, unit
square), depth 8 -> 256^2 cells, component A displayed.
"""
from __future__ import annotations

import itertools

import numpy as np

from .. import augment as A_
from .. import gates as G
from .. import measures as M
from ..catalogue import record_by_slug
from ..raster import fixed_viewport
from .base import Generator, RenderOut

BASE = {"A": [(0, "A"), (1, "B"), (3, "A")], "B": [(0, "B"), (2, "A")]}


def gd_render(outgoing: dict, depth: int, start="A") -> np.ndarray:
    states = np.array([0 if start == "A" else 1])
    rows = np.array([0])
    cols = np.array([0])
    out_idx = {0: outgoing["A"], 1: outgoing["B"]}
    for _ in range(depth):
        ns, nr, nc = [], [], []
        for st in (0, 1):
            sel = states == st
            if not sel.any():
                continue
            for d, tgt in out_idx[st]:
                ns.append(np.full(sel.sum(), 0 if tgt == "A" else 1))
                nr.append(2 * rows[sel] + d // 2)
                nc.append(2 * cols[sel] + d % 2)
        states, rows, cols = np.concatenate(ns), np.concatenate(nr), np.concatenate(nc)
    side = 2 ** depth
    img = np.zeros((side, side), bool)
    img[rows, cols] = True
    return img


def fixed_mask_carpet(digits, depth) -> np.ndarray:
    return gd_render({"A": [(d, "A") for d in digits], "B": []}, depth)


def quad_mask(img, level):
    s = 2 ** level
    n = img.shape[0] // s
    return img.reshape(s, n, s, n).any(axis=(1, 3))


class GraphDirectedIFS(Generator):
    class_id = 13
    slug = "graph-directed-ifs"
    observable_kind = "support"
    augmentations = ("id", "r90", "r180", "r270", "fh", "fv", "tr", "atr")
    version = "13.1"

    def __init__(self, thr=None):
        super().__init__(thr)
        s = record_by_slug(self.slug)["proposed_sampler_settings"]
        self.depth = int(s["depth"])
        self.b_children = tuple(int(v) for v in s["state_B_children"])

    def sample_params(self, rng, stratum, n):
        pa = [int(v) for v in rng.permutation(4)]
        pb = [int(v) for v in rng.permutation(4)]
        out = {"A": [(pa[d], t) for d, t in BASE["A"]],
               "B": [(pb[d], t) for d, t in BASE["B"]]}
        nb = int(rng.integers(self.b_children[0], self.b_children[1] + 1))
        if nb == 3:
            unused = sorted(set(range(4)) - {d for d, _ in out["B"]})
            out["B"].append((int(unused[int(rng.integers(len(unused)))]), "B"))
        return {"outgoing": {k: [list(e) for e in v] for k, v in out.items()},
                "perm_A": pa, "perm_B": pb, "B_children": nb, "depth": self.depth}

    def simulate(self, params, rng):
        og = {k: [tuple(e) for e in v] for k, v in params["outgoing"].items()}
        return {"img": gd_render(og, params["depth"])}

    def render(self, native, params, n):
        m = native["img"]
        img = np.where(m, 255, 0).astype(np.uint8)
        if n != m.shape[0]:
            from ..raster import nearest_sample
            img = np.where(nearest_sample(m, fixed_viewport(0, 0, m.shape[0]), n), 255, 0).astype(np.uint8)
        return RenderOut(image=img, viewport=fixed_viewport(0, 0, m.shape[0]),
                         observable="support:component-A", mask=img >= 128)

    def native_stats(self, native):
        return {"native_shape": list(native["img"].shape), "stopping_reason": "depth",
                "occupied": int(native["img"].sum())}

    def validate(self, native, out, params, thr):
        r = G.GateResult()
        r.merge(G.gate_S(out.image, thr.shared["S"]), prefix="S")
        m = native["img"]
        q1 = quad_mask(m, 1)
        r.diag["first_level_cells"] = int(q1.sum())
        if q1.sum() < 2:
            r.fail("13.first_level")
        # depth-two masks inside each occupied first-level cell, aligned up to rotation
        q2 = quad_mask(m, 2)
        forms = set()
        for i, j in zip(*np.nonzero(q1)):
            sub = q2[2 * i:2 * i + 2, 2 * j:2 * j + 2]
            forms.add(min(np.rot90(sub, k).tobytes() for k in range(4)))
        r.diag["distinct_depth2_masks"] = len(forms)
        if len(forms) < 2:
            r.fail("13.depth2_masks")
        # affine replay: best aligned IoU with any fixed digit-mask carpet
        best = 0.0
        for k in range(1, 5):
            for digits in itertools.combinations(range(4), k):
                c = fixed_mask_carpet(digits, params["depth"])
                for op in self.augmentations:
                    best = max(best, M.iou(m, A_.apply(op, c)))
        r.diag["affine_replay_iou"] = best
        if best >= 0.94:
            r.fail("13.affine_replay")
        return r

    def revalidate_view(self, img, thr):
        return G.gate_S(img, thr.shared["S"])
