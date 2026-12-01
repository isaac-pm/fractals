"""Drawing helpers shared by the Phase-2 generators (rendering_conventions.md).

* Paths and boundaries: draw at fourfold resolution with a four-subpixel-wide stroke
  (one final pixel), round joins, then area-average to 8-bit coverage.
* Point sets in mathematical coordinates (+y up) are mapped to image rows exactly
  once, by ``PointViewport.to_px``.
* Density: integer hit counts H, display log(1+H) clipped at the 99.5th percentile
  of positive bins.
* Label boundaries: a pixel is a boundary pixel if a 4-neighbour *inside the window*
  has a different label (outside-of-window neighbours never create boundary).
"""
from __future__ import annotations

from dataclasses import asdict, dataclass

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi

from .raster import FIT_MARGIN, RenderError

SS = 4  # supersampling factor for strokes


@dataclass(frozen=True)
class PointViewport:
    """Square window in math units: x in [x0, x0+side), y in [y0, y0+side), +y up."""
    x0: float
    y0: float
    side: float
    kind: str = "fit"

    def to_json(self):
        return asdict(self)

    def to_px(self, x, y, n):
        """Math coords -> continuous pixel coords (col, row), row 0 at the top."""
        col = (np.asarray(x, float) - self.x0) / self.side * n
        row = (self.y0 + self.side - np.asarray(y, float)) / self.side * n
        return col, row


def fit_points(x, y, margin: float = FIT_MARGIN) -> PointViewport:
    x, y = np.asarray(x, float), np.asarray(y, float)
    if not (np.all(np.isfinite(x)) and np.all(np.isfinite(y))):
        raise RenderError("non-finite coordinates")
    xmin, xmax, ymin, ymax = x.min(), x.max(), y.min(), y.max()
    w, h = xmax - xmin, ymax - ymin
    if max(w, h) <= 0:
        raise RenderError("zero extent")
    side = margin * max(w, h)
    cx, cy = (xmin + xmax) / 2, (ymin + ymax) / 2
    return PointViewport(cx - side / 2, cy - side / 2, side, "fit")


def box_viewport(xmin, xmax, ymin, ymax, margin=FIT_MARGIN, kind="fit") -> PointViewport:
    w, h = xmax - xmin, ymax - ymin
    if max(w, h) <= 0:
        raise RenderError("zero extent")
    side = margin * max(w, h)
    cx, cy = (xmin + xmax) / 2, (ymin + ymax) / 2
    return PointViewport(cx - side / 2, cy - side / 2, side, kind)


# ------------------------------------------------------------------ strokes
def _canvas(n):
    img = Image.new("L", (n * SS, n * SS), 0)
    return img, ImageDraw.Draw(img)


def _finish(img: Image.Image, n: int) -> np.ndarray:
    a = np.asarray(img, dtype=np.float32).reshape(n, SS, n, SS).mean(axis=(1, 3)) / 255.0
    return np.rint(np.clip(a, 0, 1) * 255).astype(np.uint8)


def stroke_polylines(polylines_px, n: int, width_px: float = 1.0) -> np.ndarray:
    """polylines_px: iterable of (cols, rows) arrays in final-pixel units."""
    img, d = _canvas(n)
    w = max(1, int(round(width_px * SS)))
    for cols, rows in polylines_px:
        pts = np.stack([np.asarray(cols) * SS, np.asarray(rows) * SS], axis=1)
        if len(pts) == 1:
            c, r = pts[0]
            d.ellipse([c - w / 2, r - w / 2, c + w / 2, r + w / 2], fill=255)
            continue
        d.line([tuple(p) for p in pts.tolist()], fill=255, width=w, joint="curve")
        for c, r in (pts[0], pts[-1]):                       # round caps
            d.ellipse([c - w / 2, r - w / 2, c + w / 2, r + w / 2], fill=255)
    return _finish(img, n)


def stroke_segments(c0, r0, c1, r1, n: int, width_px: float = 1.0) -> np.ndarray:
    """Independent segments (no joins between them), pixel units."""
    img, d = _canvas(n)
    w = max(1, int(round(width_px * SS)))
    for a, b, c, e in zip(np.asarray(c0) * SS, np.asarray(r0) * SS,
                          np.asarray(c1) * SS, np.asarray(r1) * SS):
        d.line([(a, b), (c, e)], fill=255, width=w)
        for x, y in ((a, b), (c, e)):
            d.ellipse([x - w / 2, y - w / 2, x + w / 2, y + w / 2], fill=255)
    return _finish(img, n)


