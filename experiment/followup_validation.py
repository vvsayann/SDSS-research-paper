"""Validate against an independent reference table or repeated LAMOST visits."""

import argparse
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.request import urlopen

import numpy as np
import pandas as pd
from astropy.coordinates import SkyCoord

from slam.slam import Slam
from spectral_domain import MIN_LOGG, MIN_SNRG, TEMPERATURE_GAP_K, SpectralDomain, snrg_value
from spectrum_reader import SpectrumReader
from train_b_stars import LABELS, PROJECT_ROOT, fit_labels, normalize_spectrum


LAMOST_DR7 = "https://dr7.lamost.org/v1.3/spectrum/fits"
MATCH_ARCSEC = 2


def sky(ra, dec):
    return SkyCoord(np.asarray(ra, float), np.asarray(dec, float), unit="deg")


def load_training(model_path, training_catalog):
    catalog = pd.read_csv(training_catalog, dtype={"gaia_source_id": str})
    model = Slam.load_dump(model_path)
    return catalog, model


def index_local_cache(cache):
    """Find manually downloaded files by their FITS ObsID, independent of archive names."""
    from astropy.io import fits

    index = {}
    for path in sorted(cache.rglob("*")):
        if path.is_file() and path.name.lower().endswith((".fit", ".fits", ".fit.gz", ".fits.gz")):
            try:
                obsid = int(fits.getval(path, "OBSID"))
            except (OSError, ValueError, TypeError, KeyError):
                continue
            index.setdefault(obsid, path)
    return index


def load_spectrum(row, cache, download, cached_by_obsid=None):
    obsid = int(row.obsid)
    path = cache / f"lamost-{obsid}.fits.gz"
    if (cache / f"lamost-{obsid}.fits").is_file():
        path = cache / f"lamost-{obsid}.fits"
    if "filename" in row and pd.notna(row.filename):
        local = cache / Path(row.filename).name
        if local.is_file():
            path = local
    if not path.is_file() and cached_by_obsid is not None:
        path = cached_by_obsid.get(obsid, path)
    if path.is_file():
        spectrum = SpectrumReader.read(path)
        if int(spectrum.header["OBSID"]) != obsid:
            raise ValueError(f"ObsID mismatch in {path}")
        return spectrum
    if not download:
        raise FileNotFoundError(f"FITS unavailable for ObsID {obsid}")

    # DR7 responses can contain either gzip-compressed or plain FITS.
    with urlopen(f"{LAMOST_DR7}/{obsid}", timeout=20) as response:
        payload = response.read()
    if not payload.startswith((b"SIMPLE", b"\x1f\x8b")):
        raise ValueError(f"DR7 response for ObsID {obsid} did not contain a FITS file")
    if payload.startswith(b"SIMPLE"):
        path = cache / f"lamost-{obsid}.fits"
    cache.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=cache) as staging:
        part = Path(staging) / path.name
        part.write_bytes(payload)
        spectrum = SpectrumReader.read(part)
        if int(spectrum.header["OBSID"]) != obsid:
            raise ValueError(f"DR7 returned a different ObsID for {obsid}")
        part.replace(path)
    return SpectrumReader.read(path)


def estimate(model, spectra):
    flux, ivar = zip(*(normalize_spectrum(spec, model.wave) for spec in spectra))
    with redirect_stdout(StringIO()):
        estimates = fit_labels(model, np.stack(flux), np.stack(ivar))
    # The audit deliberately retains raw labels even for rejected inputs.
    gate = SpectralDomain(model)
    usable = [
        gate.assess(f, w, snrg_value(spec.header)).status == "in domain"
        for spec, f, w in zip(spectra, flux, ivar, strict=True)
    ]
    return estimates, usable


