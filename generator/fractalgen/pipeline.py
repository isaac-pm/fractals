"""sample parameters -> render -> validate -> views -> deduplicate -> write.

Per class:

1. ``generate_parent`` (parallel over parent indices): up to ``max_attempts``
   attempts; the stratum is fixed per parent index, parameters and physics are
   redrawn per attempt.  Every failed attempt is logged with its reason codes.  The
   accepted parent's views are rendered in the same worker (the native observable
   never leaves it); each view is revalidated and redrawn up to
   ``max_view_attempts`` times from its own view seed.
2. Dedup: exact parent duplicates are dropped; byte-identical and verified
   near-duplicate views join their parents.  Each component is one split group, so
   all views of a parent and all near-duplicate parents share a split.  Split
   assignment depends only on the group, never on a view.
3. Atomic writes: PNG per view, manifest/rejection shards per class, report.
"""
from __future__ import annotations

import csv
import hashlib
import io
import json
import os
import platform
import time
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
from PIL import Image

from . import __version__
from . import gates as G
from . import measures as M
from . import seeds as S
from .analysis import framing
from .catalogue import LabelPolicy, record_by_slug
from .classes import get as get_generator
from .config import Thresholds
from .consistency import compare_resolutions
from .dedup import canonical_hash, deduplicate

MANIFEST_FIELDS = [
    "image_path", "class_id", "generator_id", "label", "label_status", "provisional_label",
    "control_id", "family", "parent_id", "parent_index", "attempt", "master_seed",
    "parent_seed", "view_index", "view_seed", "augmentation", "split", "split_group",
    "stratum", "params_json", "observable", "viewport_json", "native_size", "resolution",
    "parent_hash", "image_hash", "dedup_status", "degeneracy_flags", "acceptance_json",
    "native_stats_json", "generator_version", "package_version", "seed_scheme",
    "threshold_version", "rng_json",
]
REJECTION_FIELDS = ["class_id", "generator_id", "parent_index", "attempt", "parent_seed",
                    "stratum", "params_json", "reasons", "diagnostics_json"]


@dataclass
class RunConfig:
    out_dir: Path
    master_seed: int = 0
    resolution: int = 256
    parents_per_class: int = 64
    views_per_parent: int = 1
    max_attempts: int = 100
    split_fractions: dict = field(default_factory=lambda: {"train": 0.8, "val": 0.1, "test": 0.1})
    workers: int = max(1, (os.cpu_count() or 2) - 1)
    thresholds: Thresholds = field(default_factory=Thresholds.load)
    policy: LabelPolicy = field(default_factory=LabelPolicy)
    consistency_samples: int = 16
    contact_sheet: int = 32


# ----------------------------------------------------------------- helpers
def _json(obj) -> str:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), default=_np_default)


def _np_default(o):
    if isinstance(o, np.generic):
        return o.item()
    if isinstance(o, np.ndarray):
        return o.tolist()
    raise TypeError(type(o))


def atomic_write_bytes(path: Path, data: bytes):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f".{path.name}.tmp{os.getpid()}")
    with open(tmp, "wb") as fh:
        fh.write(data)
        fh.flush()
        os.fsync(fh.fileno())
    os.replace(tmp, path)


def png_bytes(img: np.ndarray) -> bytes:
    buf = io.BytesIO()
    Image.fromarray(img, mode="L").save(buf, format="PNG", optimize=False, compress_level=6)
    return buf.getvalue()


def write_png_checked(path: Path, img: np.ndarray):
    """Refuse to overwrite an existing parent/view file with different content."""
    if path.exists():
        old = np.asarray(Image.open(path))
        if M.image_hash(old) != M.image_hash(img):
            raise RuntimeError(f"{path} exists with different content: bump the generator version")
        return
    atomic_write_bytes(path, png_bytes(img))


def write_csv_atomic(path: Path, fields: list[str], rows: list[dict]):
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=fields, lineterminator="\n")
    w.writeheader()
    for r in rows:
        w.writerow(r)
    atomic_write_bytes(path, buf.getvalue().encode("utf-8"))


def split_for(group_key: str, fractions: dict) -> str:
    u = int.from_bytes(hashlib.sha256(group_key.encode()).digest()[:8], "big") / 2 ** 64
    acc = 0.0
    for name, frac in fractions.items():
        acc += frac
        if u < acc:
            return name
    return list(fractions)[-1]


