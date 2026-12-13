# OB-Star Classification Pipeline: Progress Summary

Date: 11 December 2026

## 1. Goal

Build a reproducible pipeline that takes a LAMOST DR7 ObsID and returns effective temperature (Teff), surface gravity (log g), luminosity and a spectral classification for OB stars. Each result carries an uncertainty and a reliability flag, and the pipeline is validated against stars with known parameters.

## 2. Limitations found in the published papers

| Paper | Main limitations |
|---|---|
| Wallace et al. 2000 (J-band MK standards) | Small atlas (88 standards, R ~ 3000). Variable telluric water vapour needs careful removal. Standards cover only three luminosity-class regimes at near-solar metallicity. Hot stars have few J-band features. |
| Negueruela et al. 2024 (IACOB B-type standards) | Historical standards are inconsistent (luminosity class vs. intrinsic magnitude). Classification is morphological and needs good S/N and high-resolution spectra. Spectra with few lines lack explicit Teff diagnostics. |
| Ramírez-Preciado et al. 2020 (APOGEE B stars) | Semi-empirical: calibrated against a prior optical classification (LAMOST), so it inherits errors in those labels. Covers normal B stars only, in the near-infrared. |

Common themes: dependence on good standards and S/N, restriction to normal stars, and accuracy limited by label quality.

## 3. Pipeline workflow

1. Find the observation by LAMOST ObsID (highest g-band S/N visit by default).
2. Download and validate the FITS file, cached by ObsID.
3. Run AstroSLAM (`train_b_stars.py --predict`) on the 3900-6800 A grid to get Teff and log g.
4. Run the line fitter on the same spectrum through a LAMOST `SpectrumReader`, and store results linked by ObsID.

## 4. Audit of the AstroSLAM model

- Trained on 129 observed LAMOST spectra: 85 B stars (HotPayne labels, 10,519-24,837 K, log g 3.201-4.476) and 44 O stars (Guo SLAM/TLUSTY-derived labels, 27,331-45,682 K, log g 3.200-4.600).
- There is a 2,495 K gap between the B and O samples, and only three fitted stars have log g below 3.25.
- Ten-star benchmark:
  - Inside either training region (6 stars): Teff MAE 1,522 K, log g MAE 0.295 dex.
  - Outside both regions (4 stars): Teff MAE 6,567 K, log g MAE 0.919 dex, all overestimated.
- S/N floors: g-band S/N of 198.01 for B stars and 127.64 for the combined/O-star model.
- Repeat-visit scatter is provisional (two pairs: 492 K / 0.017 dex single-visit estimate). All four visits reported a g-band S/N of exactly 999, which looks like a capped or placeholder value, so S/N should be recomputed from flux and inverse variance.
- Flagged spectra: three training spectra with radial-velocity offsets (about -49, +77 and -133 km/s in blue Balmer residuals) were excluded from pilots. ObsID 379015137 shows H-alpha emission and was in neither the training input nor the benchmark.

## 5. Label consistency

- Across 53 exact ObsID matches, Guo labels are hotter than HotPayne by 1,824 K on average, rising to 2,597 K in the 20-25 kK band.
- A temperature-dependent correction was applied to all 107 HotPayne B-star rows. Leave-one-out MAE against Guo dropped from 1,950 K to 1,037 K and from 0.188 to 0.163 dex.
- 31 stars fall outside the calibration range; the offset was held at the nearest endpoint and those rows are flagged.
- Caveat: the correction brings HotPayne closer to Guo, not necessarily to the true scale. The independent IACOB/Holgado check is still open.

## 6. Validity gate

- Version 1 checked the fitted output against training bounds, the Teff gap, log g below 3.25 and the S/N floors. It accepted all four low-gravity benchmark stars because the fitted values landed inside the allowed range.
- Version 2 checks how closely the input spectrum resembles the training spectra. It caught two of the four low-gravity stars the old gate missed. The other two still resemble the training data, so passing the gate does not guarantee a reliable log g.

## 7. Retraining pilot

An 81-star Guo-only pilot with nine gap stars and one low-gravity star added changed overall MAE only slightly (3,540 K / 0.545 dex to 3,436 K / 0.533 dex). Gap-star and low-gravity errors did not improve. The pilot is too small to fix the coverage problem.

## 8. Physical fallback (TLUSTY/SYNSPEC)

- Spectra rejected by the gate are routed to a TLUSTY/SYNSPEC grid fit when a compiled optical grid exists.
- The code recovers a known synthetic test case, but it has not been run on a real LAMOST star.
- In WSL, `gfortran` and `make` are installed, and `tlusty.exe` and `synspec.exe` (TLUSTY 208, SYNSPEC 54) exist under `~/tlusty/tl208-s54`. Test folders are present.
- Plan: verify the executables, run a test case, download the precomputed OSTAR2002 and BSTAR2006 atmosphere grids, run SYNSPEC over 3900-6800 A, degrade to LAMOST resolution (R ~ 1800), and test on the four low-gravity benchmark stars.