def stroke_circles(cx, cy, rad, n: int, width_px: float = 1.0) -> np.ndarray:
    """Circumferences (pixel units); radius measured to the stroke centre."""
    img, d = _canvas(n)
    w = max(1, int(round(width_px * SS)))
    for x, y, r in zip(np.asarray(cx) * SS, np.asarray(cy) * SS, np.asarray(rad) * SS):
        ro = r + w / 2
        d.ellipse([x - ro, y - ro, x + ro, y + ro], outline=255, width=w)
    return _finish(img, n)


# ------------------------------------------------------------------ density
def hist_points(x, y, vp: PointViewport, n: int):
    """Integer hit counts on the n x n canvas; returns (H, cropped_fraction)."""
    col, row = vp.to_px(x, y, n)
    ci, ri = np.floor(col).astype(np.int64), np.floor(row).astype(np.int64)
    ok = (ci >= 0) & (ci < n) & (ri >= 0) & (ri < n)
    H = np.bincount(ri[ok] * n + ci[ok], minlength=n * n).reshape(n, n)
    return H, float(1.0 - ok.mean()) if len(ok) else 1.0


def density_display(H: np.ndarray) -> np.ndarray:
    if H.sum() <= 0:
        raise RenderError("empty histogram")
    L = np.log1p(H.astype(float))
    pos = L[L > 0]
    p = np.percentile(pos, 99.5)
    if not p > 0:
        raise RenderError("invalid histogram")
    return np.rint(np.clip(L / p, 0, 1) * 255).astype(np.uint8)


# ------------------------------------------------------------------ labels
def label_boundaries(labels: np.ndarray, valid: np.ndarray | None = None) -> np.ndarray:
    """Boundary pixels between different labels (4-neighbour, in-window only).

    With ``valid`` given, only pairs of valid pixels can create a boundary.
    """
    lab = labels
    v = np.ones_like(lab, bool) if valid is None else valid
    b = np.zeros(lab.shape, bool)
    dv = (lab[1:, :] != lab[:-1, :]) & v[1:, :] & v[:-1, :]
    dh = (lab[:, 1:] != lab[:, :-1]) & v[:, 1:] & v[:, :-1]
    b[1:, :] |= dv
    b[:-1, :] |= dv
    b[:, 1:] |= dh
    b[:, :-1] |= dh
    return b


def inner_boundary(mask: np.ndarray) -> np.ndarray:
    """Inner edge of a filled mask: mask pixels with an in-window 4-neighbour outside."""
    m = mask.astype(bool)
    out = np.zeros_like(m)
    out[1:, :] |= m[1:, :] & ~m[:-1, :]
    out[:-1, :] |= m[:-1, :] & ~m[1:, :]
    out[:, 1:] |= m[:, 1:] & ~m[:, :-1]
    out[:, :-1] |= m[:, :-1] & ~m[:, 1:]
    return out


def mean_nearest_distance(a: np.ndarray, b: np.ndarray) -> float:
    """Symmetric mean nearest-pixel distance between two binary masks (pixels)."""
    if not a.any() or not b.any():
        return float("inf")
    db = ndi.distance_transform_edt(~b)
    da = ndi.distance_transform_edt(~a)
    return float(0.5 * (db[a].mean() + da[b].mean()))


# ----------------------------------------------------------------- skeleton
def skeleton_stats(mask: np.ndarray) -> dict:
    """One-pixel 8-connected skeleton; endpoints and merged junction counts."""
    from skimage.morphology import skeletonize
    sk = skeletonize(mask.astype(bool))
    k = np.ones((3, 3), int)
    k[1, 1] = 0
    nb = ndi.convolve(sk.astype(int), k, mode="constant") * sk
    ends = int(((nb == 1) & sk).sum())
    junc = (nb >= 3) & sk
    _, nj = ndi.label(junc, structure=np.ones((3, 3), int))
    return {"skeleton_px": int(sk.sum()), "endpoints": ends, "junctions": int(nj)}
