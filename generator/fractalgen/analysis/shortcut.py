"""Shortcut baseline (Phase-1 review item 5): can the production labels be predicted from
global image statistics alone?

Features (rendering style, not structure): 16-bin grey-level histogram (fractions),
fill fraction (pixels >= 128), mean intensity, edge density (fraction of pixels whose
Sobel gradient magnitude exceeds 0.25 of the maximum possible).  Classifiers: balanced
multinomial logistic regression on standardised features and 5-nearest-neighbours.
Train on the manifest's train split, evaluate on test (+ val), so parents and their
views never straddle train and test.  If accuracy is near perfect the classes are
separable by rendering style.

Run (Phase 3):  python -m fractalgen.analysis.shortcut runs/final
Proposed fixes (NOT applied; see ISSUES.md S-1): random polarity inversion, random
thresholds that binarise a fraction of grayscale views, per-image histogram matching
to a shared target, matched margins/framing.
"""
from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage as ndi

FEATURE_NAMES = [f"hist{i:02d}" for i in range(16)] + ["fill", "mean", "edge_density"]


def features(img: np.ndarray) -> np.ndarray:
    a = img.astype(float) / 255.0
    h = np.bincount((img // 16).ravel(), minlength=16) / img.size
    gx, gy = ndi.sobel(a, 1), ndi.sobel(a, 0)
    edge = float((np.hypot(gx, gy) > 0.25 * 4 * np.sqrt(2)).mean())
    return np.concatenate([h, [float((img >= 128).mean()), float(a.mean()), edge]])


def load(run_dir: Path, statuses=("candidate",)):
    X, y, split, gid = [], [], [], []
    with open(run_dir / "manifest.csv", newline="") as fh:
        for r in csv.DictReader(fh):
            if r["label_status"] not in statuses or not r["label"]:
                continue
            X.append(features(np.asarray(Image.open(run_dir / r["image_path"]))))
            y.append(r["label"])
            split.append(r["split"])
            gid.append(r["split_group"])
    return np.array(X), np.array(y), np.array(split), np.array(gid)


def evaluate(run_dir: Path) -> dict:
    from sklearn.linear_model import LogisticRegression
    from sklearn.metrics import balanced_accuracy_score, confusion_matrix
    from sklearn.neighbors import KNeighborsClassifier
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler

    X, y, split, _ = load(run_dir)
    tr, te = split == "train", split != "train"
    labels = sorted(set(y))
    out = {"n_train": int(tr.sum()), "n_test": int(te.sum()), "labels": labels,
           "features": FEATURE_NAMES, "chance": 1 / len(labels)}
    models = {
        "logreg": make_pipeline(StandardScaler(), LogisticRegression(
            max_iter=5000, class_weight="balanced")),
        "knn5": make_pipeline(StandardScaler(), KNeighborsClassifier(5)),
    }
    for name, m in models.items():
        m.fit(X[tr], y[tr])
        pred = m.predict(X[te])
        cm = confusion_matrix(y[te], pred, labels=labels)
        recall = (np.diag(cm) / np.maximum(cm.sum(axis=1), 1)).round(3)
        out[name] = {"balanced_accuracy": float(balanced_accuracy_score(y[te], pred)),
                     "per_class_recall": dict(zip(labels, recall.tolist())),
                     "confusion": cm.tolist()}
    return out


if __name__ == "__main__":
    run = Path(sys.argv[1])
    res = evaluate(run)
    (run / "reports").mkdir(exist_ok=True)
    (run / "reports" / "shortcut_baseline.json").write_text(json.dumps(res, indent=1))
    for k in ("logreg", "knn5"):
        print(k, round(res[k]["balanced_accuracy"], 3))
