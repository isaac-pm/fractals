"""Exact-symmetry augmentations.  Each class lists the subset it permits."""
from __future__ import annotations

import numpy as np

D4_OPS = {
    "id": lambda a: a,
    "r90": lambda a: np.rot90(a, 1),
    "r180": lambda a: np.rot90(a, 2),
    "r270": lambda a: np.rot90(a, 3),
    "fh": lambda a: a[:, ::-1],          # mirror left-right
    "fv": lambda a: a[::-1, :],          # mirror top-bottom
    "tr": lambda a: a.T,                 # transpose
    "atr": lambda a: np.rot90(a, 2).T,   # anti-transpose
}
D4 = tuple(D4_OPS)
MIRROR_LR = ("id", "fh")


def apply(op: str, img: np.ndarray) -> np.ndarray:
    return np.ascontiguousarray(D4_OPS[op](img))


def choose_op(rng: np.random.Generator, allowed: tuple[str, ...], view_index: int) -> str:
    """View 0 is always the identity (the parent render); later views draw uniformly
    from the non-identity permitted ops (byte-identical views are dropped later)."""
    ops = [op for op in allowed if op != "id"]
    if view_index == 0 or not ops:
        return "id"
    return ops[int(rng.integers(len(ops)))]


def canonical_variants(img: np.ndarray, allowed: tuple[str, ...]) -> list[np.ndarray]:
    return [apply(op, img) for op in allowed]
