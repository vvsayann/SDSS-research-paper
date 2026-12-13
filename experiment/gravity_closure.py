"""Replay matched interior injections through cumulative observing stages."""

import argparse
from copy import copy
from dataclasses import asdict, replace
from pathlib import Path
from unittest.mock import patch

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from gravity_ablation import TOLERANCE_DEX
from gravity_injection_recovery import NOISE_DONORS, injected_spectra
from low_gravity_screen import HE_I, HE_II
from spectral_domain import BALMER_BLUE
from spectrum_reader import SpectrumReader
from tlusty_grid import OpticalGrid
from train_b_stars import PROJECT_ROOT, Slam, normalize_spectrum


OUT = PROJECT_ROOT / "validation"
CACHE = PROJECT_ROOT / "data/LAMOST_cache"
FLAGS = {"best physical fit lies on the grid boundary": "boundary",
         "low-gravity line profiles disagree with the physical fit": "screen"}


def stages(wave, clean, release, index, donor, noisy, ivar):
    rest = donor.rest_wavelength()
    usable = ivar > 0
    filled = np.interp(rest, rest[usable], ivar[usable])
    weight = np.interp(wave, rest, filled)
    for name, grid in (("clean", clean), ("broadened", release)):
        yield name, grid, np.interp(wave, grid.wave, grid.templates[index]), weight
    signal = np.interp(rest, release.wave, release.templates[index])
    yield "sampled", release, np.interp(wave, rest, signal), weight
    unmasked = replace(donor, flux=signal, inverse_variance=filled, or_mask=np.zeros_like(ivar))
    yield "normalized", release, *normalize_spectrum(unmasked, wave)
    masked = replace(donor, flux=signal, inverse_variance=ivar)
    yield "masked", release, *normalize_spectrum(masked, wave)
    yield "noisy", release, *normalize_spectrum(replace(masked, flux=noisy), wave)


def replay(wave, clean, release, targets=None):
    saved = pd.read_csv(OUT / "gravity_injection_per_trial.csv")
    nodes = {(t, g, v): i for i, (t, g, v) in enumerate(zip(release.teff, release.logg, release.vsini))}
    for level, obsid in NOISE_DONORS.items():
        donor = SpectrumReader.read(CACHE / f"lamost-{obsid}.fits")
        rows = saved[(saved.synthetic_grid == "gfTLUSTYALL") & (saved.noise_profile == level)]
        draws = injected_spectra(release, donor, 2, historical=True)
        for (truth, noisy, ivar), row in zip(draws, rows.itertuples(), strict=True):
            if truth["subset"] != "grid" or truth["node_boundary"] or row.status not in FLAGS:
                continue
            if targets is not None and row.Index not in targets:
                continue
            if any(getattr(row, k) != v for k, v in truth.items()):
                raise ValueError("Saved trial order differs from replay.")
            index = nodes[row.true_teff_K, row.true_logg, row.vsini_kms]
            truth["true_vsini_kms"] = truth.pop("vsini_kms")
            for stage, grid, flux, weight in stages(wave, clean, release, index, donor, noisy, ivar):
                try:
                    fit = grid.fit(wave, flux, weight)
                except ValueError as error:
                    if stage == "noisy" or "He I is too weak" not in str(error):
                        raise
                    yield dict(trial=row.Index, flag=FLAGS[row.status], **truth, stage=stage,
                               unavailable=str(error), failed=True), grid, flux, weight
                    continue
                delta = fit.logg - row.true_logg
                result = dict(trial=row.Index, flag=FLAGS[row.status], **truth, stage=stage,
                              **asdict(fit), delta_logg=delta, delta_teff_K=fit.teff_K-row.true_teff_K,
                              failed=fit.at_boundary or abs(delta) > TOLERANCE_DEX + 1e-12)
                if stage == "noisy" and (fit.at_boundary != (result["flag"] == "boundary")
                                         or (result["flag"] == "screen" and fit.logg < 3.25)):
                    raise ValueError("Replay disagrees with original flag.")
                yield result, grid, flux, weight


