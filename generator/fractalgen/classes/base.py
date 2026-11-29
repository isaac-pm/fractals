"""Generator interface.

A generator turns ``(stratum, params, physics rng)`` into a native observable,
renders it at any square resolution N, and validates it.  Lifecycle (driven by
``pipeline.py``):

    stratum = sample_stratum(rng_stratum)                 # fixed across retries
    params  = sample_params(rng_params, stratum, N)       # canonical JSON
    native  = simulate(params, rng_physics)               # raw observable, in memory
    out     = render(native, params, N)                   # RenderOut
    gate    = validate(native, out, params, thresholds)   # GateResult

Retries redraw ``params`` within the same stratum and the physical randomness,
so a hard regime is never silently replaced by an easier one; exhausted strata
are reported.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

from ..config import Thresholds
from ..gates import GateResult
from ..raster import Viewport


@dataclass
class RenderOut:
    image: np.ndarray               # (N, N) uint8
    viewport: Viewport
    observable: str                 # observable ID, e.g. "support:spacetime"
    stats: dict = field(default_factory=dict)
    mask: np.ndarray | None = None  # binary support at N (if the observable has one)
    raw: np.ndarray | None = None   # raw field at N (if the observable is a field)


class Generator:
    class_id: int
    slug: str
    observable_kind: str            # "support" | "curve" | "field" | "density"
    augmentations: tuple[str, ...] = ("id",)
    native_is_resolution_free: bool = True  # same params => same native at any N
    version: str = "0"

    # ----------------------------------------------------------- sampling
    def sample_stratum(self, rng: np.random.Generator) -> dict:
        return {}

    def sample_params(self, rng: np.random.Generator, stratum: dict, n: int) -> dict:
        raise NotImplementedError

    def stratum_key(self, stratum: dict) -> str:
        return ",".join(f"{k}={v}" for k, v in sorted(stratum.items())) or "all"

    # ---------------------------------------------------------- simulation
    def simulate(self, params: dict, rng: np.random.Generator) -> dict:
        raise NotImplementedError

    def render(self, native: dict, params: dict, n: int) -> RenderOut:
        raise NotImplementedError

    def validate(self, native: dict, out: RenderOut, params: dict,
                 thr: Thresholds) -> GateResult:
        raise NotImplementedError

    def revalidate_view(self, img: np.ndarray, thr: Thresholds) -> GateResult:
        """Gate applied again after augmentation (clipping/coverage/connectivity)."""
        raise NotImplementedError

    def native_stats(self, native: dict) -> dict:
        return {}
