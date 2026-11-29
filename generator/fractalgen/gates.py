"""Shared acceptance gates S, C, H, F, L and the degeneracy audit.

Every gate returns ``GateResult(ok, reasons, diag)``; reason codes are stable
strings (``"S.occupancy"``) used in the rejection logs.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

from . import measures as M


@dataclass
class GateResult:
    ok: bool = True
    reasons: list[str] = field(default_factory=list)
    diag: dict = field(default_factory=dict)

    def fail(self, code: str):
        self.ok = False
        self.reasons.append(code)

    def merge(self, other: "GateResult", prefix: str | None = None) -> "GateResult":
        self.ok &= other.ok
        self.reasons += other.reasons
        if prefix:
            self.diag[prefix] = other.diag
        else:
            self.diag.update(other.diag)
        return self


def support_mask(img_u8: np.ndarray, threshold: float = 0.5) -> np.ndarray:
    """Binary support of an 8-bit coverage image (coverage >= threshold)."""
    return img_u8.astype(float) >= threshold * 255.0


def gate_S(img_u8: np.ndarray, cfg: dict) -> GateResult:
    r = GateResult()
    n = img_u8.shape[0]
    mask = support_mask(img_u8, cfg["coverage_threshold"])
    occ = float(mask.mean())
    long_, short = M.bbox_sides(mask)
    r.diag.update(occupancy=occ, bbox_long=long_, bbox_short=short)
    lo, hi = cfg["occupancy"]
    if not lo <= occ <= hi:
        r.fail("S.occupancy")
    if long_ < cfg["bbox_long_min_frac"] * n:
        r.fail("S.bbox_long")
    if short < cfg["bbox_short_min_frac"] * n:
        r.fail("S.bbox_short")
    return r


def gate_C(img_u8: np.ndarray, cfg: dict, span_short_override: float | None = None) -> GateResult:
    r = GateResult()
    n = img_u8.shape[0]
    mask = support_mask(img_u8, cfg["coverage_threshold"])
    cov = float(mask.mean())
    long_, short = M.bbox_sides(mask)
    r.diag.update(coverage=cov, span_long=long_, span_short=short)
    lo, hi = cfg["coverage"]
    if not lo <= cov <= hi:
        r.fail("C.coverage")
    if long_ < cfg["span_long_min_frac"] * n:
        r.fail("C.span_long")
    short_min = cfg["span_short_min_frac"] if span_short_override is None else span_short_override
    if short < short_min * n:
        r.fail("C.span_short")
    return r


def gate_F(raw: np.ndarray, img_u8: np.ndarray, cfg: dict) -> GateResult:
    r = GateResult()
    finite = bool(np.all(np.isfinite(raw)))
    r.diag["raw_finite"] = finite
    if not finite:
        r.fail("F.nonfinite")
        return r
    var = float(np.var(raw))
    p1, p99 = np.percentile(raw, [1, 99])
    levels = M.n_levels(img_u8)
    ent = M.entropy_bits(img_u8)
    r.diag.update(raw_var=var, raw_p1=float(p1), raw_p99=float(p99),
                  display_levels=levels, display_entropy_bits=ent)
    if not var > 0:
        r.fail("F.zero_variance")
    if not p99 > p1:
        r.fail("F.coincident_percentiles")
    if levels < cfg["min_display_levels"]:
        r.fail("F.display_levels")
    if ent < cfg["min_entropy_bits"]:
        r.fail("F.entropy")
    return r


def gate_H(hits: np.ndarray, cfg: dict, cropped_frac: float = 0.0) -> GateResult:
    r = GateResult()
    total = float(hits.sum())
    if total <= 0:
        r.fail("H.empty")
        return r
    occ = int(np.count_nonzero(hits))
    mx = float(hits.max() / total)
    r.diag.update(occupied_bins=occ, max_bin_frac=mx, cropped_frac=cropped_frac)
    if occ < cfg["min_occupied_bins"]:
        r.fail("H.occupied_bins")
    if mx >= cfg["max_bin_frac"]:
        r.fail("H.max_bin")
    if cropped_frac > cfg["max_cropped_frac"]:
        r.fail("H.cropped")
    return r


def gate_L(mask: np.ndarray, cfg: dict) -> GateResult:
    ok, diag = M.gate_L(mask, cfg)
    r = GateResult(diag={"L": diag})
    if not diag.get("slope_ok", ok):
        r.fail("L.scaling")
    if not diag.get("fill_ok", True):
        r.fail("L.fill_cap")
    if not diag.get("gap_ok", True):
        r.fail("L.hull_gaps")
    return r


def degeneracy_audit(img_u8: np.ndarray, cfg: dict, observable_kind: str) -> list[str]:
    """Flags for accepted images that look degenerate anyway (gate-independent)."""
    flags = []
    n = img_u8.shape[0]
    levels = M.n_levels(img_u8)
    if levels < cfg["min_distinct_levels"] and observable_kind == "field":
        flags.append("few_levels")
    if observable_kind in ("support", "curve", "density"):
        fg = float((img_u8 >= 128).mean())
        if fg > cfg["max_fg_frac"]:
            flags.append("nearly_full")
        if fg < cfg["min_fg_frac"] and observable_kind != "curve":
            flags.append("nearly_empty")
    side = M.largest_constant_square(img_u8, foreground_only=observable_kind != "field")
    if side * side > cfg["max_uniform_block_frac"] * n * n:
        flags.append("uniform_block")
    return flags
