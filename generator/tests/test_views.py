"""View rules from the Phase-1 review: CA windows, percolation crops, framing audit."""
import numpy as np

from fractalgen.analysis import framing
from fractalgen.classes import get
from fractalgen.pipeline import generate_parent


def test_ca_views_binary_integer_scale_and_apex_cap(thr):
    kinds, scales = [], []
    for i in range(1, 61):
        r = generate_parent("additive-cellular-automata", i, 0, 256, 100, thr.data, n_views=5)
        for v in r["views"]:
            img = v["image"]
            assert img.shape == (256, 256) and set(np.unique(img)) <= {0, 255}
            s = v["meta"]["s"]
            assert s in (1, 2, 3)
            if s > 1:   # every s x s block (aligned to the pixel offset) is constant
                if v["meta"]["mirror"]:
                    img = img[:, ::-1]
                oy, ox = v["meta"].get("px_off", [0, 0])
                a = img[(s - oy) % s:, (s - ox) % s:]
                h, w = a.shape[0] // s * s, a.shape[1] // s * s
                blocks = a[:h, :w].reshape(h // s, s, w // s, s)
                assert (blocks.min(axis=(1, 3)) == blocks.max(axis=(1, 3))).all()
            kinds.append(v["meta"]["kind"])
            scales.append(s)
    apex = kinds.count("apex") / len(kinds)
    assert apex <= 0.20, apex
    assert len(set(scales)) == 3


def test_ca_interior_window_hides_cone(thr):
    g = get("additive-cellular-automata")
    params = g.sample_params(np.random.default_rng(1), {"n_sites": 3}, 256)
    nat = g.simulate(params, None)
    out = g.render(nat, params, 256)
    for k in range(40):
        img, meta = g.render_view(nat, params, out, 256, np.random.default_rng(k), 1)
        if meta["kind"] != "interior":
            continue
        s, t0, x0 = meta["s"], meta["t0"], meta["x0"]
        cells = -(-256 // s)
        c = params["columns"] // 2
        L, R = min(params["sites"]), max(params["sites"])
        assert x0 > c + L - t0 and x0 + cells - 1 < c + R + t0    # inside the cone


def test_percolation_m3_crop_no_padding(thr):
    g = get("recursive-percolation")
    params = g.sample_params(np.random.default_rng(0), {"M": 3, "p_bin": 4}, 256)
    assert params["depth"] == 6
    nat = g.simulate(params, np.random.default_rng(3))
    out = g.render(nat, params, 256)
    for k in range(10):
        img, meta = g.render_view(nat, params, out, 256, np.random.default_rng(k), 1)
        y0, x0, side = meta["crop"]
        assert side == 256 and 0 <= y0 <= 729 - 256 and 0 <= x0 <= 729 - 256
        from fractalgen import augment as A
        crop = np.where(nat["grid"][y0:y0 + 256, x0:x0 + 256], 255, 0).astype(np.uint8)
        assert np.array_equal(A.apply(meta["op"], crop), img)     # exactly 1 px per cell


def test_framing_margins():
    img = np.zeros((256, 256), np.uint8)
    img[10:200, 20:250] = 255
    m = framing.margins(img, "support")
    assert (m["top"], m["bottom"], m["left"], m["right"]) == (10, 56, 20, 6)
    assert not m["touch_all"]
    assert framing.eta_squared([0, 0, 1, 1], ["a", "a", "b", "b"]) == 1.0
