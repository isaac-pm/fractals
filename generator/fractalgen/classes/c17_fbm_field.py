"""17 · Fractional Brownian height fields (periodic spectral approximation).

Spec: classes/17_fractional-brownian-field.md.  512^2 real white noise -> FFT, DC = 0,
coefficient k multiplied by |k|^(-1-H) (signed integer frequency index), inverse FFT,
real part, central 256^2 crop, subtract the centre value.  H ~ U[.15,.85], C = .5.
Display: height-field convention (winsorise percentiles 1/99, linear).  The exact
Cholesky reference on a 24^2 grid is ``exact_fbm`` (calibration / tests).
"""
from __future__ import annotations

import numpy as np

from .. import gates as G
from ..catalogue import record_by_slug
from ..raster import field_display, fixed_viewport
from .base import Generator, RenderOut


def spectral_fbm(H: float, side: int, crop: int, rng) -> np.ndarray:
    W = np.fft.fft2(rng.standard_normal((side, side)))
    k = np.fft.fftfreq(side) * side
    kk = np.hypot(*np.meshgrid(k, k, indexing="ij"))
    kk[0, 0] = 1.0
    W *= kk ** (-1.0 - H)
    W[0, 0] = 0.0
    Z = np.real(np.fft.ifft2(W))
    o = (side - crop) // 2
    Z = Z[o:o + crop, o:o + crop]
    return Z - Z[crop // 2, crop // 2]


def exact_fbm(H: float, side: int, rng, C: float = 0.5) -> np.ndarray:
    """Exact anchored fBm on a side^2 grid by Cholesky (origin omitted, reinserted)."""
    yy, xx = np.mgrid[0:side, 0:side]
    P = np.stack([xx.ravel(), yy.ravel()], 1)[1:].astype(float)
    a = 2 * H
    nrm = np.hypot(P[:, 0], P[:, 1]) ** a
    D = np.hypot(P[:, None, 0] - P[None, :, 0], P[:, None, 1] - P[None, :, 1]) ** a
    Cov = C * (nrm[:, None] + nrm[None, :] - D)
    Lc = np.linalg.cholesky(Cov + 1e-10 * np.eye(len(P)))
    z = np.concatenate([[0.0], Lc @ rng.standard_normal(len(P))])
    return z.reshape(side, side)


def variogram(Z: np.ndarray, lags=(2, 4, 8, 16, 32)):
    vx = [float(np.mean((Z[:, l:] - Z[:, :-l]) ** 2)) for l in lags]
    vy = [float(np.mean((Z[l:, :] - Z[:-l, :]) ** 2)) for l in lags]
    return vx, vy


class FractionalBrownianField(Generator):
    class_id = 17
    slug = "fractional-brownian-field"
    observable_kind = "field"
    augmentations = ("id", "r90", "r180", "r270", "fh", "fv", "tr", "atr")
    version = "17.1"
    N_BINS = 7
    LAGS = (2, 4, 8, 16, 32)

    def __init__(self, thr=None):
        super().__init__(thr)
        s = record_by_slug(self.slug)["proposed_sampler_settings"]
        self.H = tuple(float(v) for v in s["H"])
        self.fft_side, self.crop = int(s["fft_side"]), int(s["crop_side"])

    def sample_stratum(self, rng, parent_index=0):
        return {"H_bin": int(rng.integers(self.N_BINS))}

    def sample_params(self, rng, stratum, n):
        lo, hi = self.H
        w = (hi - lo) / self.N_BINS
        a = lo + stratum["H_bin"] * w
        return {"H": float(rng.uniform(a, a + w)), "C": 0.5, "fft_side": self.fft_side,
                "crop": self.crop, "simulator": "periodic-spectral"}

    def simulate(self, params, rng):
        return {"Z": spectral_fbm(params["H"], params["fft_side"], params["crop"], rng)}

    def render(self, native, params, n):
        Z = native["Z"]
        if n != Z.shape[0]:
            from ..raster import nearest_sample
            Z = nearest_sample(Z, fixed_viewport(0, 0, Z.shape[0]), n)
        img, stats = field_display(Z)
        return RenderOut(image=img, viewport=fixed_viewport(0, 0, native["Z"].shape[0]),
                         observable="field:height", stats=stats, raw=Z)

    def native_stats(self, native):
        Z = native["Z"]
        return {"native_shape": list(Z.shape), "stopping_reason": "direct",
                "raw_min": float(Z.min()), "raw_max": float(Z.max()), "raw_var": float(Z.var())}

    def validate(self, native, out, params, thr):
        r = G.GateResult()
        r.merge(G.gate_F(out.raw, out.image, thr.shared["F"]), prefix="F")
        vx, vy = variogram(native["Z"], self.LAGS)
        lv = np.log(np.asarray(self.LAGS, float))
        slope = float(np.polyfit(np.concatenate([lv, lv]), np.log(np.concatenate([vx, vy])), 1)[0])
        ratio = vx[2] / vy[2]
        r.diag.update(variogram_slope=slope, target_2H=2 * params["H"], xy_ratio_lag8=ratio,
                      display=out.stats)
        if abs(slope - 2 * params["H"]) > 0.40:
            r.fail("17.variogram_slope")
        if not 0.5 <= ratio <= 2:
            r.fail("17.anisotropy")
        return r

    def revalidate_view(self, img, thr):
        return G.gate_F(img.astype(float), img, thr.shared["F"])
