"""Threshold configuration: load defaults, deep-merge overrides, hash the result."""
from __future__ import annotations

import copy
import hashlib
from pathlib import Path

import yaml

from ..seeds import canonical_json

DEFAULT_THRESHOLDS = Path(__file__).with_name("thresholds.yaml")


def _merge(base: dict, over: dict) -> dict:
    out = copy.deepcopy(base)
    for k, v in (over or {}).items():
        if isinstance(v, dict) and isinstance(out.get(k), dict):
            out[k] = _merge(out[k], v)
        else:
            out[k] = copy.deepcopy(v)
    return out


class Thresholds:
    def __init__(self, data: dict):
        self.data = data
        self.version = "thr-" + hashlib.sha256(
            canonical_json(data).encode()).hexdigest()[:12]

    @classmethod
    def load(cls, override: str | Path | dict | None = None) -> "Thresholds":
        with open(DEFAULT_THRESHOLDS, encoding="utf-8") as fh:
            data = yaml.safe_load(fh)
        if override is not None:
            if not isinstance(override, dict):
                with open(override, encoding="utf-8") as fh:
                    override = yaml.safe_load(fh) or {}
            data = _merge(data, override)
        return cls(data)

    @property
    def shared(self) -> dict:
        return self.data["shared"]

    def cls(self, slug: str) -> dict:
        return self.data.get("classes", {}).get(slug, {})

    def __getitem__(self, key):
        return self.data[key]
