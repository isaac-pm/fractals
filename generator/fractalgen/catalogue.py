"""Read-only access to the research catalogue and the label policy.

Label policy (task rules + analysis/class_count_estimate.md):

* The 22 ``candidate`` records get production labels.
* Static (07) and invasion (15) percolation share one production label
  (``percolation-cluster-mass``, the catalogue's ``pilot_label``) until the
  distinguishability protocol separates them.  ``pool_percolation=False`` gives
  each its own slug; that is an explicit opt-in, not the default.
* The 5 ``provisional`` records are only generated behind ``include_provisional``
  and are written with an empty production label and a separate
  ``provisional_label`` column.
* The 2 ``control`` records never receive a production label, whatever the flags.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

import yaml

RESEARCH_ROOT = Path(__file__).resolve().parents[2]
CATALOGUE_PATH = RESEARCH_ROOT / "catalogue" / "catalogue.yaml"
CLASS_COUNT_PATH = RESEARCH_ROOT / "analysis" / "class_count_estimate.md"

POOLED_PERCOLATION_LABEL = "percolation-cluster-mass"
POOLED_PERCOLATION_IDS = (7, 15)


@lru_cache(maxsize=4)
def load_catalogue(path: str | None = None) -> dict:
    p = Path(path) if path else CATALOGUE_PATH
    with open(p, encoding="utf-8") as fh:
        return yaml.safe_load(fh)


def class_records(path: str | None = None) -> dict[int, dict]:
    return {int(c["id"]): c for c in load_catalogue(path)["classes"]}


def record_by_slug(slug: str) -> dict:
    for c in class_records().values():
        if c["slug"] == slug:
            return c
    raise KeyError(slug)


def class_count_lists(path: str | None = None) -> dict[str, list[str]]:
    """Parse the candidate/provisional/control lists out of class_count_estimate.md.

    Returns spec file stems (e.g. ``01_affine-ifs``) per section, so that the code
    can check the catalogue against the analysis document rather than trusting one.
    """
    text = Path(path or CLASS_COUNT_PATH).read_text(encoding="utf-8")
    out: dict[str, list[str]] = {}
    section = None
    for line in text.splitlines():
        m = re.match(r"^## (Candidate|Provisional|Controls?)", line)
        if m:
            section = {"Candidate": "candidate", "Provisional": "provisional"}.get(
                m.group(1), "control")
            out[section] = []
            continue
        if line.startswith("## "):
            section = None
        if section:
            m = re.search(r"\(\.\./classes/(\d\d_[a-z0-9-]+)\.md\)", line)
            if m:
                out[section].append(m.group(1))
    return out


@dataclass(frozen=True)
class LabelPolicy:
    include_provisional: bool = False
    include_controls: bool = False
    pool_percolation: bool = True

    def may_generate(self, rec: dict) -> bool:
        status = rec["status"]
        if status == "candidate":
            return True
        if status == "provisional":
            return self.include_provisional
        if status == "control":
            return self.include_controls
        raise ValueError(f"unknown status {status!r} for class {rec['id']}")

    def label_fields(self, rec: dict) -> dict[str, str]:
        """Columns written to the manifest for one class."""
        status = rec["status"]
        fields = {"label": "", "label_status": status, "provisional_label": "",
                  "control_id": "", "generator_id": rec["slug"]}
        if status == "candidate":
            if int(rec["id"]) in POOLED_PERCOLATION_IDS and self.pool_percolation:
                fields["label"] = POOLED_PERCOLATION_LABEL
            else:
                fields["label"] = rec["slug"]
        elif status == "provisional":
            fields["provisional_label"] = rec["slug"]
        elif status == "control":
            fields["control_id"] = rec["slug"]
        return fields

    def production_labels(self) -> list[str]:
        labels = []
        for rec in class_records().values():
            if rec["status"] == "candidate":
                lab = self.label_fields(rec)["label"]
                if lab not in labels:
                    labels.append(lab)
        return labels
