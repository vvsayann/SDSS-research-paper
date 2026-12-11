"""Build the combined LAMOST O/B sample from Liu Table 2 and Guo Table 1."""
import argparse
import csv
import gzip
import hashlib
import io
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from shutil import copy2
from urllib.request import urlopen

import numpy as np
from astropy.coordinates import SkyCoord
from astropy.io import fits

from train_b_stars import PROJECT_ROOT, read_spectra

LAMOST = "https://dr7.lamost.org/v1.3/spectrum/fits/"
B_DIR = PROJECT_ROOT / "data" / "Spectra"
OB_DIR = PROJECT_ROOT / "data" / "OB_Spectra"


def read_csv(path):
    with path.open(newline="", encoding="utf-8-sig") as handle:
        return list(csv.DictReader(handle))


def guo_labels(path):
    lines = path.read_text(encoding="utf-8").splitlines()
    start = next(i for i, line in enumerate(lines) if line.startswith("ObsID\t"))
    records = [line for line in lines[start + 3:] if line and line[0].isdigit()
               and line.count("\t") == lines[start].count("\t")]
    rows = list(csv.DictReader([lines[start], *records], delimiter="\t"))
    if not rows or any(r["Flag"].strip() != "I" for r in rows):
        raise ValueError("Expected in-range Guo LRS rows")
    return {row["ObsID"]: row for row in rows}


def liu_o_stars(path):
    for line in path.read_text(encoding="utf-8").splitlines():
        if line[:9].strip().isdigit() and line[80:92].strip() == "O":
            yield line[:9].strip(), line[10:29].strip(), float(line[30:36]), line[93:112].strip()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--liu-table", type=Path, required=True)
    parser.add_argument("--local-spectra", type=Path, required=True)
    parser.add_argument("--guo-table", type=Path, default=OB_DIR.parent / "guo_inrange.tsv")
    args = parser.parse_args()

    guo = guo_labels(args.guo_table)
    b_rows = read_csv(B_DIR / "fits_parameters_only.csv")
    b_coords = SkyCoord([float(r["ra_deg"]) for r in b_rows],
                        [float(r["dec_deg"]) for r in b_rows], unit="deg")
    b_gaia = {r["gaia_source_id"] for r in b_rows if r["gaia_source_id"]}
    local = {r["obsid"]: args.local_spectra / r["filename"]
             for r in read_csv(args.local_spectra / "manifest.csv") if r["label"] == "O"}

    candidates = []
    for obsid, designation, snrg, gaia in liu_o_stars(args.liu_table):
        ref = guo.get(obsid)
        if not ref or gaia in b_gaia or snrg < 50 or int(ref["Teff"]) < 27000:
            continue
        coord = SkyCoord(float(ref["RAJ2000"]), float(ref["DEJ2000"]), unit="deg")
        if np.min(coord.separation(b_coords).arcsec) < 2:
            continue
        candidates.append((obsid, designation, snrg, gaia, ref))
    # Prioritize existing spectra, then higher signal-to-noise within each group.
    candidates.sort(key=lambda row: (row[0] in local, row[2]), reverse=True)

    OB_DIR.mkdir(parents=True, exist_ok=True)
    for row in b_rows:
        copy2(B_DIR / row["filename"], OB_DIR / row["filename"])
        row["spectral_group"] = "B"

    def prepare(candidate):
        obsid, designation, snrg, gaia, ref = candidate
        source = local.get(obsid)
        dest = OB_DIR / f"lamost-{obsid}.fits"
        try:
            if source and source.is_file():
                payload = source.read_bytes()
            elif dest.is_file():
                payload = dest.read_bytes()
            else:
                with urlopen(LAMOST + obsid, timeout=20) as response:
                    payload = response.read()
                if payload.startswith(b"\x1f\x8b"):
                    payload = gzip.decompress(payload)
            with fits.open(io.BytesIO(payload)) as hdul:
                hdul.verify("exception")
                if str(hdul[0].header["OBSID"]) != obsid:
                    raise ValueError("FITS observation ID differs from both catalog entries")
            dest.write_bytes(payload)
            read_spectra([dest], np.arange(3900.0, 6801.0, 2.0))
        except Exception as error:
            print(f"Skipped {obsid}: {error}", flush=True)
            return None
        return dict(filename=dest.name, survey="LAMOST", obsid=obsid,
                    observation_key=f"LAMOST:{obsid}", ra_deg=ref["RAJ2000"],
                    dec_deg=ref["DEJ2000"], reference_spectral_type="O",
                    teff_K=ref["Teff"], logg=ref["log(g)"], snrg=snrg,
                    parameter_source="J/ApJS/257/54/table1, Flag=I",
                    parameter_reference="2021ApJS..257...54G",
                    classification_source="2024ApJS..275...24L, Table 2 Manual",
                    star_id=designation, gaia_source_id=gaia, spectral_group="O",
                    sha256=hashlib.sha256(payload).hexdigest(),
                    sample_origin="existing" if source else "additional LAMOST DR7")

    unique = []
    seen_names, seen_gaia = set(), set()
    for candidate in candidates:
        _, name, _, gaia, _ = candidate
        if name in seen_names or (gaia and gaia in seen_gaia):
            continue
        seen_names.add(name)
        if gaia:
            seen_gaia.add(gaia)
        unique.append(candidate)

    with ThreadPoolExecutor(max_workers=8) as pool:
        o_rows = [row for row in pool.map(prepare, unique[:55]) if row]
    if len(o_rows) < 2:
        raise ValueError("Need O stars for both training and held-out evaluation.")
    with (OB_DIR / "fits_parameters_only.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(b_rows[0]))
        writer.writeheader()
        writer.writerows(b_rows + o_rows)
    print(f"Combined {len(b_rows)} B and {len(o_rows)} O spectra in {OB_DIR}")


if __name__ == "__main__":
    main()

