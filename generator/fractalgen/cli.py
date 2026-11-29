"""Command line: ``python -m fractalgen.cli generate --classes 29,2,5 --parents 512``."""
from __future__ import annotations

import argparse
from pathlib import Path

from .catalogue import LabelPolicy, class_records
from .classes import available, get
from .config import Thresholds
from .pipeline import RunConfig, run


def main(argv=None):
    ap = argparse.ArgumentParser(prog="fractalgen")
    sub = ap.add_subparsers(dest="cmd", required=True)

    g = sub.add_parser("generate", help="generate images + manifest")
    g.add_argument("--classes", default="all",
                   help="comma-separated slugs or ids, or 'all' (implemented + allowed)")
    g.add_argument("--out", type=Path, default=Path("output"))
    g.add_argument("--resolution", type=int, default=256)
    g.add_argument("--parents", type=int, default=64, help="parents per class")
    g.add_argument("--views", type=int, default=1, help="views per parent")
    g.add_argument("--master-seed", type=int, default=0)
    g.add_argument("--max-attempts", type=int, default=100)
    g.add_argument("--workers", type=int, default=None)
    g.add_argument("--thresholds", type=Path, default=None, help="YAML overrides")
    g.add_argument("--include-provisional", action="store_true")
    g.add_argument("--include-controls", action="store_true",
                   help="generate controls (never production-labelled)")
    g.add_argument("--separate-percolation", action="store_true",
                   help="give static and invasion percolation separate labels (opt-in)")
    g.add_argument("--contact-sheet", type=int, default=32)

    sub.add_parser("list", help="list catalogue classes and implementation status")

    a = ap.parse_args(argv)
    if a.cmd == "list":
        impl = set(available())
        pol = LabelPolicy()
        for cid, rec in sorted(class_records().items()):
            lab = pol.label_fields(rec)
            print(f"{cid:2d} {rec['slug']:28s} {rec['status']:11s} "
                  f"label={lab['label'] or '-':28s} {'IMPLEMENTED' if rec['slug'] in impl else ''}")
        return

    policy = LabelPolicy(include_provisional=a.include_provisional,
                         include_controls=a.include_controls,
                         pool_percolation=not a.separate_percolation)
    recs = {r["slug"]: r for r in class_records().values()}
    if a.classes == "all":
        slugs = [s for s in available() if policy.may_generate(recs[s])]
    else:
        slugs = [get(tok.strip()).slug for tok in a.classes.split(",")]
    cfg = RunConfig(out_dir=a.out, master_seed=a.master_seed, resolution=a.resolution,
                    parents_per_class=a.parents, views_per_parent=a.views,
                    max_attempts=a.max_attempts, thresholds=Thresholds.load(a.thresholds),
                    policy=policy, contact_sheet=a.contact_sheet)
    if a.workers:
        cfg.workers = a.workers
    run(slugs, cfg)


if __name__ == "__main__":
    main()
