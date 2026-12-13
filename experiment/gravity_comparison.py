"""Paired physical fits on every synthetic injection, with fixed release cuts."""

import argparse
from dataclasses import replace
from pathlib import Path

import numpy as np
import pandas as pd

from gravity_ablation import TOLERANCE_DEX
from gravity_injection_recovery import NOISE_DONORS, injected_spectra
from low_gravity_screen import HE_I, HE_II
from spectral_domain import BALMER_BLUE, MIN_LOGG, SpectralDomain
from spectrum_reader import SpectrumReader
from tlusty_grid import RV_GRID, OpticalGrid, continuum_scale, helium_temperature, helium_scores, FitOptions
from train_b_stars import PROJECT_ROOT, Slam, matched_templates, normalize_spectrum


OUT = PROJECT_ROOT / "validation"
CACHE = PROJECT_ROOT / "data/LAMOST_cache"


def dataset(model, sources, donor, level):
    records, fluxes, weights = [], [], []
    for label, source in sources.items():
        for historical in (True, False):
            for row, flux, ivar in injected_spectra(source, donor, 2, historical=historical):
                spectrum = replace(donor, flux=flux, inverse_variance=ivar)
                normalized, weight = normalize_spectrum(spectrum, model.wave)
                records.append(dict(row, synthetic_grid=label, noise_profile=level))
                fluxes.append(normalized)
                weights.append(weight)
    weights = np.stack(weights)
    assert np.all((weights > 0) == (weights[0] > 0))
    return pd.DataFrame(records), np.stack(fluxes), weights, spectrum


def local_profiles(wave, spectra, good, weights=None):
    values = spectra.copy()
    for center in BALMER_BLUE[:2]:
        distance = wave - center
        blue = good & (distance >= -78) & (distance <= -52)
        red = good & (distance >= 52) & (distance <= 78)
        line = abs(distance) <= 45
        fraction = (wave[line] - np.median(wave[blue])) / (np.median(wave[red])-np.median(wave[blue]))
        scale = continuum_scale(spectra, blue, red, fraction)
        values[:, line] /= scale
        if weights is not None:
            weights[:, line] *= scale**2
    return values


def losses(flux, ivar, templates, pixels):
    # Expand sum(w * (f - t)^2) so all trials share one matrix product per term.
    f, w, t = flux[:, pixels] - 1, ivar[:, pixels], templates[:, pixels] - 1
    return (w*f**2).sum(axis=1)[:, None] + w @ (t**2).T - 2*(w*f) @ t.T


def batch(grid, wave, flux, weights, bank):
    good = weights[0] > 0
    distance = abs(wave[:, None] - BALMER_BLUE)
    wings = good & ((distance >= 8) & (distance <= 45)).any(axis=1)
    helium = good & (abs(wave[:, None] - np.r_[HE_I, HE_II]) <= 9).any(axis=1)
    joint = good & ((distance <= 45).any(axis=1) | helium)
    adjusted = weights.copy()
    normalized = local_profiles(wave, flux, good, adjusted)
    zero = bank[np.searchsorted(RV_GRID, 0)]
    temperatures = np.array([helium_temperature(wave, zero, grid.teff, f, w)
                             for f, w in zip(flux, weights, strict=True)])
    best = {}
    for k, templates in enumerate(bank):
        local = local_profiles(wave, templates, good)
        for name, values, w, models, pixels in (
                ("screen", flux, weights, templates, wings | helium),
                ("joint", normalized, adjusted, local, joint),
                ("Balmer-only", normalized, adjusted, local, wings)):
            scores = losses(values, w, models, pixels)
            names = (name, "helium-first") if name == "Balmer-only" else (name,)
            for method in names:
                if method == "helium-first":
                    scores[temperatures[:, None] != grid.teff] = np.inf
                idx = scores.argmin(axis=1)
                loss = scores[np.arange(len(idx)), idx] / (pixels.sum()-4)
                if k == 0:
                    best[method] = (loss, idx, np.full(len(idx), RV_GRID[k]))
                else:
                    current, node, rv = best[method]
                    update = loss < current
                    current[update], node[update], rv[update] = loss[update], idx[update], RV_GRID[k]
    return best


