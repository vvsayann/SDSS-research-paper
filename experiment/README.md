# O/B-star SLAM experiment

This experiment estimates effective temperature (Teff in K) and surface gravity (log g in dex) from LAMOST low-resolution O- and B-star spectra. Input FITS files need the five-row LAMOST primary HDU, heliocentric vacuum wavelengths, and a usable Z redshift header.

The [model audit](validation/ob_model_audit.md) documents the 129-star fit,
its wavelength and mask checks, the 10-star catalog benchmark, and the
repeat-visit results.

The [validation follow-up](validation/validation_followup.md) records the
prediction gate, flagged spectra, repeat-visit campaign, label comparison, and
the Guo-only pilot experiment.

## Set up on Windows

From this folder in PowerShell, use Python 3.14.5, the version used to verify this experiment.

```powershell
py -3.14 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r .\requirements.txt
```

## Predict with the combined O/B model

From this folder in PowerShell, pass your LAMOST FITS path.

```powershell
.\.venv\Scripts\python.exe .\train_b_stars.py --predict .\data\OB_Spectra\lamost-101206068.fits
```

The input gate measures the distance to the three nearest training spectra in
whitened PCA space. It uses continuum-normalized Balmer and helium profiles and
the 95th percentile of training leave-one-out distances. The nearest training
spectra assign the S/N class. The FITS g-band S/N floors are 198.01 for B stars
and 127.64 for O stars.

In-domain spectra go to AstroSLAM. Out-of-domain spectra can go to the optional
TLUSTY/SYNSPEC fallback at `data/optical_tlusty.npz`, or a file supplied with
`--grid`. The fitter profiles Teff, log g, rotation and a residual velocity
shift using Hδ, Hγ, Hβ, He I, and He II. Without a grid, out-of-domain spectra
return `unreliable`. Fits at a temperature, gravity, or velocity boundary also
return `unreliable`.

Compile a full optical grid with `tlusty_grid.py --manifest grid.csv --output
data/optical_tlusty.npz`. The manifest columns are `teff_K,logg,file,medium,source`.
Each file is a two-column wavelength and flux table with a path relative to
the manifest. Set `medium` to `air` or `vacuum` according to its provenance.
Use a consistent optical grid spanning both sides of the temperature gap and
including low-gravity points in the gap. The compiler defaults to resolving
power 1,800 and a rotation grid of 0, 100, 200 and 350 km/s.

[Routing and calibration results](validation/input_routing_followup.md).
Store manual FITS downloads in `data/LAMOST_cache`. The validation runner
matches their FITS ObsIDs, so archive filenames can be kept. The
[download queue](validation/archive_download_queue.csv) lists each ObsID and
its archive URL.

The combined sample contains 107 B stars and 55 O stars. The O-star spectra
were matched by exact LAMOST observation ID between Liu et al. (2024), Table 2,
and Guo et al. (2021), Table 1. The O-star selection required a manual O
classification, Guo flag I, catalog g-band S/N of at least 50, and a Guo
temperature of at least 27,000 K. That temperature cutoff screens the sample
for this experiment. It does not define the boundary between O and B stars.
The original saved fit used HotPayne B labels and Guo non-LTE SLAM O labels.
When training a new model from a mixed catalog, the training command fits the
HotPayne-to-Guo calibration using only exact matches from the training split.
The [calibration audit](validation/input_routing_followup.md) gives the current
evidence and temperature limits for that mapping.

To rerun the stratified star-level fit and write held-out predictions for both
spectral groups, use a new output file.

```powershell
.\.venv\Scripts\python.exe .\train_b_stars.py --data-dir .\data\OB_Spectra --model .\ob_star_slam_retrained.joblib
```

The CSV beside the saved model records the held-out catalog labels and
predictions. This measures agreement with the training catalogs on unseen
stars. An independent reference set is needed to measure physical accuracy.

The saved fit used 129 training stars and 33 held-out stars. On the 22
held-out B stars, mean absolute errors were 1,011 K and 0.208 dex. On the 11
held-out O stars, mean absolute errors were 1,318 K and 0.170 dex.
