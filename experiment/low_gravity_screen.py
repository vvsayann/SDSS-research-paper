"""Screen LAMOST spectra for low gravity using Balmer and helium line depths."""

from dataclasses import dataclass

import numpy as np
from scipy.special import expit

from spectral_domain import BALMER_BLUE


HE_I = np.array([4027.33, 4389.16, 4472.74, 4714.46, 4923.30, 5877.25])
HE_II = np.array([4201.28, 4542.86, 4687.02, 5413.01])


def line_depths(wave, flux, weights):
    valid = np.isfinite(flux) & np.isfinite(weights) & (weights > 0)

    def depth(centers, lo, hi):
        distance = abs(wave[None, :] - centers[:, None])
        windows = (distance >= lo) & (distance <= hi) & valid
        means = [np.mean(1.0 - flux[window]) for window in windows if window.any()]
        return np.median(means) if means else np.nan

    core = depth(BALMER_BLUE, 0, 4)
    inner = depth(BALMER_BLUE, 6, 16)
    outer = depth(BALMER_BLUE, 16, 32)
    # He II 4686 can be affected by winds. The other He II lines supply the ratio.
    he_i = depth(HE_I, 0, 5)
    he_ii = depth(HE_II[[0, 1, 3]], 0, 5)
    return np.array([core, inner, outer, outer / max(inner, 0.01), he_i, he_ii])


@dataclass(frozen=True)
class LowGravityScreen:
    coefficients: np.ndarray
    intercept: float
    threshold: float

    def __post_init__(self):
        if (self.coefficients.shape != (6,) or not np.isfinite(self.coefficients).all()
                or not np.isfinite(self.intercept) or not 0 < self.threshold < 1):
            raise ValueError("Invalid low-gravity screen coefficients or threshold.")

    def matches(self, wave, flux, weights):
        features = line_depths(wave, flux, weights)
        if not np.isfinite(features).all():
            return False
        return bool(expit(features @ self.coefficients + self.intercept) >= self.threshold)
