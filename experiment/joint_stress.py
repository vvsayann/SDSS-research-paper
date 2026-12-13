"""Score the frozen joint estimator on the complete sweeps and paired stress spectra."""

import argparse
from dataclasses import replace
import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd

from gravity_comparison import CACHE, OUT, losses, local_profiles
from gravity_injection_recovery import NOISE_DONORS, injected_spectra, TOLERANCE_DEX
from low_gravity_screen import HE_I, HE_II
from spectral_domain import BALMER_BLUE, MIN_SNRG, SPLIT_TEMPERATURE_K
from spectrum_reader import C_KMS, SpectrumReader
from synthesize_joint_stress import NODES
from tlusty_grid import GRID_WAVE, GridFit, OpticalGrid, RV_GRID, instrument_profiles, vacuum_wavelength
from train_b_stars import (JOINT_OPTIONS, JOINT_WAVE, JOINT_CHI2_LIMIT, joint_flag,
                           matched_templates, normalize_spectrum)


def stress_profiles(grid):
    for t, g in NODES:
        for group, factor in [("solar", 1), ("He", 0.5), ("He", 2), ("metals", 0.5), ("metals", 2)]:
            path = CACHE / "joint-stress" / f"{t}_{g}_{group}_{factor}.spec"
            wave, flux = np.loadtxt(path, unpack=True)
            rotations = [100, 50, 150, 275, 425] if group == "solar" else [100, 275]
            profiles = instrument_profiles(vacuum_wavelength(wave), flux, 1800, rotations)
            for v, profile in zip(rotations, profiles, strict=True):
                if group == "solar" and v == 100:
                    node = (grid.teff == t) & (grid.logg == g/100) & (grid.vsini == v)
                    np.testing.assert_allclose(profile, grid.templates[node][0], atol=1e-10)
                    tests = [("control", 0, 0)]
                    tests += [("RV", rv, 0) for rv in (-225, -162.5, -87.5, 87.5, 162.5, 225)]
                    tests += [("continuum", 0, amplitude) for amplitude in (-0.05, -0.02, 0.02, 0.05)]
                elif group == "solar":
                    tests = [("rotation", 0, 0)]
                elif v == 100:
                    tests = [(group, 0, 0)]
                else:
                    tests = [("combined", -87.5, -0.02), ("combined", 87.5, 0.02)]
                for scenario, rv, amplitude in tests:
                    yield dict(subset=scenario, true_teff_K=t, true_logg=g/100, vsini_kms=v,
                               true_rv=rv, continuum=amplitude, element=group, factor=factor,
                               synthetic_grid="SYNSPEC"), profile


def observations(donor, sources, profiles):
    for label, source in sources.items():
        for historical in (True, False):
            for record, flux, ivar in injected_spectra(source, donor, 2, historical=historical):
                record.update(synthetic_grid=label, true_rv=0, continuum=0, element="solar", factor=1)
                yield record, replace(donor, flux=flux, inverse_variance=ivar)
    rest = donor.rest_wavelength()
    sigma = np.sqrt(np.divide(1, ivar, out=np.zeros_like(ivar), where=ivar > 0))
    for record, profile in profiles:
        beta = record["true_rv"] / C_KMS
        signal = np.interp(rest / np.sqrt((1+beta)/(1-beta)), GRID_WAVE, profile)
        distortion = 1 + record["continuum"] * np.sin(2*np.pi*(rest-4000)/160)
        # Pair the noise at fixed atmosphere, visit and draw across every perturbation.
        seed = [5713, int(donor.header["OBSID"]), record["true_teff_K"], int(record["true_logg"]*100)]
        rng = np.random.default_rng(seed)
        for draw in (1, 2):
            flux = signal * distortion + sigma * rng.normal(size=len(rest))
            yield dict(record, donor_obsid=seed[1], snrg=donor.header["SNRG"], noise_draw=draw), replace(
                donor, flux=flux, inverse_variance=ivar)


