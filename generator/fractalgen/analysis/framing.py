"""Framing audit: empty margins / padding per view, and whether they track a parameter
stratum (within class) or the class itself (across classes).

For every view: the number of all-background rows/columns at each edge of the support
(>= 128), the empty-margin fraction, and whether the support touches all four edges.
For field observables the "background" is the image minimum value (a constant border
band would show up the same way).
"""
from __future__ import annotations

from collections import defaultdict

import numpy as np


def margins(img: np.ndarray, kind: str) -> dict:
    if kind == "field":
        fg = img != img.min()
    else:
        fg = img >= 128
    n0, n1 = fg.shape
    rows = np.flatnonzero(fg.any(axis=1))
    cols = np.flatnonzero(fg.any(axis=0))
    if rows.size == 0:
        return {"top": n0, "bottom": n0, "left": n1, "right": n1, "min": n0,
                "touch_all": False, "empty_area_frac": 1.0}
    m = {"top": int(rows[0]), "bottom": int(n0 - 1 - rows[-1]),
         "left": int(cols[0]), "right": int(n1 - 1 - cols[-1])}
    inner = (n0 - m["top"] - m["bottom"]) * (n1 - m["left"] - m["right"])
    m["min"] = min(m["top"], m["bottom"], m["left"], m["right"])
    m["touch_all"] = all(v == 0 for v in (m["top"], m["bottom"], m["left"], m["right"]))
    m["empty_area_frac"] = 1.0 - inner / (n0 * n1)
    return m


def eta_squared(values: list[float], groups: list[str]) -> float | None:
    """Fraction of variance in `values` explained by the grouping (0..1)."""
    v = np.asarray(values, float)
    if v.size < 3 or v.var() == 0:
        return None
    by = defaultdict(list)
    for x, g in zip(v, groups):
        by[g].append(x)
    between = sum(len(xs) * (np.mean(xs) - v.mean()) ** 2 for xs in by.values())
    return float(between / (v.var() * v.size))


def summarise(records: list[dict]) -> dict:
    """records: [{"stratum": str, "margins": dict}] for one class."""
    if not records:
        return {}
    ms = [r["margins"] for r in records]
    area = [m["empty_area_frac"] for m in ms]
    by = defaultdict(list)
    for r in records:
        by[r["stratum"]].append(r["margins"]["empty_area_frac"])
    return {
        "views": len(ms),
        "touch_all_edges_frac": float(np.mean([m["touch_all"] for m in ms])),
        "min_margin_px_median": float(np.median([m["min"] for m in ms])),
        "empty_margin_area_frac_mean": float(np.mean(area)),
        "empty_margin_area_frac_p5_p95": [float(np.percentile(area, 5)),
                                          float(np.percentile(area, 95))],
        "eta2_margin_vs_stratum": eta_squared(area, [r["stratum"] for r in records]),
        "margin_by_stratum": {k: round(float(np.mean(v)), 4) for k, v in sorted(by.items())},
    }