# ------------------------------------------------------- views (shared logic)
def make_view(gen, native, params, parent_out, n, pseed: int, view_index: int, thr):
    """Deterministic view k of a parent: (image, meta, failures)."""
    vseed = S.view_seed(pseed, gen.slug, view_index)
    rng = S.rng_from_seed(vseed)
    max_tries = int(thr.data.get("samplers", {}).get("views", {}).get("max_view_attempts", 10))
    fails = []
    for k in range(max_tries):
        img, meta = gen.render_view(native, params, parent_out, n, rng, view_index)
        rv = gen.revalidate_view(img, thr)
        if rv.ok:
            return img, {**meta, "view_attempts": k + 1}, S.seed_hex(vseed), fails
        fails.append({"view_index": view_index, "try": k, "meta": meta, "reasons": rv.reasons})
    return None, None, S.seed_hex(vseed), fails


# ------------------------------------------------------- one parent (worker)
def generate_parent(slug: str, parent_index: int, master_seed: int, n: int,
                    max_attempts: int, thr_data: dict, n_views: int = 1) -> dict:
    thr = Thresholds(thr_data)
    gen = get_generator(slug, thr)
    stratum_rng = S.rng_from_seed(
        S.child_seed(S.SEED_SCHEME_VERSION, int(master_seed), slug, parent_index, 0, "stratum"))
    stratum = gen.sample_stratum(stratum_rng, parent_index=parent_index)
    failures = []
    t0 = time.perf_counter()
    for attempt in range(max_attempts):
        pseed = S.parent_seed(master_seed, slug, parent_index, attempt)
        streams = S.ParentStreams(pseed, slug)
        params = gen.sample_params(streams.rng("params"), stratum, n)
        try:
            native = gen.simulate(params, streams.rng("physics"))
            out = gen.render(native, params, n)
            res = gen.validate(native, out, params, thr)
        except (ValueError, FloatingPointError, ArithmeticError) as exc:  # explicit failures
            res = G.GateResult(ok=False, reasons=[f"exception.{type(exc).__name__}"],
                               diag={"message": str(exc)})
            out = native = None
        if not res.ok:
            failures.append({"parent_index": parent_index, "attempt": attempt,
                             "parent_seed": S.seed_hex(pseed), "stratum": stratum,
                             "params": params, "reasons": res.reasons, "diag": res.diag})
            continue
        views, view_failures, seen = [], [], set()
        for v in range(n_views):
            img, meta, vseed, vf = make_view(gen, native, params, out, n, pseed, v, thr)
            view_failures += vf
            if img is None:
                continue
            h = M.image_hash(img)
            if h in seen:                       # byte-identical view of the same parent
                continue
            seen.add(h)
            views.append({"view_index": v, "view_seed": vseed, "image": img, "meta": meta,
                          "hash": h, "degeneracy_flags":
                              G.degeneracy_audit(img, thr["audit"], gen.observable_kind)})
        key = gen.canonical_key(params) or canonical_hash(out.image, gen.augmentations)
        return {
            "accepted": True, "parent_index": parent_index, "attempt": attempt,
            "parent_seed": S.seed_hex(pseed), "stratum": stratum, "params": params,
            "image": out.image, "parent_key": key, "observable": out.observable,
            "viewport": out.viewport.to_json(), "render_stats": out.stats,
            "acceptance": res.diag, "native_stats": gen.native_stats(native),
            "degeneracy_flags": G.degeneracy_audit(out.image, thr["audit"], gen.observable_kind),
            "views": views, "view_failures": view_failures, "failures": failures,
            "seconds": time.perf_counter() - t0,
        }
    return {"accepted": False, "parent_index": parent_index, "stratum": stratum,
            "failures": failures, "views": [], "view_failures": [],
            "seconds": time.perf_counter() - t0}


def regenerate(slug: str, parent_seed_hex: str, params: dict, view_seed_hex: str | None = None,
               n: int = 256, view_index: int = 0, thr: Thresholds | None = None) -> np.ndarray:
    """Rebuild one image from (class, parent_seed, view_seed) and its stored params."""
    thr = thr or Thresholds.load()
    gen = get_generator(slug, thr)
    pseed = int(parent_seed_hex, 16)
    native = gen.simulate(params, S.ParentStreams(pseed, slug).rng("physics"))
    out = gen.render(native, params, n)
    if view_seed_hex is None:
        return out.image
    img, _, vseed, _ = make_view(gen, native, params, out, n, pseed, view_index, thr)
    assert vseed == view_seed_hex, "view seed does not match parent seed lineage"
    return img