def audit_helium(wave, data, grid, flux, weights, bank):
    """Compare the ratio statistic to a two-depth weighted least-squares solution."""
    zero = bank[np.searchsorted(RV_GRID, 0)]
    windows = [(abs(wave[:, None] - lines) <= 5).any(axis=1) & (weights[0] > 0)
               for lines in (HE_I[[2, 4]], HE_II[[1, 3]])]
    model = np.stack([(1-zero[:, mask]).mean(axis=1) for mask in windows])
    valid = model[0] > 0
    indices = np.flatnonzero((data.subset == "grid") & (data.synthetic_grid == "gfTLUSTYALL"))
    values = []
    for i in indices:
        observed = np.array([(1-flux[i, mask]).mean() for mask in windows])
        variance = np.array([(1/weights[i, mask]).sum()/mask.sum()**2 for mask in windows])
        design = model[:, valid] / np.sqrt(variance[:, None])
        y = observed / np.sqrt(variance)
        scale = (y @ design) / (design**2).sum(axis=0)
        independent = ((y[:, None]-design*scale)**2).sum(axis=0)
        actual = helium_scores(wave, zero, flux[i], weights[i])
        np.testing.assert_allclose(actual[valid], independent, rtol=1e-9, atol=1e-9)
        row = data.iloc[i]
        node = np.flatnonzero((grid.teff == row.true_teff_K) & (grid.logg == row.true_logg)
                              & (grid.vsini == row.vsini_kms)).item()
        ratio = model[1, node]/model[0, node]
        z = (observed[1]-ratio*observed[0])/np.sqrt(variance[1]+ratio**2*variance[0])
        np.testing.assert_allclose(z*z, actual[node], atol=1e-9)
        values.append(dict(trial=i, noise_profile=row.noise_profile, z=z, true_node_chi2=actual[node],
                           max_score_error=np.max(abs(actual[valid]-independent))))
    return pd.DataFrame(values)


def compare(model, grid, sources, level, obsid):
    donor = SpectrumReader.read(CACHE / f"lamost-{obsid}.fits")
    data, flux, weights, spectrum = dataset(model, sources, donor, level)
    wave = model.wave
    gate = SpectralDomain(model)
    domain = np.array([gate.assess(f, w, donor.header["SNRG"]).status for f, w in zip(flux, weights)])
    assert set(domain) <= {"in domain", "out of domain"}
    empirical = np.array([grid.low_gravity_screen.matches(wave, f, w) for f, w in zip(flux, weights)])
    edge = []
    for t, g in zip(grid.teff, grid.logg):
        ts, gs = grid.teff[grid.logg == g], grid.logg[grid.teff == t]
        edge.append(t in (ts.min(), ts.max()) or g in (gs.min(), gs.max()))
    results = []
    for matched in (False, True):
        print(level, "matched" if matched else "original", flush=True)
        if matched:
            bank = np.stack([matched_templates(grid, spectrum, wave, rv) for rv in RV_GRID])
        else:
            bank = np.stack([grid.profiles(wave, slice(None), rv, np.arange(len(grid.teff))) for rv in RV_GRID])
        visit = grid.for_visit(wave, lambda rv: bank[np.searchsorted(RV_GRID, rv)]) if matched else grid
        fits = batch(grid, wave, flux, weights, bank)
        low = empirical | (grid.logg[fits["screen"][1]] < MIN_LOGG)
        for method, (chi, node, rv) in fits.items():
            for i in (0, 407, 419, 940, 1871):
                ref = visit.fit(wave, flux[i], weights[i], balmer_only=method == "Balmer-only",
                                balmer_wings_only=method == "screen",
                                options={"screen": FitOptions(), "joint": FitOptions(local_continuum=True)}.get(method))
                assert (ref.teff_K, ref.logg, ref.vsini_kms, ref.residual_rv_kms) == (
                    grid.teff[node[i]], grid.logg[node[i]], grid.vsini[node[i]], rv[i])
                np.testing.assert_allclose(ref.reduced_chi2, chi[i], atol=1e-7)
            if method == "screen":
                continue
            boundary = np.array(edge)[node] | (abs(rv) == RV_GRID[-1])
            gravity = grid.logg[node]
            accepted = ~boundary & (chi <= grid.max_reduced_chi2)
            # Preserve an independent comparison when the joint fit is itself the candidate.
            check = "helium-first" if method == "joint" else "joint"
            _, other, other_rv = fits[check]
            agreement = (~np.array(edge)[other] & (abs(other_rv) < RV_GRID[-1])
                         & (abs(gravity-grid.logg[other]) <= TOLERANCE_DEX))
            passed = accepted & agreement & (~low | (gravity < MIN_LOGG))
            results.append(data.assign(matched=matched, method=method, teff_K=grid.teff[node], logg=gravity,
                                       rv=rv, reduced_chi2=chi, boundary=boundary, residual_pass=accepted,
                                       accepted=passed, fast=(domain == "in domain") & ~low))
        if matched:
            audit = audit_helium(wave, data, grid, flux, weights, bank)
    return pd.concat(results, ignore_index=True), audit


