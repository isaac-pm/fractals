import hashlib
import json

from fractalgen import seeds as S
from fractalgen.catalogue import (POOLED_PERCOLATION_LABEL, LabelPolicy, class_count_lists,
                                  class_records)


def test_child_seed_matches_convention():
    payload = json.dumps(["v", 7, "slug", 3, 2, "physics"], separators=(",", ":")).encode()
    want = int.from_bytes(hashlib.sha256(payload).digest()[:16], "big")
    assert S.child_seed("v", 7, "slug", 3, 2, "physics") == want


def test_substreams_distinct_and_stable():
    p = S.parent_seed(0, "x", 0, 0)
    a, b = S.ParentStreams(p, "x"), S.ParentStreams(p, "x")
    assert a.seeds == b.seeds
    assert len(set(a.seeds.values())) == len(S.PURPOSES)
    assert S.parent_seed(0, "x", 0, 0) != S.parent_seed(0, "x", 0, 1)
    assert S.parent_seed(0, "x", 0, 0) != S.parent_seed(1, "x", 0, 0)
    assert S.view_seed(p, "x", 0) != S.view_seed(p, "x", 1)


def test_catalogue_matches_class_count_estimate():
    lists = class_count_lists()
    recs = class_records()
    stem = {f"{cid:02d}_{r['slug']}": r["status"] for cid, r in recs.items()}
    assert len(lists["candidate"]) == 22
    assert len(lists["provisional"]) == 5
    assert len(lists["control"]) == 2
    for status, stems in lists.items():
        for s in stems:
            assert stem[s] == status, s


def test_label_policy():
    recs = class_records()
    pol = LabelPolicy()
    labels = pol.production_labels()
    assert len(labels) == 21 and POOLED_PERCOLATION_LABEL in labels
    assert len(LabelPolicy(pool_percolation=False).production_labels()) == 22
    assert pol.label_fields(recs[7])["label"] == pol.label_fields(recs[15])["label"]
    everything = LabelPolicy(include_provisional=True, include_controls=True)
    for rec in recs.values():
        f = everything.label_fields(rec)
        if rec["status"] != "candidate":
            assert f["label"] == ""               # never a production label
        if rec["status"] == "control":
            assert f["control_id"] == rec["slug"]
        if rec["status"] == "provisional":
            assert not pol.may_generate(rec) and everything.may_generate(rec)
    assert not pol.may_generate(recs[27]) and not pol.may_generate(recs[28])