# --------------------------------------------------------------- one class
def run_class(slug: str, cfg: RunConfig, log=print) -> dict:
    thr = cfg.thresholds
    gen = get_generator(slug, thr)
    rec = record_by_slug(slug)
    if not cfg.policy.may_generate(rec):
        raise PermissionError(f"{slug} is {rec['status']}; enable it explicitly")
    labels = cfg.policy.label_fields(rec)
    out = Path(cfg.out_dir)
    t0 = time.perf_counter()

    args = [(slug, i, cfg.master_seed, cfg.resolution, cfg.max_attempts, thr.data,
             cfg.views_per_parent) for i in range(cfg.parents_per_class)]
    workers = min(cfg.workers, 2) if gen.uses_gpu else cfg.workers   # one CUDA context each
    if workers > 1:
        import multiprocessing as mp
        ctx = mp.get_context("spawn") if gen.uses_gpu else None   # CUDA cannot fork
        with ProcessPoolExecutor(workers, mp_context=ctx) as ex:
            results = list(ex.map(generate_parent, *zip(*args), chunksize=2))
    else:
        results = [generate_parent(*a) for a in args]

    accepted = [r for r in results if r["accepted"]]
    failures = [f for r in results for f in r["failures"]]

    # ---- dedup + split planning
    views = [(i, v["image"]) for i, r in enumerate(accepted) for v in r["views"]]
    vref = [(i, j) for i, r in enumerate(accepted) for j in range(len(r["views"]))]
    dd = deduplicate([r["parent_key"] for r in accepted], views, gen.augmentations,
                     gen.observable_kind, thr["dedup"])
    pid = {i: f"c{gen.class_id:02d}-{r['parent_index']:06d}-{r['parent_seed'][:12]}"
           for i, r in enumerate(accepted)}
    # split groups = dedup components joined with spec-mandated parameter neighbourhoods
    from .dedup import UnionFind
    uf = UnionFind(len(accepted))
    first_by_key: dict[str, int] = {}
    for i, r in enumerate(accepted):
        uf.union(i, dd["group"][i])
        k = gen.split_key(r["params"])
        if k is not None:
            uf.union(i, first_by_key.setdefault(k, i))
    sgroup = [uf.find(i) for i in range(len(accepted))]
    group_key = {i: f"{slug}|{cfg.master_seed}|{pid[sgroup[i]]}" for i in range(len(accepted))}
    split = {i: split_for(group_key[i], cfg.split_fractions) for i in range(len(accepted))}
    group_size = Counter(dd["group"][i] for i in range(len(accepted)) if dd["keep"][i])
    dropped_views = {vref[k] for k, d in enumerate(dd["drop_view"]) if d}

    # ---- writes
    rows, frame_records = [], []
    common = {
        "class_id": gen.class_id, "family": rec["slug"], "master_seed": cfg.master_seed,
        "resolution": cfg.resolution, "generator_version": gen.version,
        "package_version": __version__, "seed_scheme": S.SEED_SCHEME_VERSION,
        "threshold_version": thr.version, "rng_json": _json(S.RNG_DESCRIPTION), **labels,
    }
    for i, r in enumerate(accepted):
        if not dd["keep"][i]:
            continue
        phash = M.image_hash(r["image"])
        for j, v in enumerate(r["views"]):
            if (i, j) in dropped_views:
                continue
            rel = Path("images") / slug / f"{pid[i]}_v{v['view_index']:02d}.png"
            write_png_checked(out / rel, v["image"])
            skey = gen.stratum_key(r["stratum"])
            frame_records.append({"stratum": skey,
                                  "margins": framing.margins(v["image"], gen.observable_kind)})
            rows.append({
                **common, "image_path": str(rel), "parent_id": pid[i],
                "parent_index": r["parent_index"], "attempt": r["attempt"],
                "parent_seed": r["parent_seed"], "view_index": v["view_index"],
                "view_seed": v["view_seed"], "augmentation": _json(v["meta"]),
                "split": split[i], "split_group": pid[sgroup[i]], "stratum": skey,
                "params_json": _json(r["params"]), "observable": r["observable"],
                "viewport_json": _json(r["viewport"]),
                "native_size": _json(r["native_stats"].get("native_shape")),
                "parent_hash": phash, "image_hash": v["hash"],
                "dedup_status": "near-dup-group" if group_size[dd["group"][i]] > 1 else "unique",
                "degeneracy_flags": "|".join(v["degeneracy_flags"]),
                "acceptance_json": _json({**r["acceptance"], "render": r["render_stats"]}),
                "native_stats_json": _json(r["native_stats"]),
            })

    write_csv_atomic(out / "manifests" / f"{slug}.csv", MANIFEST_FIELDS, rows)
    write_csv_atomic(out / "rejections" / f"{slug}.csv", REJECTION_FIELDS, [
        {"class_id": gen.class_id, "generator_id": slug, "parent_index": f["parent_index"],
         "attempt": f["attempt"], "parent_seed": f["parent_seed"],
         "stratum": gen.stratum_key(f["stratum"]), "params_json": _json(f["params"]),
         "reasons": "|".join(f["reasons"]), "diagnostics_json": _json(f["diag"])}
        for f in failures])

    # ---- resolution consistency on a sample of accepted parents
    cons = []
    for r in accepted[: cfg.consistency_samples]:
        streams = S.ParentStreams(int(r["parent_seed"], 16), slug)
        native = gen.simulate(r["params"], streams.rng("physics"))
        cons.append(compare_resolutions(gen, native, r["params"], cfg.resolution,
                                        thr["consistency"]))

    report = summarise(gen, cfg, results, accepted, failures, dd, rows, cons,
                       framing.summarise(frame_records), time.perf_counter() - t0)
    report["dedup"]["split_groups"] = len({sgroup[i] for i in range(len(accepted))
                                          if dd["keep"][i]})
    atomic_write_bytes(out / "reports" / f"{slug}.json",
                       json.dumps(report, indent=1, default=_np_default).encode())
    atomic_write_bytes(out / "reports" / f"{slug}_dedup_pairs.json",
                       json.dumps(dd["pairs"], indent=0).encode())
    if cfg.contact_sheet:
        from .contact import contact_sheet
        tiles = []
        for i, r in enumerate(accepted):
            if dd["keep"][i] and r["views"]:
                tiles.append({"image": r["views"][0]["image"],
                              "caption": caption_for(r, r["views"][0]["meta"])})
            if len(tiles) >= cfg.contact_sheet:
                break
        contact_sheet(tiles, out / "contact_sheets" / f"{slug}.png",
                      title=f"{gen.class_id:02d} {slug}  "
                            f"({labels['label'] or labels['label_status']}) v{gen.version}")
    log(f"[{slug}] parents {len(accepted)}/{len(results)} accepted, "
        f"attempt reject rate {report['attempt_reject_rate']:.3f}, "
        f"distinct parents {report['dedup']['distinct_parents']}, images {len(rows)}, "
        f"{report['seconds']:.1f}s")
    return report


