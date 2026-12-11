# O/B SLAM validation follow-up

## 1. Hard prediction gate

The LAMOST prediction command returns `unreliable` outside the saved model's fitted temperature and gravity bounds, strictly between 24,836.5 and 27,331 K, or below log g 3.25. It uses FITS g-band S/N floors of 198.01 for cool-side estimates and 127.64 for hot-side estimates. Missing S/N also fails the gate. Benchmark analysis can still use raw estimates to measure error and rejection rates by region. A real FITS prediction and two FITS variants with low and missing S/N passed the command-line tests, along with 12 numerical boundary cases.

## 2. Flagged spectra

The three velocity outliers are all in the fitted model. I inspected Hδ, Hγ, Hβ, and Hα, then estimated each candidate velocity using the median of the Hδ, Hγ, and Hβ centroid residuals. Hα serves as a separate line-profile check. The FITS velocities below are expressed as `cz` in km/s.

| ObsID | FITS velocity | Median blue Balmer residual | Candidate velocity | Finding |
|---|---:|---:|---:|---|
| 167607230 | +20.74 | −49.03 | −28.30 | The four absorption cores shift in the same direction. The blue residuals are within about 7 km/s of the expected centers after re-alignment. Liu lists additional ObsIDs 40512084 and 125207230 for the same target. |
| 428001083 | −100.63 | +76.57 | −24.10 | The Balmer lines disagree on the shift. Hα is displaced by about +148 km/s with pipeline Z. This is HD 44597, with an independently reported near-infrared velocity of +19.26 km/s. Liu lists a second LAMOST ObsID, 437312205. |
| 581505211 | +59.96 | −133.09 | −73.17 | All four lines show a large blue residual. The header has a missing formal Z uncertainty and fewer usable model pixels than the other flagged spectra. |
| 379015137 | −40.79 | — | — | The Hα profile peaks at 1.036 times the local continuum and includes an adjacent absorption trough. Exact ObsID and Gaia identity are absent from the training input and the ten-star benchmark. |

