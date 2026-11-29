"""Generator registry, keyed by catalogue slug."""
from __future__ import annotations

import importlib
import pkgutil

from .base import Generator, RenderOut

_REGISTRY: dict[str, type[Generator]] = {}


def _discover():
    if _REGISTRY:
        return
    for mod in sorted(m.name for m in pkgutil.iter_modules(__path__) if m.name.startswith("c")):
        module = importlib.import_module(f"{__name__}.{mod}")
        for obj in vars(module).values():
            if isinstance(obj, type) and issubclass(obj, Generator) and obj is not Generator \
                    and getattr(obj, "slug", None) and obj.__module__ == module.__name__:
                _REGISTRY[obj.slug] = obj


def available() -> list[str]:
    _discover()
    return sorted(_REGISTRY, key=lambda s: _REGISTRY[s].class_id)


def get(slug_or_id, thr=None) -> Generator:
    _discover()
    for slug, cls in _REGISTRY.items():
        if slug_or_id in (slug, cls.class_id, str(cls.class_id), f"{cls.class_id:02d}"):
            return cls(thr)
    raise KeyError(f"no generator implemented for {slug_or_id!r}")