def caption_for(r: dict, view_meta: dict | None = None) -> str:
    p = r["params"]
    short = {k: (round(v, 3) if isinstance(v, float) else v) for k, v in p.items()
             if not isinstance(v, (list, dict)) and k not in ("rows", "columns", "raster", "rule")}
    vm = ""
    if view_meta:
        vm = " " + " ".join(f"{k}={v}" for k, v in view_meta.items()
                            if k not in ("view_attempts", "x0", "y0", "t0") and
                            not isinstance(v, (list, dict)))
    return f"#{r['parent_index']} " + " ".join(f"{k}={v}" for k, v in short.items()) + vm


def summarise(gen, cfg, results, accepted, failures, dd, rows, cons, frame, seconds):
    attempts = len(failures) + len(accepted)
    reasons = Counter(code for f in failures for code in f["reasons"])
    by_stratum = defaultdict(lambda: {"parents": 0, "accepted": 0, "attempts": 0,
                                      "failed_attempts": 0, "exhausted": 0})
    for r in results:
        k = gen.stratum_key(r["stratum"])
        s = by_stratum[k]
        s["parents"] += 1
        s["failed_attempts"] += len(r["failures"])
        s["attempts"] += len(r["failures"]) + (1 if r["accepted"] else 0)
        s["accepted"] += int(r["accepted"])
        s["exhausted"] += int(not r["accepted"])
    for s in by_stratum.values():
        s["reject_rate"] = s["failed_attempts"] / s["attempts"] if s["attempts"] else None
    view_fail = [f for r in accepted for f in r["view_failures"]]
    view_reasons = Counter(c for f in view_fail for c in f["reasons"])
    flagged = Counter(f for r in accepted for v in r["views"] for f in v["degeneracy_flags"])
    kept = [i for i in range(len(accepted)) if dd["keep"][i]]
    groups = Counter(dd["group"][i] for i in kept)
    rate = len(failures) / attempts if attempts else None
    thr_hi = cfg.thresholds["audit"]["report_reject_rate_above"]
    view_meta_counts = Counter()
    for r in accepted:
        for v in r["views"]:
            for k in ("kind", "s", "M"):
                if k in v["meta"]:
                    view_meta_counts[f"{k}={v['meta'][k]}"] += 1
    return {
        "class_id": gen.class_id, "slug": gen.slug, "generator_version": gen.version,
        "threshold_version": cfg.thresholds.version, "resolution": cfg.resolution,
        "master_seed": cfg.master_seed, "parents_requested": len(results),
        "parents_accepted": len(accepted), "parents_exhausted": len(results) - len(accepted),
        "attempts": attempts, "failed_attempts": len(failures), "attempt_reject_rate": rate,
        "first_attempt_reject_rate": float(np.mean([bool(r["failures"]) for r in results])),
        "reject_rate_above_threshold": bool(rate is not None and rate > thr_hi),
        "reasons": dict(reasons.most_common()),
        "by_stratum": dict(sorted(by_stratum.items())),
        "view_attempt_failures": len(view_fail), "view_failure_reasons": dict(view_reasons),
        "view_meta_counts": dict(view_meta_counts),
        "degeneracy_flags_on_views": dict(flagged),
        "views_flagged_degenerate": sum(1 for r in accepted for v in r["views"]
                                        if v["degeneracy_flags"]),
        "dedup": {"accepted": len(accepted), "exact_duplicate_parents": dd["keep"].count(False),
                  "kept_parents": len(kept), "cross_parent_identical_views": sum(dd["drop_view"]),
                  "phash_candidate_pairs": len(dd["pairs"]),
                  "verified_near_duplicate_pairs": sum(p["verified"] for p in dd["pairs"]),
                  "distinct_parents": len(groups),
                  "largest_group": max(groups.values()) if groups else 0},
        "images_written": len(rows), "splits": dict(Counter(r["split"] for r in rows)),
        "framing": frame,
        "resolution_consistency": {
            "n": len(cons), "failed": sum(not c["ok"] for c in cons),
            "max_mean_abs_diff": max((c["mean_abs_diff"] for c in cons), default=None),
            "min_correlation": min((c["correlation"] for c in cons), default=None)},
        "seconds": seconds, "seconds_per_parent_mean":
            float(np.mean([r["seconds"] for r in results])) if results else None,
        "machine": {"python": platform.python_version(), "numpy": np.__version__,
                    "platform": platform.platform(), "float": "float64",
                    "gpu": bool(getattr(gen, "uses_gpu", False))},
    }


