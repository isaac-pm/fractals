"""Array backend for per-pixel iteration classes (08, 09).

CuPy (GPU) when importable and FRACTALGEN_GPU != "0", else NumPy.  The backend name
is recorded in each parent's metadata; determinism is guaranteed per backend only
(rendering_conventions: "Do determinism tests on the same backend").
"""
from __future__ import annotations

import os

import numpy as np

_XP = None


def xp():
    global _XP
    if _XP is None:
        if os.environ.get("FRACTALGEN_GPU", "1") != "0":
            try:
                import cupy as cp
                cp.cuda.runtime.getDeviceCount()
                _XP = cp
            except Exception:
                _XP = np
        else:
            _XP = np
    return _XP


def name() -> str:
    return "cupy-" + xp().__version__ if xp() is not np else "numpy-" + np.__version__


def to_np(a):
    return a.get() if hasattr(a, "get") else np.asarray(a)
