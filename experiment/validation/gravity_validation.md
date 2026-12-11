# Gravity validation and freeze criteria

The gravity release criterion is an absolute log g error of at most 0.30 dex or an explicit `unreliable` outcome for each of the four frozen stars. A flagged result counts toward the release criterion and is reported separately from numerical recovery. The validation also reports the fraction of the independent holdout that receives an estimate.

The four frozen stars are excluded from fitting, variant selection and quality thresholds. The Guo coverage set is split by Gaia source ID into 32 development and 16 holdout stars, stratified on published log g below 3.25. Candidate fits are compared on the development split and locked before evaluation on the holdout and frozen benchmarks. The independent HotPayne label comparison complements the gravity ablation and does not select the physical fitter.

The helium-first fit was selected on development because it recovered the most low-gravity labels within 0.30 dex on interior solutions, 7 of 13. The release candidate requires agreement within 0.30 dex with the joint Balmer/helium fit using the local continuum. Its residual ceiling is the 95th percentile of reduced χ² for accurately recovered low-gravity development stars. The empirical routing screen is refitted on development only.

## Residual diagnostic

The plot shows the eight independent HotPayne comparisons and all four frozen low-gravity visits. HD 332407 appears in both samples with different reference labels. Among the four visits, both published Teff and Guo's LAMOST-derived rotation estimates give identical rank ordering against the grid residuals. The Guo rotation estimates for those visits span only 6–24 km/s, below the resolving scale of the spectra. The HotPayne residuals have weak monotonic trends across all three axes in this sample. These plots cannot identify a dominant cause. [Plot](gravity_residual_diagnostics.png) · [Data](gravity_residual_diagnostics.csv) · [Rotation provenance](gravity_literature_rotation.csv)

## Ablation

Each row adds one change to the preceding fit. Teff for the last variant is estimated from the He I 4471/4922 and He II 4542/5411 absorption ratios before fitting the Balmer wings. That variant omits wind-sensitive He II 4686 and masks ±8 Å around the Balmer cores. The continuum variant uses measured blue and red sidebands 52–78 Å from Hδ and Hγ and applies the same normalization to the observed and synthetic spectra.

| Fit | Development log g MAE (32) | Holdout log g MAE (16) | Holdout low-gravity MAE (6) |
| --- | ---: | ---: | ---: |
| R = 1,800 | 0.489 | 0.484 | 0.467 |
| Add rotation | 0.422 | 0.363 | 0.383 |
| Add local Balmer continuum | 0.380 | 0.331 | 0.342 |
| Mask Balmer cores | 0.564 | 0.441 | 0.808 |
| Fit helium temperature first | 0.384 | 0.409 | 0.667 |

The helium-first selection recovered 0 of 6 low-gravity labels within tolerance on the holdout. The joint fit with local continuum gave the lowest error on that split. The release check uses the configuration locked on development. [Ablation summary](gravity_ablation_summary.csv) · [Ablation fits](gravity_ablation_per_star.csv)

## Additional literature check

An additional 15 B stars matched to published LAMOST medium-resolution gravities within 2 arcseconds. Fourteen had raw HotPayne temperatures inside the fitted correction range and were absent from the calibration matches. The correction lowered Teff MAE from 2,940 K to 2,411 K and raised log g MAE from 0.295 to 0.360 dex. Mixed-catalog retraining now keeps published labels by default and retains the correction as an explicit experiment. [Calibration matches](gravity_mrs_calibration.csv) · [Medium-resolution reference, Tables 1 and A1](https://doi.org/10.1093/mnras/stac3562)

The locked physical fitter was also tested on 13 DR7 low-resolution spectra for the medium-resolution comparison stars. These matches required the same Gaia source ID and positions within 2 arcseconds. Three physical fits passed its fit-quality cuts. One was within 0.30 dex and the other two missed by 0.50 and 0.75 dex. This test used the physical fitter and quality checks directly. [Additional physical-fit results](gravity_mrs_holdout.csv)

## Release check and known limitations

| Frozen ObsID | Published log g | Pipeline outcome |
| --- | ---: | --- |
| 248103013 | 3.00 | Unreliable. Line screen and physical fit disagree. |
| 354103108 | 2.80 | 3.00 dex, a +0.20 dex residual. |
| 469005017 | 3.20 | Unreliable. Line screen and physical fit disagree. |
| 469009030 | 3.10 | Unreliable. Physical-fit residuals exceed the development limit. |

The explicit-grid configuration meets the four-star criterion with one numerical recovery and three flags. On the independent Guo holdout, it returned 12 estimates for 16 stars. Eight were within 0.30 dex. The low-gravity subset had one within tolerance, four flags and one missed star (573916070), which AstroSLAM overestimated by 0.874 dex. The physical fitter and its uncertainty model remain experimental. This checkpoint leaves luminosity and ensemble errors deferred until gravity reliability improves on independent data. [Release check by star](gravity_release_per_star.csv)

Pass the local candidate `gravity-release-r1800.npz` in `%LOCALAPPDATA%/TLUSTY-grids` explicitly with `--grid`. SHA-256 `b8322909a7697e99d3133354b2281f9e08ce1bc2483cc22b6f9b4cd98ed65f45`.