def run(slugs: list[str], cfg: RunConfig, log=print) -> list[dict]:
    reports = [run_class(s, cfg, log) for s in slugs]
    merge_manifests(Path(cfg.out_dir))
    write_summary(Path(cfg.out_dir))
    return reports


def merge_manifests(out: Path):
    rows = []
    for p in sorted((out / "manifests").glob("*.csv")):
        with open(p, newline="", encoding="utf-8") as fh:
            rows += list(csv.DictReader(fh))
    rows.sort(key=lambda r: (int(r["class_id"]), int(r["parent_index"]), int(r["view_index"])))
    write_csv_atomic(out / "manifest.csv", MANIFEST_FIELDS, rows)


def write_summary(out: Path):
    reports = [json.loads(p.read_text()) for p in sorted((out / "reports").glob("*.json"))
               if not p.name.endswith("_dedup_pairs.json")]
    reports.sort(key=lambda r: r["class_id"])
    lines = ["| id | class | parents ok/req | attempt reject | >50% | exhausted | distinct parents | "
             "verified near-dup pairs | views flagged degenerate | margin area (mean) | "
             "touch all edges | res-consistency fails | images |",
             "|---:|---|---:|---:|:-:|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for r in reports:
        fr = r.get("framing") or {}
        lines.append(
            f"| {r['class_id']} | {r['slug']} | {r['parents_accepted']}/{r['parents_requested']} | "
            f"{r['attempt_reject_rate']:.3f} | {'**YES**' if r['reject_rate_above_threshold'] else 'no'} | "
            f"{r['parents_exhausted']} | {r['dedup']['distinct_parents']} | "
            f"{r['dedup']['verified_near_duplicate_pairs']} | {r['views_flagged_degenerate']} | "
            f"{fr.get('empty_margin_area_frac_mean', float('nan')):.3f} | "
            f"{fr.get('touch_all_edges_frac', float('nan')):.2f} | "
            f"{r['resolution_consistency']['failed']}/{r['resolution_consistency']['n']} | "
            f"{r['images_written']} |")
    atomic_write_bytes(out / "summary.md", ("\n".join(lines) + "\n").encode())
