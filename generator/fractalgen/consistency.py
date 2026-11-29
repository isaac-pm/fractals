"""Render-at-two-resolutions consistency (rendering_conventions: "convergence check
requests 128 or 512").  The same native observable is rendered at N and 2N, both
are block-averaged to a common coarse grid, and compared."""
from __future__ import annotations

import numpy as np

from . import measures as M


def compare_resolutions(gen, native: dict, params: dict, n: int, cfg: dict,
                        factor: int = 2) -> dict:
    lo = gen.render(native, params, n).image
    hi = gen.render(native, params, n * factor).image
    g = int(cfg["compare_grid"])
    a = M.block_mean(lo, g) / 255.0
    b = M.block_mean(hi, g) / 255.0
    mad = float(np.abs(a - b).mean())
    if a.std() > 0 and b.std() > 0:
        corr = float(np.corrcoef(a.ravel(), b.ravel())[0, 1])
    else:
        corr = 1.0 if np.allclose(a, b) else 0.0
    ok = mad <= cfg["max_mean_abs_diff"] and corr >= cfg["min_correlation"]
    return {"n": n, "n_hi": n * factor, "grid": g, "mean_abs_diff": mad,
            "correlation": corr, "ok": bool(ok)}
