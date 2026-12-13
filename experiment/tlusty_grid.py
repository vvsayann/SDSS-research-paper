"""Compile optical TLUSTY/SYNSPEC spectra and fit the LAMOST line profiles."""

import argparse
from dataclasses import dataclass
from copy import copy
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.ndimage import gaussian_filter1d, median_filter

from low_gravity_screen import HE_I, HE_II, LowGravityScreen
from spectrum_reader import C_KMS
from spectral_domain import BALMER_BLUE, MIN_LOGG, TEMPERATURE_GAP_K


GRID_WAVE = np.arange(3880.0, 6820.1, 0.5)
RV_GRID = np.arange(-200.0, 201.0, 25.0)


def vacuum_wavelength(air):
    return air * (1.0 + 2.735182e-4 + 131.4182 / air**2 + 2.76249e8 / air**4)


def instrument_profiles(wave, flux, resolution, rotations):
    dv = 18.0
    log_wave = np.arange(np.log(wave[0]), np.log(wave[-1]), dv / C_KMS)
    fine = np.exp(log_wave)
    signal = np.interp(fine, wave, flux)
    broadened = gaussian_filter1d(signal, C_KMS / (resolution * 2.35482 * dv), mode="nearest")
    for rotation in rotations:
        radius = int(rotation // dv)
        velocity = np.arange(-radius, radius + 1) * dv
        if radius:
            profile = np.maximum(1 - (velocity / rotation)**2, 0)
            kernel = 0.8 * np.sqrt(profile) + 0.3 * np.pi * profile
            signal = np.convolve(broadened, kernel / kernel.sum(), mode="same")
        else:
            signal = broadened
        sampled = np.interp(GRID_WAVE, fine, signal)
        # Match the approximate 202 Å width of the observed continuum filter.
        continuum = median_filter(sampled, size=405, mode="nearest")
        yield sampled / continuum


def compile_grid(manifest, resolution, rotations):
    table = pd.read_csv(manifest)
    if not np.isfinite(resolution) or resolution <= 0:
        raise ValueError("Resolving power must be finite and positive.")
    if any(not np.isfinite(value) or value < 0 for value in rotations):
        raise ValueError("Rotation speeds must be finite and nonnegative.")
    if table.empty or table[["teff_K", "logg", "file", "medium", "source"]].isna().any().any():
        raise ValueError("Each grid row needs Teff, log g, file, wavelength medium, and source.")
    teff, logg, vsini, templates = [], [], [], []
    for row in table.itertuples(index=False):
        path = manifest.parent / row.file
        wave, flux = np.loadtxt(path, unpack=True)
        if (wave.ndim != 1 or not np.isfinite([wave, flux]).all() or (flux <= 0).any()
                or wave[0] <= 0 or not np.all(np.diff(wave) > 0)):
            raise ValueError(f"{path}: expected increasing wavelengths and positive finite flux.")
        medium = row.medium.strip().lower()
        if medium == "air":
            wave = vacuum_wavelength(wave)
        elif medium != "vacuum":
            raise ValueError(f"{path}: wavelength medium must be air or vacuum.")
        if wave[0] > GRID_WAVE[0] - 15 or wave[-1] < GRID_WAVE[-1] + 15:
            raise ValueError(f"{path}: synthetic spectrum must span at least 3865–6835 Å.")
        for rotation, profile in zip(rotations, instrument_profiles(wave, flux, resolution, rotations),
                                     strict=True):
            teff.append(row.teff_K)
            logg.append(row.logg)
            vsini.append(rotation)
            templates.append(profile)
    return OpticalGrid(GRID_WAVE.copy(), np.asarray(templates), np.asarray(teff, float),
                       np.asarray(logg, float), np.asarray(vsini, float))


@dataclass(frozen=True)
class GridFit:
    teff_K: float
    logg: float
    vsini_kms: float
    residual_rv_kms: float
    reduced_chi2: float
    at_boundary: bool


@dataclass(frozen=True)
class FitOptions:
    rotation: bool = True
    local_continuum: bool = False
    mask_cores: bool = False
    helium_temperature: bool = False


def interpolate_templates(wave, templates, query):
    if query[0] < wave[0] or query[-1] > wave[-1]:
        raise ValueError("Synthetic grid does not cover the requested line windows.")
    right = np.searchsorted(wave, query).clip(1, len(wave) - 1)
    fraction = (query - wave[right - 1]) / (wave[right] - wave[right - 1])
    return templates[:, right - 1] * (1 - fraction) + templates[:, right] * fraction


def continuum_scale(values, blue, red, fraction):
    left = np.median(values[..., blue], axis=-1)[..., None]
    right = np.median(values[..., red], axis=-1)[..., None]
    return left * (1 - fraction) + right * fraction


def helium_scores(wave, templates, flux, weights):
    # He II 4686 is wind-sensitive. Use He I 4471 and 4922, and He II 4542 and 5411.
    windows = [(abs(wave[:, None] - centers) <= 5).any(axis=1) & (weights > 0)
               for centers in (HE_I[[2, 4]], HE_II[[1, 3]])]
    if min(window.sum() for window in windows) < 4:
        raise ValueError("Insufficient usable helium pixels for a temperature from ionization balance.")
    neutral, ionized = [np.mean(1.0 - flux[window]) for window in windows]
    neutral_var, ionized_var = [(1.0 / weights[window]).sum() / window.sum() ** 2 for window in windows]
    if neutral <= 3 * np.sqrt(neutral_var):
        raise ValueError("He I is too weak for the helium temperature diagnostic.")
    model_neutral, model_ionized = [np.mean(1.0 - templates[:, window], axis=1) for window in windows]
    valid = model_neutral > 0
    score = np.full(len(templates), np.inf)
    ratio = model_ionized[valid] / model_neutral[valid]
    # Profile out the unknown common depth scale for two independent means.
    score[valid] = (ionized - ratio * neutral) ** 2 / (ionized_var + ratio**2 * neutral_var)
    if not np.isfinite(score).any():
        raise ValueError("The grid has no usable helium ratios.")
    return score


def helium_temperature(wave, templates, teff, flux, weights):
    score = helium_scores(wave, templates, flux, weights)
    # Profile over the nuisance dimensions before selecting a single temperature.
    temperatures = np.unique(teff)
    profile = [np.min(score[teff == value]) for value in temperatures]
    return temperatures[np.argmin(profile)]


class OpticalGrid:
    def for_visit(self, wave, prepare):
        """Keep the unshifted grid immutable and reuse each processed RV for this visit."""
        visit = copy(self)
        visit.visit_wave = wave
        visit.prepare = prepare
        visit.processed = {}
        return visit

    def profiles(self, wave, pixels, rv, candidate):
        if hasattr(self, "processed"):
            if not np.array_equal(wave, self.visit_wave):
                raise ValueError("Visit and fitting wavelengths differ.")
            if rv not in self.processed:
                self.processed[rv] = self.prepare(rv)
            return self.processed[rv][np.ix_(candidate, pixels)]
        beta = rv / C_KMS
        shift = np.sqrt((1 + beta) / (1 - beta))
        templates = self.templates if len(candidate) == len(self.teff) else self.templates[candidate]
        return interpolate_templates(self.wave, templates, wave[pixels] / shift)

    def __init__(self, wave, templates, teff, logg, vsini, low_gravity_screen=None, *,
                 fit_options=FitOptions(), max_reduced_chi2=None):
        if (wave.ndim != 1 or len(wave) < 3 or templates.shape != (len(teff), len(wave))
                or len(teff) != len(logg) or len(teff) != len(vsini)
                or not np.isfinite(wave).all() or not np.isfinite(templates).all()
                or not np.isfinite([teff, logg, vsini]).all() or not np.all(np.diff(wave) > 0)
                or (teff <= 0).any() or (vsini < 0).any()):
            raise ValueError("Invalid optical grid axes, labels, or flux.")
        lo, hi = TEMPERATURE_GAP_K
        gap = (teff > lo) & (teff < hi)
        if not ((gap & (logg < MIN_LOGG)).any() and (teff <= lo).any()
                and (teff >= hi).any() and (logg >= MIN_LOGG).any()):
            raise ValueError("The grid must cover both sides of the gap and low gravity within it.")
        self.wave, self.templates = wave, templates
        self.teff, self.logg, self.vsini = teff, logg, vsini
        self.low_gravity_screen = low_gravity_screen
        self.fit_options = fit_options
        if max_reduced_chi2 is not None and (not np.isfinite(max_reduced_chi2) or max_reduced_chi2 <= 0):
            raise ValueError("The fit-quality ceiling must be finite and positive.")
        self.max_reduced_chi2 = max_reduced_chi2

    @classmethod
    def load(cls, path):
        with np.load(path, allow_pickle=False) as data:
            screen = None
            if "screen_coefficients" in data:
                screen = LowGravityScreen(data["screen_coefficients"], float(data["screen_intercept"]),
                                          float(data["screen_threshold"]))
            options = FitOptions(*map(bool, data["fit_options"])) if "fit_options" in data else FitOptions()
            ceiling = float(data["max_reduced_chi2"]) if "max_reduced_chi2" in data else None
            return cls(data["wave"], data["templates"], data["teff"], data["logg"], data["vsini"], screen,
                       fit_options=options, max_reduced_chi2=ceiling)

    def save(self, path):
        fields = dict(wave=self.wave, templates=self.templates, teff=self.teff, logg=self.logg, vsini=self.vsini)
        if self.low_gravity_screen is not None:
            screen = self.low_gravity_screen
            fields.update(screen_coefficients=screen.coefficients, screen_intercept=screen.intercept,
                          screen_threshold=screen.threshold)
        options = self.fit_options
        fields["fit_options"] = [options.rotation, options.local_continuum, options.mask_cores, options.helium_temperature]
        if self.max_reduced_chi2 is not None:
            fields["max_reduced_chi2"] = self.max_reduced_chi2
        np.savez_compressed(path, **fields)

    def suggests_low_gravity(self, wave, flux, weights):
        """Use helium profiles and Balmer wings to screen for low gravity."""
        if self.low_gravity_screen is not None and self.low_gravity_screen.matches(wave, flux, weights):
            return True
        try:
            return self.fit(wave, flux, weights, balmer_wings_only=True, options=FitOptions()).logg < MIN_LOGG
        except ValueError:
            return False

    def quality_failure(self, result, wave, flux, weights):
        if self.max_reduced_chi2 is None:
            return None
        if result.reduced_chi2 > self.max_reduced_chi2:
            return "physical fit residuals exceed the development-sample limit"
        try:
            joint = self.fit(wave, flux, weights, options=FitOptions(local_continuum=True))
        except ValueError:
            return "joint Balmer and helium fit is unavailable"
        if joint.at_boundary or abs(result.logg - joint.logg) > 0.30:
            return "helium-first and joint profile gravities disagree"
        return None

    def fit(self, wave, flux, weights, *, balmer_wings_only=False, options=None, balmer_only=False):
        if options is None:
            options = self.fit_options
        good = (weights > 0) & np.isfinite(weights) & np.isfinite(flux)
        balmer_distance = abs(wave[:, None] - BALMER_BLUE)
        balmer = balmer_distance <= 45
        if balmer_only or balmer_wings_only or options.mask_cores or options.helium_temperature:
            # Exclude the cores, which can be distorted by winds or emission.
            balmer &= balmer_distance >= 8
        he1 = abs(wave[:, None] - HE_I) <= 9
        he2 = abs(wave[:, None] - HE_II) <= 9
        if (np.count_nonzero((balmer & good[:, None]).sum(axis=0) >= 22) < 2
                or (not balmer_only and (not ((he1 & good[:, None]).sum(axis=0) >= 5).any()
                                         or not ((he2 & good[:, None]).sum(axis=0) >= 5).any()))):
            raise ValueError("Insufficient usable Balmer, He I, or He II diagnostic pixels.")
        use = good & (balmer.any(axis=1) | he1.any(axis=1) | he2.any(axis=1))
        candidate = np.flatnonzero(np.ones(len(self.vsini), dtype=bool) if options.rotation else self.vsini == 0)
        if not len(candidate):
            raise ValueError("The grid has no zero-rotation templates.")
        if balmer_only:
            use = good & balmer.any(axis=1)
        elif options.helium_temperature:
            helium = he1.any(axis=1) | he2.any(axis=1)
            values = self.profiles(wave, helium, 0.0, candidate)
            temperature = helium_temperature(wave[helium], values, self.teff[candidate], flux[helium], weights[helium])
            candidate = candidate[self.teff[candidate] == temperature]
            use = good & balmer.any(axis=1)
        target, observed, ivar = wave[use], flux[use].copy(), weights[use].copy()
        local = []
        if options.local_continuum:
            for center in BALMER_BLUE[:2]:
                distance = wave - center
                blue = good & (distance >= -78) & (distance <= -52)
                red = good & (distance >= 52) & (distance <= 78)
                line = abs(target - center) <= 45
                if not line.any() or min(blue.sum(), red.sum()) < 5:
                    continue
                anchor_flux = np.r_[flux[blue], flux[red]]
                fraction = ((target[line] - np.median(wave[blue]))
                            / (np.median(wave[red]) - np.median(wave[blue])))
                split = blue.sum()
                scale = continuum_scale(anchor_flux, slice(0, split), slice(split, None), fraction)
                if np.any(scale <= 0):
                    raise ValueError("Nonpositive local Balmer continuum.")
                observed[line] /= scale
                ivar[line] *= scale**2
                local.append((line, blue | red, split, fraction))
        best = np.inf, 0, 0.0
        for rv in RV_GRID:
            values = self.profiles(wave, use, rv, candidate)
            for line, anchors, split, fraction in local:
                anchor_values = self.profiles(wave, anchors, rv, candidate)
                values[:, line] /= continuum_scale(anchor_values, slice(0, split), slice(split, None), fraction)
            chi2 = (values - observed)**2 @ ivar
            index = int(chi2.argmin())
            if chi2[index] < best[0]:
                best = float(chi2[index]), candidate[index], rv
        loss, index, rv = best
        teff, logg = self.teff[index], self.logg[index]
        # Compare against the available grid at the fitted gravity and temperature.
        temperature_slice = self.teff[np.isclose(self.logg, logg)]
        gravity_slice = self.logg[np.isclose(self.teff, teff)]
        boundary = (teff in (temperature_slice.min(), temperature_slice.max())
                    or logg in (gravity_slice.min(), gravity_slice.max())
                    or abs(rv) == RV_GRID[-1])
        return GridFit(teff, logg, self.vsini[index], rv, loss / (len(target) - 4), boundary)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, required=True,
                        help="CSV columns teff_K, logg, file, medium, source. File is relative to the CSV.")
    parser.add_argument("--output", type=Path, required=True, help="Output .npz file.")
    parser.add_argument("--resolution", type=float, default=1800)
    parser.add_argument("--rotation", type=float, nargs="+", default=[0, 100, 200, 350])
    args = parser.parse_args()
    if args.output.suffix != ".npz" or args.output.exists():
        parser.error("Choose a new .npz output file.")
    grid = compile_grid(args.manifest, args.resolution, args.rotation)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    grid.save(args.output)
    print(f"Compiled {len(grid.templates)} optical templates to {args.output}")


if __name__ == "__main__":
    main()