def report(trials):
    original = pd.concat([pd.read_csv(OUT / "gravity_injection_per_trial.csv"),
                          pd.read_csv(OUT / "gravity_off_grid_per_trial.csv").query("policy == 'before'")])
    keys = ["subset", "synthetic_grid", "noise_profile", "true_teff_K", "true_logg", "vsini_kms", "noise_draw"]
    columns = ["status", "flagged", "estimated_teff_K", "estimated_logg"]
    for frame in (original, trials):
        frame[["true_teff_K", "true_logg"]] = frame[["true_teff_K", "true_logg"]].round(9)
    data = trials.merge(original[keys+columns], on=keys, validate="many_to_one")
    assert len(data) == len(original)*6 == len(trials)
    # Reuse identical saved AstroSLAM results only for spectra still assigned to it.
    assert data.loc[data.fast, "status"].eq("AstroSLAM").all()
    data["returned"] = data.fast | data.accepted
    data["routed_teff"] = np.where(data.fast, data.estimated_teff_K, data.teff_K)
    data["routed_logg"] = np.where(data.fast, data.estimated_logg, data.logg)
    baseline = data[(data.method == "helium-first") & ~data.matched]
    assert (baseline.returned == ~baseline.flagged).all()
    np.testing.assert_allclose(baseline.routed_logg.where(baseline.returned), baseline.estimated_logg)
    np.testing.assert_allclose(baseline.routed_teff.where(baseline.returned), baseline.estimated_teff_K)
    summary = []
    for sample in (data, data.assign(synthetic_grid="both")):
        for key, group in sample.groupby(["subset", "synthetic_grid", "method", "matched"]):
            row = dict(zip(["subset", "source", "method", "matched"], key))
            row.update(trials=len(group), boundary=group.boundary.sum(), astroslam=group.fast.sum())
            for name, keep in (("all", group.index), ("residual", group.residual_pass),
                               ("physical", group.accepted), ("routed", group.returned)):
                kept = group.loc[keep]
                t, g = ("routed_teff", "routed_logg") if name == "routed" else ("teff_K", "logg")
                dt = kept[t] - kept.true_teff_K
                dg = kept[g] - kept.true_logg
                misses = (dg.abs() > TOLERANCE_DEX + 1e-12).sum()
                stats = dict(count=len(kept), coverage=len(kept)/len(group), misses=misses,
                             misses_per_trial=misses/len(group), misses_per_return=misses/len(kept) if len(kept) else np.nan,
                             mae_K=dt.abs().mean(), mae_dex=dg.abs().mean(), bias_K=dt.mean(), bias_dex=dg.mean())
                row.update({f"{name}_{metric}": value for metric, value in stats.items()})
            summary.append(row)
    pd.DataFrame(summary).to_csv(OUT / "gravity_comparison_summary.csv", index=False)
    data.loc[~data.returned, ["routed_teff", "routed_logg"]] = np.nan
    data["false_pass"] = (data.routed_logg - data.true_logg).abs() > TOLERANCE_DEX + 1e-12
    data.drop(columns=columns).to_csv(OUT / "gravity_comparison_trials.csv", index=False)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--grid", type=Path, required=True)
    parser.add_argument("--alternate-grid", type=Path, required=True)
    args = parser.parse_args()
    model = Slam.load_dump(PROJECT_ROOT / "ob_star_slam.joblib")
    grid = OpticalGrid.load(args.grid)
    sources = {"gfTLUSTYALL": grid, "gfATO": OpticalGrid.load(args.alternate_grid)}
    runs, audits = zip(*(compare(model, grid, sources, level, obsid) for level, obsid in NOISE_DONORS.items()))
    report(pd.concat(runs, ignore_index=True))
    pd.concat(audits).to_csv(OUT / "gravity_helium_audit.csv", index=False)


if __name__ == "__main__":
    main()
