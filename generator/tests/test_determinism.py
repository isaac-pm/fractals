import csv
from pathlib import Path

import numpy as np
import pytest
from PIL import Image

from fractalgen import measures as M
from fractalgen.pipeline import RunConfig, generate_parent, regenerate, run
from conftest import PHASE1


@pytest.mark.parametrize("slug", PHASE1)
def test_parent_is_deterministic(slug, thr):
    for idx in range(4):
        a = generate_parent(slug, idx, 11, 256, 100, thr.data)
        b = generate_parent(slug, idx, 11, 256, 100, thr.data)
        assert a["accepted"] and b["accepted"]
        assert a["params"] == b["params"] and a["parent_seed"] == b["parent_seed"]
        assert M.image_hash(a["image"]) == M.image_hash(b["image"])
        assert len(a["failures"]) == len(b["failures"])


@pytest.mark.parametrize("slug", ["recursive-percolation", "multiplicative-cascade"])
def test_master_seed_changes_output(slug, thr):
    a = generate_parent(slug, 1, 0, 256, 100, thr.data)
    b = generate_parent(slug, 1, 1, 256, 100, thr.data)
    assert M.image_hash(a["image"]) != M.image_hash(b["image"])


def _manifest(out):
    with open(out / "manifest.csv", newline="") as fh:
        return list(csv.DictReader(fh))


@pytest.fixture(scope="module")
def two_runs(tmp_path_factory):
    outs = []
    for k in range(2):
        out = tmp_path_factory.mktemp(f"run{k}")
        cfg = RunConfig(out_dir=out, parents_per_class=12, views_per_parent=3, workers=1,
                        consistency_samples=2, contact_sheet=0)
        run(PHASE1, cfg, log=lambda *_: None)
        outs.append(out)
    return outs


def test_manifest_reproducible(two_runs):
    a, b = (Path(o) / "manifest.csv" for o in two_runs)
    assert a.read_bytes() == b.read_bytes()


def test_rerun_same_dir_reproduces_entries(two_runs):
    out = two_runs[0]
    before = (out / "manifest.csv").read_bytes()
    cfg = RunConfig(out_dir=out, parents_per_class=12, views_per_parent=3, workers=1,
                    consistency_samples=2, contact_sheet=0)
    run(PHASE1, cfg, log=lambda *_: None)
    assert (out / "manifest.csv").read_bytes() == before


def test_views_share_parent_split(two_runs):
    rows = _manifest(two_runs[0])
    split_of, group_split = {}, {}
    for r in rows:
        assert split_of.setdefault(r["parent_id"], r["split"]) == r["split"]
        assert group_split.setdefault(r["split_group"], r["split"]) == r["split"]


def test_regenerate_from_manifest(two_runs):
    import json
    out = two_runs[0]
    rows = _manifest(out)
    assert rows
    for r in rows[:: max(1, len(rows) // 20)]:
        img = regenerate(r["generator_id"], r["parent_seed"], json.loads(r["params_json"]),
                         r["view_seed"], int(r["resolution"]), int(r["view_index"]))
        disk = np.asarray(Image.open(out / r["image_path"]))
        assert M.image_hash(img) == r["image_hash"] == M.image_hash(disk)


def test_labels_in_manifest(two_runs):
    for r in _manifest(two_runs[0]):
        assert r["label"] == r["generator_id"] and r["label_status"] == "candidate"
