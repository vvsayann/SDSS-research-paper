# LAMOST O/B SLAM validation

The saved model fits 129 stars. It reproduces the published catalog labels much more closely inside its training coverage than it does for low-gravity stars near the O/B transition. Keep the model for pilot measurements on well-covered stars. Physical accuracy still needs a benchmark with independent high-resolution labels.

## Training sample

The held-out CSV identifies 33 stars (22 B and 11 O) from the 162-row input catalog. The other 129 rows were matched to the serialized model’s label, flux and inverse-variance arrays. Each row represents one distinct star and one observed LAMOST spectrum.

| Group | Fitted stars | Fitted temperature range | Fitted log g range | Published training labels |
|---|---:|---:|---:|---|
| B | 85 | 10,519–24,837 K | 3.201–4.476 dex | Xiang et al. (2022), HotPayne Table 5, VizieR J/A+A/662/A66/table5 |
| O | 44 | 27,331–45,682 K | 3.200–4.600 dex | Guo et al. (2021), Table 1, VizieR J/ApJS/257/54/table1, Flag I |
| Combined | 129 | 10,519–45,682 K | 3.200–4.600 dex | Two catalog parameter scales |

Guo’s published labels come from fitting LAMOST spectra with a separate SLAM trained on non-LTE TLUSTY spectra. The local model uses real LAMOST spectra for both classes. The B catalog records Liu et al. (2019) for classification. The O sample uses Liu et al. (2024) Table 2 manual O classifications matched to Guo by ObsID, with catalog g-band S/N ≥ 50 and Guo temperature ≥ 27,000 K for selection. These selection cuts differ from the actual coverage of the saved fit. [Xiang et al.](https://doi.org/10.1051/0004-6361/202141570) · [Guo et al.](https://doi.org/10.3847/1538-4365/ac2ded) · [Liu et al. 2019](https://doi.org/10.3847/1538-4365/ab0a0d) · [Liu et al. 2024](https://doi.org/10.3847/1538-4365/ad833f)

| Temperature (kK) | log g < 3.25 | 3.25 ≤ log g < 3.75 | 3.75 ≤ log g < 4.25 | log g ≥ 4.25 | Total |
|---|---:|---:|---:|---:|---:|
| <15 | 1 | 12 | 15 | 1 | 29 |
| 15–<20 | 1 | 8 | 17 | 9 | 35 |
| 20–<25 | 0 | 2 | 13 | 6 | 21 |
| 25–<30 | 1 | 2 | 1 | 2 | 6 |
| 30–<35 | 0 | 3 | 13 | 10 | 26 |
| 35–<40 | 0 | 0 | 7 | 2 | 9 |
| ≥40 | 0 | 0 | 2 | 1 | 3 |
| **Total** | **3** | **27** | **68** | **31** | **129** |

There are zero training stars between 24,836.5 and 27,331 K and zero below log g 3.2. The [training plot](training_teff_logg.png) shows the fitted stars as filled points and the holdout as open points.

## Ten new stars against published parameters

The ten LAMOST DR7 spectra were matched by exact ObsID to Guo Table 1, Flag I. FITS and reference coordinates agreed to within 0.19 arcsec, and the nearest target was more than 520 arcsec from any fitted star. There were no shared training Gaia IDs. The sample is concentrated around late O and early B. Liu’s manual O/B class, MKCLASS and SIMBAD disagree on some of these stars. The catalog labels are estimates from the same LAMOST spectra, and Guo supplied the O training label scale. This test measures agreement with that scale on new targets. Negueruela et al. provide morphological classification standards. I verified that Holgado et al. analyzed ALS 8294, which has a local LAMOST spectrum (ObsID 89409161). The catalog mirrors did not return the quantitative high-resolution rows needed to include it. [Negueruela et al.](https://doi.org/10.1051/0004-6361/202449298) · [de Burgos et al.](https://doi.org/10.1051/0004-6361/202348808) · [Holgado et al.](https://doi.org/10.1051/0004-6361/202556713) · [GOSSS coordinates for ALS 8294](https://doi.org/10.3847/0067-0049/224/1/4)

Bias is the mean prediction minus the Guo reference. Coverage means the reference labels lie in either the B or the O training convex hull in the temperature–gravity plane. Using separate hulls preserves the gap between the groups.

| Stars | N | Teff bias | Teff MAE | log g bias | log g MAE |
|---|---:|---:|---:|---:|---:|
| All | 10 | +2,734 K | 3,540 K | +0.454 dex | 0.545 dex |
| Inside a training hull | 6 | +178 K | 1,522 K | +0.145 dex | 0.295 dex |
| Outside both hulls | 4 | +6,567 K | 6,567 K | +0.919 dex | 0.919 dex |

All four outside the hulls have reference log g of 2.8–3.2 and are estimated too hot and too high in gravity. ObsID 469009030 had the largest discrepancy, +8,053 K and +1.234 dex. The original internal holdout gave an overall MAE of 1,114 K and 0.195 dex on the catalog mixture. The [per-star results](benchmark_results.csv) include published values, predictions, residuals, S/N and the coverage flag.

## Wavelength and radial velocity

- All fitted and validated FITS files declare vacuum and heliocentric wavelengths. The reader uses primary row 3 (one-based) in Å. The maximum difference between that array and the header log-linear wavelength solution across the fitted sample was 0.00282 Å.
- Preprocessing divides by `1 + Z` once. The stellar shift is the target’s FITS `Z`. `HELIO_RV` records the observatory-to-heliocentre correction already applied to the wavelength array. The optional reader override takes a stellar heliocentric radial velocity in km/s and computes a relativistic Doppler factor.
- Using air line centers on the vacuum grid would move Hβ by 1.36 Å and Hα by 1.81 Å, equivalent to about 84 km/s. The audit uses vacuum centers.
- A local quadratic fit to usable native Balmer absorption cores gives the median of each fitted star's usable line offsets. Across 129 stars, the median of these medians was about −5 km/s. Two O spectra had median residuals of about +80 and −129 km/s (ObsIDs 428001083 and 581505211). B-star ObsID 167607230 was near −50 km/s. Check their velocities before interpreting individual line centers. These centroid offsets are a line-alignment diagnostic and can also respond to blends, asymmetry, or emission. Two fitted files have unavailable `Z_ERR` values.

[LAMOST DR7 FITS documentation](https://dr7.lamost.org/v1.1/doc/lr-data-production-description) · [SDSS vacuum wavelengths](https://classic.sdss.org/dr3/products/spectra/vacwavelength.php) · [Per-spectrum wavelength and S/N checks](training_quality.csv)

## Resolution and S/N

The training and benchmark files all used the LAMOST low-resolution mode with slit setting `x2/3`. DR7 gives a nominal resolving power of 1,800 at 5,500 Å, equivalent to a FWHM of about 3.1 Å there. The SLAM input grid is 3,900–6,800 Å with 2 Å samples. The audit verifies the same survey configuration and sampling. Per-exposure or per-fiber line-spread functions were unavailable in these primary arrays.

| Sample | FITS g-band S/N, min / median / max | FITS r-band S/N, min / median / max |
|---|---|---|
| 85 fitted B stars | 198.01 / 682.60 / 999.00 | 241.09 / 687.43 / 999.00 |
| 44 fitted O stars | 127.64 / 278.86 / 970.22 | 139.64 / 386.75 / 999.00 |
| 10 benchmark stars | 263.59 / 465.61 / 999.00 | 413.64 / 720.91 / 999.00 |

The training O red-band summary omits one missing value. Treat S/N below 127.64 in g as outside the model’s observed coverage. For B-star predictions, flag S/N below 198.01. These are empirical minima, and performance near them remains untested by the ten-star run. In a header scan of 75 locally available comparison targets with different ObsIDs and no matching catalog Gaia ID, six B candidates were below the combined floor and eleven were below the B floor. The prediction CLI at the time of this audit returned estimates without applying these S/N flags. The [follow-up](validation_followup.md) documents the gate now in use. [LAMOST DR7 survey and FITS documentation](https://dr7.lamost.org/v1.1/doc/lr-data-production-description)

## Masks, emission and binaries

Core counts use a ±3 Å window. They track native OR and AND flags, the resampled reader’s positive weights, and the weights that remain after SLAM’s mask expansion and scaling.

| Line | Training cores with any model pixels lost | Completely lost |
|---|---:|---:|
| Hδ, Hγ, Hβ and He I 4471 | 0 for each | 0 for each |
| Hα | 3 | 3 |
| He I 4922 | 2 | 1 |
| He I 5876 | 1 | 1 |
| He I 6678 | 1 | 1 |

The fully removed Hα cores were ObsIDs 101206068, 248114053 and 428015232. In the ten-star benchmark, ObsID 243503222 lost its full He I 6678 core and 248103013 lost one model pixel there after mask expansion. The benchmark kept all the checked Balmer and He I 4471 cores. The training treatment of pixels flagged in any exposure is conservative. A diagnostic with a fully masked core is unavailable for that visit. [Training core counts](training_core_masks.csv) · [Benchmark and repeat-visit core counts](validation_core_masks.csv)

Visual review found Hβ in absorption in all ten benchmark spectra. Hα was also mainly in absorption. ObsID 89609162 has a shallow reversal within its Hα core, so its line should be reviewed for partial fill-in. In the separate examples, ObsID 379015137 has an emission peak above the local continuum at Hα, and 39413220 has an irregular Hα core with peaks above the continuum beside it. Exclude these profiles from the normal-star line sample. Hα and Hβ in the known spectroscopic binary LS III +56 109 (ObsID 275003042) look like absorption at this resolution. Visual screening of one low-resolution visit cannot establish that a star is single. [Benchmark and repeat profiles](line_review.png) · [Emission and binary profiles](emission_binary_review.png) · [SIMBAD binary identification](https://simbad.idia.ac.za/simbad/sim-id?Ident=LS+III+%2B56++109)

## Repeat visits

| LAMOST designation | ObsIDs in date order | Dates (MJD) | Absolute ΔTeff | Absolute Δlog g |
|---|---|---|---:|---:|
| J061245.18+211450.5 | 486301090, 486801090 | 57723, 57724 | 21 K | 0.008 dex |
| J062108.89+234307.0 | 485113016, 486813016 | 57720, 57724 | 984 K | 0.033 dex |

The paired RMS differences divided by √2 give a provisional single-visit scatter of **492 K and 0.017 dex**, assuming equal, uncorrelated visit errors. In each pair the later visit was used in training. All four visits have reported g-band S/N of 999, and each pair spans one to four days. The estimate applies to this small high-S/N repeat check. [Repeat-visit predictions](repeat_visit_results.csv)

## Reproduce

The audited model is `experiment/ob_star_slam.joblib`, SHA-256 `0fed911553f336de25e96df68eea519a80dc962688bdac4c6c5d06d3811c1ec8`. From the project root on this machine, run the following PowerShell command.

```powershell
.\experiment\.venv\Scripts\python.exe experiment/audit_ob_model.py --spectra-dir "$env:USERPROFILE/Desktop/astroslam/data/Spectra"
```

The manifests in this directory give the input filenames and ObsIDs. The same spectra can be retrieved from the DR7 v1.3 FITS endpoint by ObsID. The audit compares the reader with the original training calculation for one B training file, one O training file and one new benchmark file. All five native arrays, the rest wavelengths, and the resampled normalized flux and inverse variance matched exactly. [LAMOST DR7 v1.3](https://dr7.lamost.org/v1.3/)
