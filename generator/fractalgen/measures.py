"""Image measurements shared by gates, dedup and the distinctness protocol.

Conventions follow coding-agent/rendering_conventions.md, "Measurements and storage".
"""
from __future__ import annotations

import numpy as np
from scipy import fft as sfft
from scipy import ndimage as ndi

FOUR = ndi.generate_binary_structure(2, 1)
EIGHT = ndi.generate_binary_structure(2, 2)


class MeasurementError(ValueError):
    """Explicit failure, e.g. a ratio with zero denominator."""


# --------------------------------------------------------------------- support
def bbox(mask: np.ndarray) -> tuple[int, int, int, int] | None:
    """(row0, row1, col0, col1) inclusive, or None for an empty mask."""
    rows = np.flatnonzero(mask.any(axis=1))
    if rows.size == 0:
        return None
    cols = np.flatnonzero(mask.any(axis=0))
    return int(rows[0]), int(rows[-1]), int(cols[0]), int(cols[-1])


def bbox_sides(mask: np.ndarray) -> tuple[int, int]:
    """(longer, shorter) side of the occupied bounding box in pixels; (0,0) if empty."""
    b = bbox(mask)
    if b is None:
        return 0, 0
    h, w = b[1] - b[0] + 1, b[3] - b[2] + 1
    return max(h, w), min(h, w)


def n_components(mask: np.ndarray, connectivity: int = 4) -> int:
    _, n = ndi.label(mask, structure=FOUR if connectivity == 4 else EIGHT)
    return int(n)


def component_sizes(mask: np.ndarray, connectivity: int = 8) -> np.ndarray:
    lab, n = ndi.label(mask, structure=FOUR if connectivity == 4 else EIGHT)
    if n == 0:
        return np.zeros(0, dtype=np.int64)
    return np.bincount(lab.ravel())[1:]


def iou(a: np.ndarray, b: np.ndarray) -> float:
    a, b = a.astype(bool), b.astype(bool)
    union = np.logical_or(a, b).sum()
    if union == 0:
        raise MeasurementError("IoU of two empty masks is undefined")
    return float(np.logical_and(a, b).sum() / union)