These candidate velocities describe the plotted line alignment. The three flagged observations need a verified stellar velocity or exclusion before a new fit. The B-star chemistry study gives ObsID 379015137 a B0 Ia classification and finds Teff 24,000 K and log g 2.75 using the same LAMOST spectrum. Its Hα emission excludes it from a benchmark of normal absorption profiles. [SIMBAD entry for HD 44597](https://simbad.idia.ac.za/simbad/sim-id?Ident=HD+44597) · [B-star chemistry study](https://doi.org/10.3847/1538-4357/ac8cf5) · [Line profiles](flagged_spectra.png) · [Measurements](flagged_spectra.csv)

## 3. Independent benchmark

The reference mirrors did not supply the quantitative IACOB/Holgado and de Burgos tables in this session. An exact designation and position match confirmed ALS 8294 / LS V +33 15 (ObsID 89409161) as an IACOB target with a cached LAMOST FITS. Holgado discusses it as a temperature outlier outside the calibrator subset. A reference temperature and gravity for that star were unavailable, so the match provides no independent error measurement. Negueruela's published grid supplies morphological classifications. It needs a join to a quantitative spectroscopic catalog for this test. [Holgado et al.](https://doi.org/10.1051/0004-6361/202556713) · [de Burgos et al.](https://doi.org/10.1051/0004-6361/202348808) · [Negueruela et al.](https://doi.org/10.1051/0004-6361/202449298)

The [benchmark runner](../followup_validation.py) checks reference positions against the FITS, screens duplicate and training identities, and reports each region's bias, MAE and gate acceptance. The runner reproduced a catalog-control prediction. A replay of the ten Guo comparisons gives these exploratory results.

| Region by reference labels | Stars | Accepted by gate | Teff MAE | log g MAE |
|---|---:|---:|---:|---:|
| Cool side in fitted temperature range | 5 | 4 | 4,943 K | 0.710 dex |
| Temperature gap | 1 | 1 | 5,248 K | 0.611 dex |
| Hot side in fitted temperature range | 4 | 4 | 1,359 K | 0.322 dex |
| Log g below 3.25 | 4 | 4 | 6,567 K | 0.919 dex |

The gravity slice overlaps the temperature rows. The gate examines fitted labels. It can accept a star with unsupported true parameters when the optimizer places it inside supported values. [Regional results](catalog_comparison_by_region.csv)

## 4. Repeat visits

I cross-matched the Liu DR7 OB catalog by Gaia source ID, excluded training-catalog stars, and applied the class-specific g-band S/N floors to each visit. There were 947 B candidates and one O candidate with consistent classifications and visits on multiple observing plans. The campaign selection comprises 39 B stars and one O star drawn from across the available S/N range. The runner uses the FITS MJD to distinguish observing nights and retains the highest-S/N visit on each night. Its pooled scatter is the square root of within-star residual sum of squares divided by the number of nights minus the number of stars. [Liu DR7 OB catalog](https://doi.org/10.3847/1538-4365/ad833f) · [Repeat campaign](repeat_campaign.csv)

Only five of the 96 requested visits were cached, including the four previously tested control visits and one isolated visit of an unseen star. The archive host could not be resolved from the execution environment, and its public viewer timed out. There is no new unseen-star precision estimate. On the two training-star controls, raw-fit scatter was 492 K and 0.017 dex. The gate rejected one visit of the less consistent pair, leaving only one complete accepted control pair. [Precision results](repeat_campaign_precision.csv)

## 5. HotPayne versus Guo SLAM/TLUSTY

I matched by exact LAMOST ObsID and checked the coordinates. All 53 B-star matches agreed to within 0.23 arcsec. Differences below are Guo minus HotPayne.

| HotPayne temperature region | Exact matches | Mean Teff difference | Mean log g difference |
|---|---:|---:|---:|
| All matches | 53 | +1,824 K | +0.095 dex |
| Of those, used in the original fit | 40 | +1,703 K | +0.094 dex |
| Under 15 kK | 2 | +1,504 K | +0.425 dex |
| 15–20 kK | 27 | +1,162 K | +0.105 dex |
| 20–25 kK | 24 | +2,597 K | +0.056 dex |

The 95% bootstrap interval for the paired mean temperature offset is +1,421 to +2,252 K. The offset is large relative to the original benchmark error and varies with temperature. A constant offset would miss that dependence. The on-disk Guo Flag-I catalog supplies exact labels for 84 of the 129 spectra used in the original fit. The existing SYNSPEC files include an ultraviolet B-star example and single optical examples. They do not form an optical grid across temperature and gravity. A uniform atmosphere-model refit of all 129 spectra remains pending. [Per-star comparisons](hotpayne_guo_overlap.csv) · [Offset summary](hotpayne_guo_summary.csv) · [TLUSTY grids](https://tlusty.oca.eu/tlusty/Tlusty2002/OS02-VIspec.html)

## 6. Coverage pilot

The Guo-only experiment starts from the original fit's stars with exact Guo Flag-I labels. It excludes the three spectra with questionable velocity shifts and keeps the original ten-star comparison separate by ObsID, Gaia ID, and position. The core fit uses 71 spectra. The 81-spectrum coverage pilot adds nine stars whose Guo temperatures are in the original gap and one star with log g 3.2. It uses real LAMOST spectra on the Guo label scale.

A further 48 distinct stars with Guo Flag-I labels matched Liu's OB catalog and passed preliminary S/N and classification checks. Twenty-nine are in the temperature gap only, 18 are below log g 3.25 only, and one is in both regions. Their FITS files were unavailable in this session. These are candidate targets for vetting before training. [Pilot training script](../train_guo_pilot.py) · [Coverage candidates](coverage_archive_candidates.csv)

| Frozen ten-star comparison | Temperature MAE | Log g MAE |
|---|---:|---:|
| Original mixed model | 3,540 K | 0.545 dex |
| Guo-only core | 3,420 K | 0.517 dex |
| Guo-only coverage pilot | 3,436 K | 0.533 dex |

The coverage pilot reduced overall catalog MAE by 104 K and 0.011 dex relative to the original mixed model. On the single gap benchmark star, temperature error rose from 5,248 to 5,817 K. On the four low-gravity benchmark stars, temperature MAE rose from 6,567 to 6,660 K and log g MAE fell from 0.919 to 0.906 dex. All four still passed the gate because their fitted values landed inside the permitted ranges. The coverage additions therefore gave no clear improvement in their intended regions. The saved model is an experimental Guo-scale pilot based on a matched subset of the original observations. [Per-star benchmark rerun](guo_pilot_benchmark.csv) · [Regional metrics](guo_pilot_regions.csv) · [Pilot training rows](guo_pilot_training.csv)

## 7. Ensemble uncertainty

Pending the full uniform refit and coverage expansion. The pilot still gives large errors in the gap and low-gravity region. Ensemble spread on this pilot would describe model variation without establishing uncertainty for those stars.
