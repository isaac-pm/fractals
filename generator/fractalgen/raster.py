"""Viewports and raster mappings (rendering_conventions.md).

Native grids are indexed ``[row, col]`` with cell (r, c) occupying
``[c, c+1) x [r, r+1)`` in native units and rows increasing downward.  Generators
whose mathematics uses +y up flip exactly once before calling into this module.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass

import numpy as np

FIT_MARGIN = 1.10


class RenderError(ValueError):
    """Explicit rendering failure (zero extent, coincident percentiles, ...)."""


@dataclass(frozen=True)
class Viewport:
    """Square window in native units: x in [x0, x0+side), y (rows) in [y0, y0+side)."""
    x0: float
    y0: float
    side: float
    kind: str  # "fit" | "fixed"

    def to_json(self) -> dict:
        return asdict(self)


def fit_viewport(row0: float, row1: float, col0: float, col1: float,
                 margin: float = FIT_MARGIN) -> Viewport:
    """Centre the bounding box [col0,col1) x [row0,row1) in a square of side margin*longer."""
    w, h = col1 - col0, row1 - row0
    if w <= 0 or h <= 0:
        raise RenderError("zero extent")
    side = margin * max(w, h)
    cx, cy = (col0 + col1) / 2, (row0 + row1) / 2
    return Viewport(x0=cx - side / 2, y0=cy - side / 2, side=side, kind="fit")


def fixed_viewport(x0: float, y0: float, side: float) -> Viewport:
    return Viewport(x0=x0, y0=y0, side=side, kind="fixed")


def grid_bbox_viewport(grid: np.ndarray, margin: float = FIT_MARGIN) -> Viewport:
    rows = np.flatnonzero(grid.any(axis=1))
    cols = np.flatnonzero(grid.any(axis=0))
    if rows.size == 0:
        raise RenderError("zero extent: empty grid")
    return fit_viewport(rows[0], rows[-1] + 1, cols[0], cols[-1] + 1, margin)


def nearest_sample(grid: np.ndarray, vp: Viewport, n: int, fill=0) -> np.ndarray:
    """Nearest-neighbour sampling at pixel centres (categorical grids)."""
    centers = (np.arange(n) + 0.5) * (vp.side / n)
    cols = np.floor(vp.x0 + centers).astype(np.int64)
    rows = np.floor(vp.y0 + centers).astype(np.int64)
    okc = (cols >= 0) & (cols < grid.shape[1])
    okr = (rows >= 0) & (rows < grid.shape[0])
    out = np.full((n, n), fill, dtype=grid.dtype)
    sub = grid[np.clip(rows, 0, grid.shape[0] - 1)][:, np.clip(cols, 0, grid.shape[1] - 1)]
    keep = okr[:, None] & okc[None, :]
    out[keep] = sub[keep]
    return out


def _overlap_matrix(start: float, side: float, n: int, ncells: int) -> np.ndarray:
    """W[i, c] = fraction of pixel i covered by native cell c (one axis)."""
    edges = start + np.arange(n + 1) * (side / n)
    lo, hi = edges[:-1, None], edges[1:, None]
    c = np.arange(ncells)[None, :]
    ov = np.clip(np.minimum(hi, c + 1) - np.maximum(lo, c), 0, None)
    return ov / (side / n)


def area_coverage(grid: np.ndarray, vp: Viewport, n: int) -> np.ndarray:
    """Exact area-averaged coverage in [0,1] of a binary/real grid."""
    wy = _overlap_matrix(vp.y0, vp.side, n, grid.shape[0])
    wx = _overlap_matrix(vp.x0, vp.side, n, grid.shape[1])
    return wy @ grid.astype(float) @ wx.T


def mask_to_u8(mask: np.ndarray) -> np.ndarray:
    return np.where(mask, 255, 0).astype(np.uint8)


def coverage_to_u8(cov: np.ndarray) -> np.ndarray:
    return np.rint(np.clip(cov, 0.0, 1.0) * 255).astype(np.uint8)


def field_display(field: np.ndarray, lo_pct: float = 1.0, hi_pct: float = 99.0):
    """Linear grayscale after winsorising to empirical percentiles of the full field.

    Returns (u8 image, stats).  Raises RenderError for coincident percentiles.
    """
    if not np.all(np.isfinite(field)):
        raise RenderError("non-finite field")
    lo, hi = np.percentile(field, [lo_pct, hi_pct])
    if not hi > lo:
        raise RenderError("coincident display percentiles")
    v = np.clip((field - lo) / (hi - lo), 0.0, 1.0)
    clip_frac = float(np.mean((field < lo) | (field > hi)))
    img = np.rint(255 * v).astype(np.uint8)
    stats = {"raw_min": float(field.min()), "raw_max": float(field.max()),
             "raw_var": float(field.var()), "p_lo": float(lo), "p_hi": float(hi),
             "clip_frac": clip_frac}
    return img, stats
