"""Generator registry, keyed by catalogue slug."""
from __future__ import annotations

from .base import Generator, RenderOut
from .c02_recursive_percolation import RecursivePercolation
from .c05_multiplicative_cascade import MultiplicativeCascade
from .c29_additive_ca import AdditiveCA

_REGISTRY: dict[str, type[Generator]] = {
    cls.slug: cls for cls in (AdditiveCA, RecursivePercolation, MultiplicativeCascade)
}


def available() -> list[str]:
    return list(_REGISTRY)


def get(slug_or_id) -> Generator:
    for slug, cls in _REGISTRY.items():
        if slug_or_id in (slug, cls.class_id, str(cls.class_id)):
            return cls()
    raise KeyError(f"no generator implemented for {slug_or_id!r}")