# --------------------------------------------------------------- box counting
def box_counts(mask: np.ndarray, sizes=(2, 4, 8, 16, 32)) -> np.ndarray:
    """Mean nonempty-box count over four grid offsets (0 or b/2 per axis).

    The mask is zero-padded; partial boundary boxes are counted.
    """
    mask = mask.astype(bool)
    n0, n1 = mask.shape
    out = []
    for b in sizes:
        counts = []
        for oy in (0, b // 2):
            for ox in (0, b // 2):
                h = -(-(n0 + oy) // b) * b
                w = -(-(n1 + ox) // b) * b
                pad = np.zeros((h, w), dtype=bool)
                pad[oy:oy + n0, ox:ox + n1] = mask
                counts.append(pad.reshape(h // b, b, w // b, b).any(axis=(1, 3)).sum())
        out.append(np.mean(counts))
    return np.asarray(out, dtype=float)


def _linfit(x: np.ndarray, y: np.ndarray) -> tuple[float, float]:
    slope, icpt = np.polyfit(x, y, 1)
    resid = y - (slope * x + icpt)
    ss_tot = float(((y - y.mean()) ** 2).sum())
    r2 = 1.0 - float((resid ** 2).sum()) / ss_tot if ss_tot > 0 else 0.0
    return float(slope), r2


def box_dimension_fit(mask: np.ndarray, sizes=(2, 4, 8, 16, 32)) -> dict:
    """Full-range fit of log mean count against log(N/b), plus local slopes."""
    n = mask.shape[0]
    counts = box_counts(mask, sizes)
    if np.any(counts <= 0):
        raise MeasurementError("empty support: box count is zero")
    x = np.log(n / np.asarray(sizes, float))
    y = np.log(counts)
    slope, r2 = _linfit(x, y)
    local = np.diff(y) / np.diff(x)
    return {"sizes": list(sizes), "counts": counts.tolist(), "slope": slope,
            "r2": r2, "local_slopes": local.tolist()}


def gate_L(mask: np.ndarray, cfg: dict) -> tuple[bool, dict]:
    """Finite-scale screen = slope window AND fill cap AND convex-hull gap test.

    Slope: any window of >= k consecutive sizes satisfying all rules (longest passing
    window wins; ties go to the smaller box sizes).  The fill cap and the hull-gap test
    were added because the slope window alone accepts solids (ISSUES.md G2).
    """
    ok_s, diag = _gate_L_slope(mask, cfg)
    fill = float(mask.mean())
    gaps = hull_gap_fractions(mask, cfg["box_sizes"])
    good = [g for g in gaps if g["inside"] >= cfg.get("hull_gap_min_boxes", 4)
            and g["empty_frac"] is not None and g["empty_frac"] >= cfg["hull_gap_min_frac"]]
    ok_f = fill <= cfg["max_canvas_fill"]
    ok_g = len(good) >= cfg["hull_gap_min_sizes"]
    diag.update(fill=fill, hull_gaps=gaps, slope_ok=ok_s, fill_ok=ok_f, gap_ok=ok_g)
    return ok_s and ok_f and ok_g, diag


def _gate_L_slope(mask: np.ndarray, cfg: dict) -> tuple[bool, dict]:
    sizes = list(cfg["box_sizes"])
    k = int(cfg["min_consecutive_sizes"])
    lo, hi = cfg["slope_open_interval"]
    n = mask.shape[0]
    if not mask.any():
        return False, {"reason": "empty"}
    counts = box_counts(mask, sizes)
    x_all = np.log(n / np.asarray(sizes, float))
    y_all = np.log(counts)
    tried = []
    for length in range(len(sizes), k - 1, -1):
        for start in range(0, len(sizes) - length + 1):
            x, y = x_all[start:start + length], y_all[start:start + length]
            slope, r2 = _linfit(x, y)
            local = np.diff(y) / np.diff(x)
            spread = abs(local[0] - local[-1])
            ok = (lo < slope < hi) and r2 >= cfg["min_r2"] and spread <= cfg["max_local_slope_spread"]
            rec = {"interval_px": [sizes[start], sizes[start + length - 1]], "slope": slope,
                   "r2": r2, "local_slope_spread": float(spread)}
            tried.append(rec)
            if ok:
                return True, {"chosen": rec, "counts": counts.tolist()}
    return False, {"chosen": None, "tried": tried, "counts": counts.tolist()}


def convex_hull_mask(mask: np.ndarray) -> np.ndarray | None:
    """Pixels whose centres lie in the convex hull of the foreground pixel centres.

    Returns None when the hull is degenerate (fewer than 3 non-collinear points).
    """
    from scipy.spatial import ConvexHull, QhullError
    pts = np.argwhere(mask)
    if len(pts) < 3:
        return None
    # boundary pixels suffice for the hull
    edge = mask & ~ndi.binary_erosion(mask, structure=FOUR)
    pts = np.argwhere(edge).astype(float)
    try:
        hull = ConvexHull(pts)
    except QhullError:
        return None
    rr, cc = np.mgrid[0:mask.shape[0], 0:mask.shape[1]]
    grid = np.stack([rr.ravel(), cc.ravel()], axis=1).astype(float)
    inside = np.all(grid @ hull.equations[:, :2].T + hull.equations[:, 2] <= 1e-9, axis=1)
    return inside.reshape(mask.shape)


def hull_gap_fractions(mask: np.ndarray, sizes=(2, 4, 8, 16, 32)) -> list[dict]:
    """For each box size b (aligned grid): among boxes lying entirely inside the
    convex hull of the mask, the fraction containing no foreground pixel."""
    hull = convex_hull_mask(mask)
    out = []
    n0, n1 = mask.shape
    for b in sizes:
        h, w = n0 // b * b, n1 // b * b
        if hull is None or h == 0 or w == 0:
            out.append({"b": b, "inside": 0, "empty_frac": None})
            continue
        hin = hull[:h, :w].reshape(h // b, b, w // b, b).all(axis=(1, 3))
        occ = mask[:h, :w].reshape(h // b, b, w // b, b).any(axis=(1, 3))
        k = int(hin.sum())
        out.append({"b": b, "inside": k,
                    "empty_frac": float((hin & ~occ).sum() / k) if k else None})
    return out


# ------------------------------------------------------------------ intensity
def entropy_bits(img_u8: np.ndarray) -> float:
    h = np.bincount(img_u8.ravel(), minlength=256).astype(float)
    p = h[h > 0] / h.sum()
    return float(-(p * np.log2(p)).sum())


def n_levels(img_u8: np.ndarray) -> int:
    return int(np.count_nonzero(np.bincount(img_u8.ravel(), minlength=256)))


def largest_constant_square(img: np.ndarray, foreground_only: bool) -> int:
    """Side of the largest axis-aligned square on which the image is constant.

    With ``foreground_only`` the constant value must be nonzero (detects filled
    white rectangles but not empty background).
    """
    a = img.astype(np.int32)

    def exists(s: int) -> bool:
        if s <= 1:
            return True
        mn = ndi.minimum_filter(a, size=s, mode="constant", cval=-1)
        mx = ndi.maximum_filter(a, size=s, mode="constant", cval=-1)
        hit = (mn == mx) & (mn >= 0)
        if foreground_only:
            hit &= mn > 0
        return bool(hit.any())

    lo, hi = 1, min(a.shape)
    while lo < hi:
        mid = (lo + hi + 1) // 2
        if exists(mid):
            lo = mid
        else:
            hi = mid - 1
    if foreground_only and not (a > 0).any():
        return 0
    return lo


# ----------------------------------------------------------- similarity / dedup
def block_mean(img: np.ndarray, out: int) -> np.ndarray:
    n = img.shape[0]
    if n % out:
        raise ValueError(f"{n} not divisible by {out}")
    f = n // out
    return img.astype(float).reshape(out, f, out, f).mean(axis=(1, 3))


def phash64(img_u8: np.ndarray) -> int:
    """DCT perceptual hash: 32x32 block mean, low 8x8 DCT, threshold at median (no DC)."""
    small = block_mean(img_u8, 32) if img_u8.shape[0] % 32 == 0 else _resize(img_u8, 32)
    d = sfft.dctn(small, type=2, norm="ortho")[:8, :8].ravel()
    med = np.median(d[1:])
    bits = d > med
    return int(np.packbits(bits).view(">u8")[0])


def _resize(img, out):
    from PIL import Image
    return np.asarray(Image.fromarray(img).resize((out, out), Image.BOX), dtype=float)


def hamming64(a: np.ndarray | int, b: np.ndarray | int) -> np.ndarray:
    x = np.bitwise_xor(np.asarray(a, dtype=np.uint64), np.asarray(b, dtype=np.uint64))
    return np.bitwise_count(x)


def ssim(a: np.ndarray, b: np.ndarray, sigma: float = 1.5) -> float:
    """Gaussian-window SSIM on [0,1]-scaled images (Wang et al. 2004 constants)."""
    a = a.astype(float) / 255.0
    b = b.astype(float) / 255.0
    c1, c2 = 0.01 ** 2, 0.03 ** 2
    mu_a, mu_b = ndi.gaussian_filter(a, sigma), ndi.gaussian_filter(b, sigma)
    saa = ndi.gaussian_filter(a * a, sigma) - mu_a ** 2
    sbb = ndi.gaussian_filter(b * b, sigma) - mu_b ** 2
    sab = ndi.gaussian_filter(a * b, sigma) - mu_a * mu_b
    num = (2 * mu_a * mu_b + c1) * (2 * sab + c2)
    den = (mu_a ** 2 + mu_b ** 2 + c1) * (saa + sbb + c2)
    return float((num / den).mean())


def image_hash(img_u8: np.ndarray) -> str:
    import hashlib
    h = hashlib.sha256()
    h.update(np.asarray(img_u8.shape, dtype=">u4").tobytes())
    h.update(np.ascontiguousarray(img_u8, dtype=np.uint8).tobytes())
    return h.hexdigest()
