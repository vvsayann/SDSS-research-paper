# Input routing and label calibration

## Input-domain check

The prediction command uses mean distance to the three nearest training spectra in eight whitened PCA components. The components describe normalized flux in Hδ, Hγ, Hβ, He I, and He II windows. Only wavelengths usable in at least 90% of the fitted training spectra enter PCA. A new spectrum must have usable weights for at least 90% of those wavelengths. The original model's 95th-percentile leave-one-out distance is **2.455**. Its maximum is **6.465**. I chose the 95th percentile to limit the influence of isolated training spectra. A literal cutoff at the maximum would have flagged none of the four low-gravity comparison stars. The class of the three neighbors supplies the original g-band S/N floor before fitting.

| ObsID | Published log g | Distance | Input route |
|---|---:|---:|---|
| 248103013 | 3.0 | 1.491 | AstroSLAM |
| 354103108 | 2.8 | 2.773 | Physical fallback |
| 469005017 | 3.2 | 2.077 | AstroSLAM |
| 469009030 | 3.1 | 3.601 | Physical fallback |

The gate routed two of the four problematic comparison spectra out of domain. The six other benchmark spectra passed. All 33 internal holdouts passed the distance test, and one failed the S/N requirement. A distance pass measures resemblance to training spectra and does not certify the fitted gravity. The review sample uses Guo catalog labels. [Per-spectrum checks](input_gate_results.csv)

## Physical fallback and WSL

The fallback fits masked, inverse-variance-weighted Balmer and helium windows. It broadens synthetic flux for a nominal LAMOST resolving power of 1,800, profiles over the compiled rotations and an RV grid of ±200 km/s, and tests for solutions on grid boundaries. Hα is outside the objective to limit sensitivity to emission and winds. The compiler takes optical SYNSPEC flux and a manifest specifying Teff, log g, wavelength medium and provenance. It validates that the available models include both sides of the temperature gap and low-gravity points inside it. [LAMOST DR7 format and resolution](https://dr7.lamost.org/v1.3/doc/lr-data-production-description) · [OSTAR2002 optical spectra](https://tlusty.oca.eu/tlusty/Tlusty2002/OS02-VIspec.html)

The test recovered an interior template at 25,500 K, log g 3.0 and residual RV +50 km/s in an analytical fixture. A real out-of-domain LAMOST FITS was also used to test routing to the fallback. Absolute physical fits on observed stars remain unverified. Windows exposed `wsl.exe`, but listing distributions returned `Wsl/E_ACCESSDENIED` in this session. I could verify existing SYNSPEC text outputs, including the ultraviolet B-star example and two optical examples. Their coverage is insufficient for a complete grid, and I could not verify the current Linux installation or its executables.

## Calibration of the B labels

The 53 exact ObsID matches support a quadratic temperature correction and a linear gravity correction, selected by leave-one-out RMSE. Both offsets use the original HotPayne temperature as the predictor. Below or above the fitted temperature range the endpoint offset is held constant. Of the 107 original HotPayne B rows, 31 use an endpoint correction and are flagged in the output catalog.

| Label | Uncorrected MAE against Guo | Leave-one-out corrected MAE against Guo |
|---|---:|---:|
| Teff | 1,950 K | 1,037 K |
| Log g | 0.188 dex | 0.163 dex |

These errors measure agreement with Guo. IACOB/Holgado quantitative reference records were unavailable to verify movement toward an independent scale. The confirmed Holgado target ALS 8294 is an O star, so it does not test the B correction. The training command now estimates the calibration from matches in the training split when both catalog sources are present. For a comparison with published high-resolution B labels, the calibration command accepts an independent reference CSV and checks Gaia identity plus a sky-position match within 2 arcsec. [Aligned catalog](guo_aligned_catalog.csv) · [Cross-validation scores](label_calibration_scores.csv) · [Holgado et al.](https://doi.org/10.1051/0004-6361/202556713)

## Archive cache

The browser timed out opening DR7 and the terminal could not resolve its host. I staged 15 locally available spectra in `experiment/data/LAMOST_cache`, including all ten frozen benchmark visits and the cached LAMOST visit for ALS 8294. The remaining queue contains 48 coverage visits and 91 unique repeat visits. The validation runner reads the FITS ObsID so manually downloaded files can keep their archive filenames. [Archive download queue](archive_download_queue.csv)
