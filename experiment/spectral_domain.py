"""Estimate input coverage from the saved model's normalized training spectra."""

from dataclasses import dataclass

import numpy as np
from scipy.spatial.distance import cdist
from sklearn.decomposition import PCA


# Vacuum wavelengths in angstroms. The gate uses the blue Balmer profiles
# and helium features that carry temperature and gravity information.
BALMER_BLUE = np.array([4102.89, 4341.68, 4862.72])
HELIUM_BLUE = np.array([4027.33, 4201.28, 4389.16, 4472.74, 4542.86,
                       4687.02, 4714.46, 4923.30, 5413.01])
SPLIT_TEMPERATURE_K = 26000.0
TEMPERATURE_GAP_K = (24836.5, 27331.0)
MIN_LOGG = 3.25
MIN_SNRG = {"B": 198.01, "O": 127.64}


def snrg_value(header):
    try:
        return float(header.get("SNRG"))
    except (ValueError, TypeError):
        return np.nan


@dataclass(frozen=True)
class DomainAssessment:
    group: str
    distance: float
    status: str


class SpectralDomain:
    """A three-neighbor distance in whitened PCA space, calibrated on training rows."""

    def __init__(self, model):
        wave = np.asarray(model.wave)
        weights = np.asarray(model.tr_ivar)
        flux = np.asarray(model.tr_flux)
        if len(flux) < 4 or flux.shape != weights.shape or flux.shape[1] != len(wave):
            raise ValueError("The model needs four or more aligned training spectra.")

        balmer = np.min(abs(wave[:, None] - BALMER_BLUE), axis=1)
        helium = np.min(abs(wave[:, None] - HELIUM_BLUE), axis=1)
        self.pixels = ((balmer <= 45) | (helium <= 10)) & ((weights > 0).mean(axis=0) >= 0.90)
        if self.pixels.sum() < 12:
            raise ValueError("The model lacks usable Balmer and helium training pixels.")
        selected = np.where(weights[:, self.pixels] > 0, flux[:, self.pixels], np.nan)
        self.median = np.nanmedian(selected, axis=0)
        selected = np.where(np.isfinite(selected), selected, self.median)
        self.pca = PCA(n_components=min(8, len(flux) - 1), svd_solver="full")
        self.pca.fit(selected)
        self.scale = np.sqrt(np.maximum(self.pca.explained_variance_, 1e-10))
        self.embedded = self.pca.transform(selected) / self.scale
        groups = getattr(model, "tr_spectral_groups", None)
        if groups is None:
            # The original saved model predates per-row class metadata.
            groups = np.where(np.asarray(model.tr_labels)[:, 0] < SPLIT_TEMPERATURE_K, "B", "O")
        self.groups = np.asarray(groups)
        if self.groups.shape != (len(flux),) or not np.isin(self.groups, ["B", "O"]).all():
            raise ValueError("Expected B or O metadata for every training spectrum.")

        within_training = cdist(self.embedded, self.embedded)
        np.fill_diagonal(within_training, np.inf)
        nearest = np.sort(within_training, axis=1)[:, :3].mean(axis=1)
        self.limit = float(np.quantile(nearest, 0.95))
        self.training_max = float(nearest.max())

    def assess(self, flux, weights, snrg):
        if not np.isfinite(snrg) or snrg < min(MIN_SNRG.values()):
            return DomainAssessment("", np.nan, "low or missing g-band S/N")
        good = (weights[self.pixels] > 0) & np.isfinite(flux[self.pixels])
        if good.mean() < 0.90:
            return DomainAssessment("", np.nan, "insufficient usable diagnostic pixels")
        samples = np.where(good, flux[self.pixels], self.median)
        embedding = self.pca.transform(samples[None, :]) / self.scale
        distances = cdist(embedding, self.embedded)[0]
        closest = np.argsort(distances, kind="stable")[:3]
        # The nearest spectra supply the S/N class before any label is fitted.
        group = "B" if np.count_nonzero(self.groups[closest] == "B") >= 2 else "O"
        distance = float(distances[closest].mean())
        if snrg < MIN_SNRG[group]:
            return DomainAssessment(group, distance, "low or missing g-band S/N")
        status = "in domain" if distance <= self.limit else "out of domain"
        return DomainAssessment(group, distance, status)
