"""Generator interface.

A generator turns ``(stratum, params, physics rng)`` into a native observable,
renders a reference parent image, validates it, and renders *views*.  Lifecycle
(driven by ``pipeline.py``):

    stratum = sample_stratum(rng_stratum, parent_index)   # fixed across retries
    params  = sample_params(rng_params, stratum, N)       # canonical JSON
    native  = simulate(params, rng_physics)               # raw observable, in memory
    out     = render(native, params, N)                   # reference parent render
    gate    = validate(native, out, params, thresholds)   # GateResult
    view    = render_view(native, params, out, N, rng_view, k)   # k = 0..V-1
    revalidate_view(view)                                  # retried <= max_view_attempts

Retries redraw ``params`` within the same stratum and the physical randomness, so a
hard regime is never silently replaced by an easier one; exhausted strata are
reported.  By default a view is a permitted exact symmetry of the reference render;
classes whose views are windows/crops/zooms override ``render_view``.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

from .. import augment as A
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
    version: str = "0"
    uses_gpu: bool = False

    def __init__(self, thr: Thresholds | None = None):
        self.thr = thr or Thresholds.load()
        self.cfg = self.thr.data.get("samplers", {}).get(self.slug, {})

    # ----------------------------------------------------------- sampling
    def sample_stratum(self, rng: np.random.Generator, parent_index: int = 0) -> dict:
        return {}

    def sample_params(self, rng: np.random.Generator, stratum: dict, n: int) -> dict:
        raise NotImplementedError

    def stratum_key(self, stratum: dict) -> str:
        return ",".join(f"{k}={v}" for k, v in sorted(stratum.items())) or "all"

    def split_key(self, params: dict) -> str | None:
        """Parameter neighbourhood whose parents must share a split (specs that ask to
        group e.g. one (b, lambda) or one Julia parameter), or None."""
        return None

    def canonical_key(self, params: dict) -> str | None:
        """Exact parent identity when params determine the output (else None)."""
        return None

    # ---------------------------------------------------------- simulation
    def simulate(self, params: dict, rng: np.random.Generator) -> dict:
        raise NotImplementedError

    def render(self, native: dict, params: dict, n: int) -> RenderOut:
        raise NotImplementedError

    def validate(self, native: dict, out: RenderOut, params: dict,
                 thr: Thresholds) -> GateResult:
        raise NotImplementedError

    # --------------------------------------------------------------- views
    def render_view(self, native: dict, params: dict, parent: RenderOut, n: int,
                    rng: np.random.Generator, view_index: int) -> tuple[np.ndarray, dict]:
        op = A.choose_op(rng, self.augmentations, view_index)
        return A.apply(op, parent.image), {"op": op}

    def revalidate_view(self, img: np.ndarray, thr: Thresholds) -> GateResult:
        """Gate applied again after augmentation (clipping/coverage/connectivity)."""
        raise NotImplementedError

    def native_stats(self, native: dict) -> dict:
        return {}