def evaluate(grid, sources, profiles, obsid):
    donor = SpectrumReader.read(CACHE / f"lamost-{obsid}.fits")
    records, fluxes, weights = [], [], []
    for record, spectrum in observations(donor, sources, profiles):
        flux, weight = normalize_spectrum(spectrum, JOINT_WAVE)
        records.append(record)
        fluxes.append(flux)
        weights.append(weight)
    weights = np.stack(weights)
    good = weights[0] > 0
    assert np.all((weights > 0) == good)
    adjusted = weights.copy()
    normalized = local_profiles(JOINT_WAVE, np.stack(fluxes), good, adjusted)
    balmer = (abs(JOINT_WAVE[:, None] - BALMER_BLUE) <= 45).any(axis=1)
    helium = (abs(JOINT_WAVE[:, None] - np.r_[HE_I, HE_II]) <= 9).any(axis=1)
    use = good & (balmer | helium)
    visit = grid.for_visit(JOINT_WAVE, lambda rv: matched_templates(grid, spectrum, JOINT_WAVE, rv))
    best = np.full(len(records), np.inf)
    node = np.zeros(len(records), dtype=int)
    velocity = np.zeros(len(records))
    for rv in RV_GRID:
        bank = visit.profiles(JOINT_WAVE, np.ones_like(good), rv, np.arange(len(grid.teff)))
        scores = losses(normalized, adjusted, local_profiles(JOINT_WAVE, bank, good), use)
        idx = scores.argmin(axis=1)
        chi = scores[np.arange(len(records)), idx] / (use.sum()-4)
        update = chi < best
        best[update], node[update], velocity[update] = chi[update], idx[update], rv
    for i, row in enumerate(records):
        t, g = grid.teff[node[i]], grid.logg[node[i]]
        ts, gs = grid.teff[grid.logg == g], grid.logg[grid.teff == t]
        edge = t in (ts.min(), ts.max()) or g in (gs.min(), gs.max())
        fit = GridFit(t, g, grid.vsini[node[i]], velocity[i], best[i], edge or abs(velocity[i]) == RV_GRID[-1])
        if i % 113 == 0 or i == len(records)-1:
            direct = visit.fit(JOINT_WAVE, fluxes[i], weights[i], options=JOINT_OPTIONS)
            assert (t, g, velocity[i], fit.at_boundary) == (direct.teff_K, direct.logg, direct.residual_rv_kms, direct.at_boundary)
            np.testing.assert_allclose(best[i], direct.reduced_chi2, atol=1e-7)
        row.update(teff_K=t, logg=g, fitted_vsini=fit.vsini_kms, rv=velocity[i], reduced_chi2=best[i],
                   atmosphere_edge=edge, flag=joint_flag(fit, row["snrg"]), delta_logg=g-row["true_logg"],
                   delta_teff_K=t-row["true_teff_K"])
    print(f"Scored {len(records)} trials for donor {obsid}", flush=True)
    return pd.DataFrame(records)


def summarize(data):
    data["within"] = data.delta_logg.abs() <= TOLERANCE_DEX + 1e-12
    data["accepted"] = data.flag.eq("accepted")
    data["false_pass"] = data.accepted & ~data.within
    data["rejected_within"] = ~data.accepted & data.within
    data["accepted_abs_logg"] = data.delta_logg.abs().where(data.accepted)
    data["accepted_abs_teff_K"] = data.delta_teff_K.abs().where(data.accepted)
    groups = data.groupby("subset", sort=False)
    table = groups.agg(trials=("flag", "size"), returned=("accepted", "sum"), coverage=("accepted", "mean"),
                       false_passes=("false_pass", "sum"), false_pass_rate=("false_pass", "mean"),
                       rejected_within=("rejected_within", "sum"), mae_dex=("accepted_abs_logg", "mean"),
                       mae_K=("accepted_abs_teff_K", "mean"))
    table["rejected"] = table.trials - table.returned
    table["misses_per_return"] = table.false_passes / table.returned
    flags = data[~data.accepted].groupby(["subset", "flag"]).within.agg(["size", "sum"])
    flags.columns = ["rejected", "within_0.30"]
    data.to_csv(OUT / "joint_trials.csv", index=False)
    flags.to_csv(OUT / "joint_flags.csv")
    table.to_csv(OUT / "joint_summary.csv")
    print(table.to_string(), flags.to_string(), sep="\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--grid", type=Path, required=True)
    parser.add_argument("--alternate-grid", type=Path, required=True)
    args = parser.parse_args()
    frozen = json.loads((OUT / "joint_freeze.json").read_text())
    assert hashlib.sha256(args.grid.read_bytes()).hexdigest() == frozen["grid_sha256"]
    assert frozen["snrg_min"] == MIN_SNRG and frozen["temperature_split_K"] == SPLIT_TEMPERATURE_K
    assert frozen["max_reduced_chi2"] == JOINT_CHI2_LIMIT and frozen["tolerance_dex"] == TOLERANCE_DEX
    assert frozen["reject_abs_rv_at_kms"] == RV_GRID[-1]
    grid = OpticalGrid.load(args.grid)
    sources = {"gfTLUSTYALL": grid, "gfATO": OpticalGrid.load(args.alternate_grid)}
    profiles = list(stress_profiles(grid))
    data = pd.concat([evaluate(grid, sources, profiles, obsid) for obsid in NOISE_DONORS.values()])
    summarize(data)


if __name__ == "__main__":
    main()