def benchmark_regions(rows, model):
    """Report temperature regions plus an independent low-gravity slice."""
    lo, hi = TEMPERATURE_GAP_K
    t_min, g_min = model.tr_labels.min(axis=0)
    t_max, g_max = model.tr_labels.max(axis=0)
    teff, logg = rows.teff_K, rows.logg
    result = []
    for name, selection in {
        "all": np.ones(len(rows), dtype=bool),
        "cooler than training": teff < t_min,
        "cool side in range": teff.between(t_min, lo),
        "temperature gap": (teff > lo) & (teff < hi),
        "hot side in range": teff.between(hi, t_max),
        "hotter than training": teff > t_max,
        "log g below 3.25": logg < MIN_LOGG,
        "log g outside training range": (logg < g_min) | (logg > g_max),
    }.items():
        selected = rows[selection]
        measured = selected.dropna(subset=["raw_teff_K", "raw_logg"])
        error = measured[["raw_teff_K", "raw_logg"]].to_numpy() - measured[LABELS].to_numpy()
        bias = error.mean(axis=0) if len(error) else (np.nan, np.nan)
        mae = np.abs(error).mean(axis=0) if len(error) else (np.nan, np.nan)
        accepted = int(measured.reliable.eq(True).sum())
        result.append((name, len(selected), len(measured), accepted, *bias, *mae))
    return pd.DataFrame(result, columns=[
        "region", "n_requested", "n_fitted", "n_reliable",
        "teff_bias_K", "logg_bias", "teff_mae_K", "logg_mae",
    ])


def independent_benchmark(args, catalog, model):
    rows = pd.read_csv(args.reference, dtype={"gaia_source_id": str})
    if rows.empty or rows.obsid.duplicated().any() or rows.reference_id.duplicated().any():
        raise ValueError("Expected a nonempty reference table with one visit per reference star.")
    if rows[["reference_id", "source", *LABELS, "ra_deg", "dec_deg"]].isna().any().any():
        raise ValueError("Every reference row needs independent published labels and coordinates.")
    coordinates = sky(rows.ra_deg, rows.dec_deg)
    duplicate_position = False
    if len(rows) > 1:
        _, second_neighbor, _ = coordinates.match_to_catalog_sky(coordinates, nthneighbor=2)
        duplicate_position = (second_neighbor.arcsec <= MATCH_ARCSEC).any()
    _, training_sep, _ = coordinates.match_to_catalog_sky(sky(catalog.ra_deg, catalog.dec_deg))
    if duplicate_position or rows.gaia_source_id.dropna().duplicated().any():
        raise ValueError("The reference list contains more than one row for the same star.")
    if (rows.obsid.isin(catalog.obsid).any() or (training_sep.arcsec <= MATCH_ARCSEC).any()
            or rows.gaia_source_id.isin(catalog.gaia_source_id.dropna()).any()):
        raise ValueError("The reference list overlaps the training input catalog.")
    rows = rows.assign(raw_teff_K=np.nan, raw_logg=np.nan, reliable=pd.NA, status="unavailable")
    indices, spectra = [], []
    cached_by_obsid = index_local_cache(args.cache)
    for index, row in rows.iterrows():
        try:
            spec = load_spectrum(row, args.cache, args.download, cached_by_obsid)
            position = sky(spec.header["RA"], spec.header["DEC"])
            if coordinates[index].separation(position).arcsec > MATCH_ARCSEC:
                raise ValueError("FITS target fails coordinate match")
            normalize_spectrum(spec, model.wave)
        except (OSError, KeyError, ValueError) as error:
            rows.at[index, "status"] = str(error)
            continue
        indices.append(index)
        spectra.append(spec)
    if indices:
        labels, usable = estimate(model, spectra)
        rows.loc[indices, ["raw_teff_K", "raw_logg"]] = labels
        rows.loc[indices, "reliable"] = usable
        rows.loc[indices, "status"] = "fitted"
    args.output.mkdir(parents=True, exist_ok=True)
    rows.to_csv(args.output / "independent_benchmark.csv", index=False)
    benchmark_regions(rows, model).to_csv(args.output / "independent_regions.csv", index=False)
    print(f"Fitted {len(indices)} of {len(rows)} reference stars.")


