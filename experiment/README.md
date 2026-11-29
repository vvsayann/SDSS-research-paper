# O/B-star SLAM experiment

This experiment estimates effective temperature (Teff in K) and surface gravity (log g in dex) from LAMOST low-resolution O- and B-star spectra. Input FITS files need the five-row LAMOST primary HDU and a usable Z redshift header.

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

The combined sample contains 107 B stars and 55 O stars. The O-star spectra
were matched by exact LAMOST observation ID between Liu et al. (2024), Table 2,
and Guo et al. (2021), Table 1. The O-star selection required a manual O
classification, Guo flag I, catalog g-band S/N of at least 50, and a Guo
temperature of at least 27,000 K. That temperature cutoff screens the sample
for this experiment. It does not define the boundary between O and B stars.
The B labels come from HotPayne, while the O labels come from the Guo non-LTE
SLAM fits. Their parameter scales may differ. The sample has a temperature gap
between about 24,837 K and 27,331 K.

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
