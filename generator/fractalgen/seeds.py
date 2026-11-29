"""Deterministic seed lineage (rendering_conventions.md, "Randomness, lineage and retries").

A child seed is the first 16 bytes of SHA-256 over the UTF-8 canonical JSON array
``[version, master_seed, class_slug, parent_index, attempt, purpose]``, read as a
big-endian 128-bit integer, and used to seed NumPy PCG64.

The task contract is that every image is reproducible from
``(class_id, parent_seed, view_seed)``.  We therefore use two levels:

* ``parent_seed`` = child seed with purpose ``"parent"`` (the conventions' formula,
  verbatim).
* Every substream of a parent (``params``, ``physics``, ``render``, ``diagnostic``)
  is a child seed of the same formula with ``master_seed`` replaced by the parent
  seed's hex string and ``parent_index``/``attempt`` fixed at 0.  Likewise
  ``view_seed`` hashes ``[version, parent_seed_hex, slug, 0, view_index, "view"]``.

So the full lineage is recoverable from the parent seed alone, and the parent seed
from (master_seed, slug, parent_index, attempt).  See ISSUES.md #G1.
"""
from __future__ import annotations

import hashlib
import json

import numpy as np

SEED_SCHEME_VERSION = "fractalgen-seed-v1"
RNG_DESCRIPTION = {
    "bit_generator": "numpy.random.PCG64",
    "seed_byte_order": "big-endian (first 16 bytes of SHA-256)",
    "normal_sampler": "numpy Generator.standard_normal (ziggurat)",
    "numpy_version": np.__version__,
}

PURPOSES = ("params", "physics", "render", "augment", "diagnostic")


def canonical_json(obj) -> str:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def child_seed(version: str, master_seed, class_slug: str, parent_index: int,
               attempt: int, purpose: str) -> int:
    payload = canonical_json([version, master_seed, class_slug, int(parent_index),
                              int(attempt), purpose]).encode("utf-8")
    return int.from_bytes(hashlib.sha256(payload).digest()[:16], "big")


def seed_hex(seed: int) -> str:
    return f"{seed:032x}"


def parent_seed(master_seed: int, class_slug: str, parent_index: int, attempt: int,
                version: str = SEED_SCHEME_VERSION) -> int:
    return child_seed(version, int(master_seed), class_slug, parent_index, attempt, "parent")


def substream_seed(pseed: int, class_slug: str, purpose: str,
                   version: str = SEED_SCHEME_VERSION) -> int:
    if purpose not in PURPOSES:
        raise ValueError(f"unknown purpose {purpose!r}")
    return child_seed(version, seed_hex(pseed), class_slug, 0, 0, purpose)


def view_seed(pseed: int, class_slug: str, view_index: int,
              version: str = SEED_SCHEME_VERSION) -> int:
    return child_seed(version, seed_hex(pseed), class_slug, 0, int(view_index), "view")


def rng_from_seed(seed: int) -> np.random.Generator:
    return np.random.Generator(np.random.PCG64(int(seed)))


class ParentStreams:
    """Separate generators for parameter draws, physical randomness and rendering."""

    def __init__(self, pseed: int, class_slug: str):
        self.parent_seed = int(pseed)
        self.class_slug = class_slug
        self.seeds = {p: substream_seed(pseed, class_slug, p) for p in PURPOSES}

    def rng(self, purpose: str) -> np.random.Generator:
        return rng_from_seed(self.seeds[purpose])