def profile_surface(row, grid, wave, flux, weight):
    """Evaluate each pass separately, retaining the production continuum and RV search."""
    distance = abs(wave[:, None] - BALMER_BLUE)
    wings = ((distance >= 8) & (distance <= 45)).any(axis=1) & (weight > 0)
    dof = wings.sum() - 4
    depths, variances, models = [], [], []
    for centers in (HE_I[[2, 4]], HE_II[[1, 3]]):
        mask = (abs(wave[:, None] - centers) <= 5).any(axis=1) & (weight > 0)
        depths.append((1 - flux[mask]).mean())
        variances.append((1 / weight[mask]).sum() / mask.sum()**2)
        models.append(np.array([(1 - np.interp(wave[mask], grid.wave, f)).mean() for f in grid.templates]))
    ratio = np.divide(models[1], models[0], out=np.full_like(models[0], np.nan), where=models[0] > 0)
    scores = (depths[1] - ratio * depths[0])**2 / (variances[1] + ratio**2 * variances[0])
    for t, g in np.unique(np.c_[grid.teff, grid.logg], axis=0):
        use = (grid.teff == t) & (grid.logg == g)
        node = copy(grid)
        for field in ("templates", "teff", "logg", "vsini"):
            setattr(node, field, getattr(grid, field)[use])
        # Condition on this node, including temperatures excluded by the helium pass.
        with patch("tlusty_grid.helium_temperature", return_value=t):
            fit = node.fit(wave, flux, weight)
        valid = scores[use & np.isfinite(scores)]
        yield dict(trial=row["trial"], stage=row["stage"], teff_K=t, logg=g,
                   helium_chi2=valid.min() if len(valid) else np.nan,
                   wing_chi2=fit.reduced_chi2*dof, dof=dof, vsini_kms=fit.vsini_kms,
                   rv_kms=fit.residual_rv_kms)


def plot_surfaces(surfaces, stages_table):
    trials = surfaces.trial.unique()
    fig, axes = plt.subplots(len(trials), 2, figsize=(11, 2.8*len(trials)), squeeze=False,
                             layout="constrained")
    for panels, trial in zip(axes, trials, strict=True):
        result = stages_table[(stages_table.trial == trial) & (stages_table.stage == "noisy")].iloc[0]
        points = surfaces[(surfaces.trial == trial) & (surfaces.stage == "noisy")]
        for ax, field in zip(panels, ["helium_chi2", "wing_chi2"], strict=True):
            delta = points[field] - points[field].min()
            color = ax.scatter(points.teff_K/1000, points.logg, c=np.log10(1+delta),
                               marker="s", s=35, cmap="viridis_r")
            ax.scatter(result.true_teff_K/1000, result.true_logg, marker="o", s=115,
                       facecolor="none", edgecolor="#d62728", linewidth=2, label="Injected")
            ax.scatter(result.teff_K/1000, result.logg, marker="x", s=82,
                       color="#008bc4", linewidth=2, label="Recovered")
            ax.axvline(result.teff_K/1000, color="#008bc4", lw=0.9, ls="--")
            ax.set(xlabel="Temperature (kK)", ylabel="log g", title=f"Trial {trial}   ·   " +
                   ("Helium ratio" if field == "helium_chi2" else "Balmer wings"))
            fig.colorbar(color, ax=ax, label="log₁₀(1 + Δχ²)")
    axes[0, 0].legend(loc="lower right", fontsize=8)
    fig.suptitle("Noisy spectra   /   Dashed lines mark the helium-selected temperature", fontsize=14)
    fig.savefig(OUT / "gravity_closure_surfaces.png", dpi=170)
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--grid", type=Path, required=True)
    parser.add_argument("--clean", type=Path, default=CACHE / "closure-unbroadened.npz")
    parser.add_argument("--surfaces", type=int, nargs="+", help="Saved trial indices for profile diagnostics")
    args = parser.parse_args()
    release = OpticalGrid.load(args.grid)
    clean = OpticalGrid.load(args.clean)
    clean.fit_options = release.fit_options
    for axis in ("wave", "teff", "logg", "vsini"):
        np.testing.assert_array_equal(getattr(clean, axis), getattr(release, axis))
    wave = Slam.load_dump(PROJECT_ROOT / "ob_star_slam.joblib").wave
    if args.surfaces:
        surfaces = []
        for row, grid, flux, weight in replay(wave, clean, release, args.surfaces):
            surface = pd.DataFrame(profile_surface(row, grid, wave, flux, weight))
            if "teff_K" in row:
                assert surface.loc[surface.helium_chi2.idxmin(), "teff_K"] == row["teff_K"]
                strip = surface[surface.teff_K == row["teff_K"]]
                best = strip.loc[strip.wing_chi2.idxmin()]
                assert best.logg == row["logg"] and np.isclose(best.wing_chi2/best.dof, row["reduced_chi2"])
            surfaces.append(surface)
        table = pd.concat(surfaces, ignore_index=True)
        table.to_csv(OUT / "gravity_closure_surfaces.csv", index=False)
        plot_surfaces(table, pd.read_csv(OUT / "gravity_closure_stages.csv"))
        return
    results = pd.DataFrame(row for row, *_ in replay(wave, clean, release))
    results.to_csv(OUT / "gravity_closure_stages.csv", index=False)
    print(results.groupby(["flag", "stage"], sort=False).failed.agg(["size", "sum"]))


if __name__ == "__main__":
    main()