def repeat_candidates(liu_path, catalog, size):
    # Field positions follow Liu et al. (2024), Table 2's machine-readable schema.
    visits = pd.read_fwf(
        liu_path, colspecs=[(0, 9), (10, 29), (30, 36), (80, 92), (93, 112)],
        names=["obsid", "designation", "catalog_snrg", "group", "gaia_source_id"],
        dtype=str,
    )
    visits = visits[visits.obsid.str.fullmatch(r"\d+", na=False)
                    & visits.group.isin(MIN_SNRG) & visits.gaia_source_id.notna()].copy()
    visits["obsid"] = visits.obsid.astype(int)
    visits["catalog_snrg"] = pd.to_numeric(visits.catalog_snrg)
    visits = visits[~visits.gaia_source_id.isin(catalog.gaia_source_id.dropna())
                    & ~visits.obsid.isin(catalog.obsid)
                    & (visits.catalog_snrg >= visits.group.map(MIN_SNRG))]
    visits = visits.sort_values("catalog_snrg", ascending=False)
    pools = {}
    inconsistent = visits.groupby("gaia_source_id").group.nunique()
    for group in MIN_SNRG:
        sample = visits[visits.group.eq(group)].copy()
        sample = sample[sample.gaia_source_id.map(inconsistent).eq(1)]
        # Different plan prefixes are a catalog preselection. FITS MJD
        # determines whether the spectra were actually taken on different nights.
        per_plan = sample.assign(plan=sample.obsid // 100000).drop_duplicates(
            ["gaia_source_id", "plan"]
        )
        per_star = per_plan.groupby("gaia_source_id").head(3)
        score = per_star.groupby("gaia_source_id").catalog_snrg.agg(["min", "size"])
        eligible = score[score["size"] >= 2].sort_values("min", kind="stable")
        pools[group] = per_star, eligible
    counts = {group: len(pool[1]) for group, pool in pools.items()}
    o_size = min(counts["O"], max(size // 2, size - counts["B"]))
    b_size = min(counts["B"], size - o_size)
    selected = []
    for group, group_size in (("B", b_size), ("O", o_size)):
        per_star, eligible = pools[group]
        positions = np.linspace(0, len(eligible) - 1, min(group_size, len(eligible)), dtype=int)
        selected.append(per_star[per_star.gaia_source_id.isin(eligible.index[positions])])
    print(f"Eligible unseen targets with multiple plans: {counts['B']} B and {counts['O']} O.")
    return pd.concat(selected, ignore_index=True).drop(columns="plan")


def repeat_precision(args, catalog, model):
    visit_columns = ["obsid", "designation", "catalog_snrg", "group", "gaia_source_id"]
    if args.repeat_list:
        rows = pd.read_csv(args.repeat_list, usecols=[*visit_columns, "control"],
                           dtype={"gaia_source_id": str})
        controls = rows.control.eq(True)
        if rows.obsid.duplicated().any() or rows["control"].isna().any():
            raise ValueError("The repeat list needs one row per visit and a control flag.")
        unseen = rows[~controls]
        if unseen.obsid.isin(catalog.obsid).any() or unseen.gaia_source_id.isin(catalog.gaia_source_id).any():
            raise ValueError("A non-control repeat visit overlaps the training catalog.")
    else:
        rows = repeat_candidates(args.liu, catalog, args.stars).assign(control=False)
    rows = rows.assign(mjd=np.nan, snrg=np.nan,
                       fits_designation=pd.NA, status="unavailable")
    if args.controls:
        controls = pd.read_csv(args.controls).rename(columns={"pair": "gaia_source_id"})
        rows = pd.concat([rows, controls.assign(control=True)], ignore_index=True)
    cached_manifest = args.cache / "manifest.csv"
    if cached_manifest.is_file():
        filenames = pd.read_csv(cached_manifest).drop_duplicates("obsid").set_index("obsid").filename
        rows["filename"] = rows.get("filename", rows.obsid.map(filenames)).fillna(rows.obsid.map(filenames))
    indices, spectra = [], []
    cached_by_obsid = index_local_cache(args.cache)
    for index, row in rows.iterrows():
        try:
            spec = load_spectrum(row, args.cache, args.download, cached_by_obsid)
            if pd.notna(row.designation) and spec.header["DESIG"].removeprefix("LAMOST ") != row.designation:
                raise ValueError("FITS designation differs from Liu Table 2")
            normalize_spectrum(spec, model.wave)
        except (OSError, KeyError, ValueError) as error:
            rows.at[index, "status"] = str(error)
            continue
        rows.at[index, "mjd"] = spec.header["MJD"]
        rows.at[index, "filename"] = spec.path.name
        rows.at[index, "fits_designation"] = spec.header["DESIG"]
        rows.at[index, "snrg"] = spec.header["SNRG"]
        indices.append(index)
        spectra.append(spec)
    rows = rows.assign(raw_teff_K=np.nan, raw_logg=np.nan, reliable=pd.NA)
    if indices:
        labels, reliable = estimate(model, spectra)
        rows.loc[indices, ["raw_teff_K", "raw_logg"]] = labels
        rows.loc[indices, "reliable"] = reliable
        rows.loc[indices, "status"] = "fitted"

    precision = []
    for policy, valid in (("all finite fits", rows.raw_teff_K.notna() & rows.raw_logg.notna()),
                          ("passed gate", rows.reliable.eq(True))):
        nightly = rows[valid].sort_values("snrg", ascending=False).drop_duplicates(
            ["gaia_source_id", "mjd"]
        )
        for subset, visits in nightly.groupby("control"):
            groups = visits.groupby("gaia_source_id")
            same_star = groups.fits_designation.nunique().le(1)
            n = groups.size()
            keep = n.index[(n >= 2) & same_star]
            visits = visits[visits.gaia_source_id.isin(keep)]
            if visits.empty:
                continue
            values = ["raw_teff_K", "raw_logg"]
            residual = visits[values] - visits.groupby("gaia_source_id")[values].transform("mean")
            rms = np.sqrt((residual**2).sum() / (len(visits) - len(keep)))
            precision.append((policy, subset, len(keep), len(visits), *rms))
    summary = pd.DataFrame(precision, columns=[
        "gate_policy", "training_control", "n_stars", "n_nights",
        "teff_repeat_sigma_K", "logg_repeat_sigma",
    ])
    args.output.mkdir(parents=True, exist_ok=True)
    rows.to_csv(args.output / "repeat_campaign.csv", index=False)
    summary.to_csv(args.output / "repeat_campaign_precision.csv", index=False)
    print(f"Fitted {len(indices)} of {len(rows)} requested visits.\n{summary.to_string(index=False)}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", type=Path, default=PROJECT_ROOT / "ob_star_slam.joblib")
    parser.add_argument("--training-catalog", type=Path,
                        default=PROJECT_ROOT / "data" / "OB_Spectra" / "fits_parameters_only.csv")
    parser.add_argument("--cache", type=Path, required=True)
    parser.add_argument("--download", action="store_true", help="Fetch missing DR7 FITS by ObsID.")
    parser.add_argument("--output", type=Path, default=PROJECT_ROOT / "validation")
    study = parser.add_mutually_exclusive_group(required=True)
    study.add_argument("--reference", type=Path,
                        help="CSV with obsid, reference_id, source, gaia_source_id, ra_deg, dec_deg, "
                             "teff_K, logg and optional local filename.")
    study.add_argument("--liu", type=Path, help="Liu (2024) Table 2 MRT file for repeat selection.")
    study.add_argument("--repeat-list", type=Path, help="Rerun a saved repeat_campaign.csv visit list.")
    parser.add_argument("--controls", type=Path, help="Existing CSV of control pairs, used with --liu.")
    parser.add_argument("--stars", type=int, default=40, help="Number of unseen repeat targets.")
    args = parser.parse_args()
    if args.stars < 1:
        parser.error("--stars must be positive.")
    if args.controls and not args.liu:
        parser.error("--controls requires --liu.")
    catalog, model = load_training(args.model, args.training_catalog)
    if args.reference:
        independent_benchmark(args, catalog, model)
    else:
        repeat_precision(args, catalog, model)


if __name__ == "__main__":
    main()
