"""Stage available validation spectra and list the remaining archive downloads."""

import argparse
from pathlib import Path
from shutil import copy2
from tempfile import TemporaryDirectory

import pandas as pd

from followup_validation import LAMOST_DR7, index_local_cache
from spectrum_reader import SpectrumReader
from train_b_stars import PROJECT_ROOT


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, action="append", default=[],
                        help="Search an existing directory of verified FITS files.")
    parser.add_argument("--cache", type=Path, default=PROJECT_ROOT / "data" / "LAMOST_cache")
    args = parser.parse_args()
    validation = PROJECT_ROOT / "validation"
    campaigns = {
        "coverage expansion": pd.read_csv(validation / "coverage_archive_candidates.csv").obsid,
        "frozen benchmark": pd.read_csv(validation / "reference_stars.csv").obsid,
        "repeat campaign": pd.read_csv(validation / "repeat_campaign.csv").obsid,
        "IACOB candidate ALS 8294": [89409161],
    }
    queue = pd.DataFrame(
        ({"obsid": int(obsid), "purpose": purpose} for purpose, ids in campaigns.items() for obsid in ids)
    ).groupby("obsid", sort=False).purpose.agg(", ".join).reset_index()

    args.cache.mkdir(parents=True, exist_ok=True)
    cache = index_local_cache(args.cache)
    available = {}
    for folder in args.source:
        available.update(index_local_cache(folder))
    rows = []
    for row in queue.itertuples(index=False):
        path = cache.get(row.obsid)
        source = available.get(row.obsid)
        if path is None and source is not None:
            suffix = ".fits.gz" if source.name.lower().endswith(".gz") else ".fits"
            path = args.cache / f"lamost-{row.obsid}{suffix}"
            with TemporaryDirectory(dir=args.cache) as staging:
                staged = Path(staging) / path.name
                copy2(source, staged)
                if int(SpectrumReader.read(staged).header["OBSID"]) != row.obsid:
                    raise ValueError(f"Source FITS ObsID does not match {row.obsid}: {source}")
                staged.replace(path)
        if path is not None and int(SpectrumReader.read(path).header["OBSID"]) != row.obsid:
            raise ValueError(f"Cached FITS ObsID does not match {row.obsid}: {path}")
        rows.append((row.obsid, row.purpose, "cached" if path else "download needed",
                     path.name if path else "", f"{LAMOST_DR7}/{row.obsid}"))
    queue = pd.DataFrame(rows, columns=["obsid", "purpose", "status", "filename", "download_url"])
    queue.to_csv(validation / "archive_download_queue.csv", index=False)
    print(queue.status.value_counts().to_string())


if __name__ == "__main__":
    main()
