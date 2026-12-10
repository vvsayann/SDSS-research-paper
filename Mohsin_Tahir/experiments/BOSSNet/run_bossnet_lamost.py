"""Run BOSSNet inference on LAMOST DR8 FITS spectra using boss.yaml normalization stats."""

import argparse
import os
import sys

import numpy as np
import torch

BOSSNET_REPO_DIR = os.path.abspath(
    os.path.join(os.path.dirname(__file__), "BOSSNet")
)
BOSSNET_PKG_DIR = os.path.join(BOSSNET_REPO_DIR, "bossnet")
sys.path.insert(0, BOSSNET_REPO_DIR)
sys.path.insert(0, BOSSNET_PKG_DIR)

from pipeline import BOSSNETPipeline  # noqa: E402
from utils import DataSource, Stats, open_yaml  # noqa: E402


def _wrap_open_fits_to_tensor(open_fits_fn):
    """Ensure numpy arrays returned by open_lamost_fitsDR8 become native float32 torch.Tensors."""

    def _wrapped(path: str):
        flux, error, wavlen = open_fits_fn(path)
        return tuple(
            x if isinstance(x, torch.Tensor)
            else torch.from_numpy(np.ascontiguousarray(x, dtype=np.float32)).float()
            for x in (flux, error, wavlen)
        )

    return _wrapped


def main() -> None:
    parser = argparse.ArgumentParser(description="Run BOSSNet on LAMOST DR8 spectra.")
    parser.add_argument("spectra_paths", help="Text file listing LAMOST FITS paths.")
    parser.add_argument("-o", "--output-file", required=True, help="Output CSV path.")
    parser.add_argument("-u", "--num-uncertainty-draws", type=int, default=20)
    parser.add_argument("-b", "--batch-size", type=int, default=64)
    parser.add_argument("-w", "--num-workers", type=int, default=0)
    parser.add_argument("-v", "--verbose", action="store_true")
    args = parser.parse_args()

    if os.path.exists(args.output_file):
        os.remove(args.output_file)

    stats_path = os.path.join(BOSSNET_PKG_DIR, "stats", "boss.yaml")
    stats = Stats(**open_yaml(stats_path))

    pipeline = BOSSNETPipeline(
        spectra_paths=args.spectra_paths,
        data_source=DataSource.LAMOSTDR8,
        stats=stats,
        output_file=args.output_file,
        num_uncertainty_draws=args.num_uncertainty_draws,
        verbose=args.verbose,
    )
    pipeline.dataset.open_fits = _wrap_open_fits_to_tensor(pipeline.dataset.open_fits)
    pipeline.predict(args.batch_size, args.num_workers)


if __name__ == "__main__":
    main()
