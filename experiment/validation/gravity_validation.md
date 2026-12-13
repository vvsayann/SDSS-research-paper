# Gravity validation and freeze criteria

This experimental branch uses the [frozen matched joint estimator](joint_stress.md). The [full synthetic comparison](gravity_comparison.md) evaluates the three physical estimators with original and matched template processing. Earlier results below describe the original routing experiments.

The gravity release criterion is an absolute log g error of at most 0.30 dex or an explicit `unreliable` outcome for each of the four frozen stars. A flagged result counts toward the release criterion and is reported separately from numerical recovery. The validation also reports the fraction of the independent holdout that receives an estimate.

The four frozen stars are excluded from fitting, variant selection and quality thresholds. The historical Guo coverage split used 32 development and 16 holdout stars, stratified on published log g below 3.25. Candidate fits were compared on the development split and locked before evaluation on the holdout and frozen benchmarks. The current split has 33 development and 15 holdout stars after moving Gaia source 2034191142438867072 (ObsID 573916070) to development. The original split and results record how the current thresholds were established. The independent HotPayne label comparison complements the gravity ablation.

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

## Historical release check and known limitations

| Frozen ObsID | Published log g | Pipeline outcome |
| --- | ---: | --- |
| 248103013 | 3.00 | Unreliable. Line screen and physical fit disagree. |
| 354103108 | 2.80 | 3.00 dex, a +0.20 dex residual. |
| 469005017 | 3.20 | Unreliable. Line screen and physical fit disagree. |
| 469009030 | 3.10 | Unreliable. Physical-fit residuals exceed the development limit. |

The explicit-grid configuration meets the four-star criterion with one numerical recovery and three flags. On the independent Guo holdout, it returned 12 estimates for 16 stars. Eight were within 0.30 dex. The low-gravity subset had one within tolerance, four flags and one missed star (573916070), which AstroSLAM overestimated by 0.874 dex. The physical fitter and its uncertainty model remain experimental. This checkpoint leaves luminosity and ensemble errors deferred until gravity reliability improves on independent data. [Release check by star](gravity_release_per_star.csv)

Pass the local candidate `gravity-release-r1800.npz` in `%LOCALAPPDATA%/TLUSTY-grids` explicitly with `--grid`. SHA-256 `b8322909a7697e99d3133354b2281f9e08ce1bc2483cc22b6f9b4cd98ed65f45`.

## Historical holdout miss on ObsID 573916070

The release route reproduced 21,300 K and log g 3.974 for LAMOST J200054.13+325923.6. Guo reports 16,401 K and log g 3.10. All PCA diagnostic pixels were usable, and the measured g-band S/N of 433.03 cleared the B-star floor of 198.01. The three nearest training spectra voted B and gave a mean whitened PCA distance of 2.161, below the locked cutoff of 2.455. Their training gravities were 3.81, 3.20 and 3.63. This gate measures spectral similarity to training spectra.

The empirical line-depth score was 0.643, below its threshold of 0.786. Relative to the low-gravity development median feature vector, the largest downward contribution to the classifier logit came from the inner Balmer-wing depth (3.57% versus 2.01%, measured 6–16 Å from line center). The auxiliary Balmer-wing grid fit preferred 19,000 K and log g 3.75, above the low-gravity trigger of 3.25. These two decisions allowed the spectrum onto the original AstroSLAM route, which returned a finite gravity without applying physical-fit quality checks. The forced helium-first fit preferred 23,000 K and log g 4.00 with reduced χ² of 46.15, above the development ceiling of 41.32. The joint local-continuum fit also preferred a hotter, higher-gravity solution at 20,000 K and log g 3.75. This establishes the routing failure. The physical origin of the profile mismatch remains unresolved. [Catalog comparison](independent_benchmark.csv) · [Fit ablation](gravity_ablation_per_star.csv)

## Historical matched TLUSTY injection–recovery

The experiment uses continuum-normalized solar TLUSTY/SYNSPEC profiles prebroadened to the same nominal resolving power as the release grid, R = 1,800. Each synthesis covers the same 51 low-gravity atmospheric nodes (15,000–30,000 K and log g 1.75–3.00, subject to grid availability), four projected rotations (0, 100, 200 and 350 km/s), and two noise draws per rotation and donor. The release line list (`gfTLUSTYALL`) checks recovery of its own template family. The `gfATO` synthesis uses the same underlying atmosphere grid and tests sensitivity to the line list. A separate off-node probe interpolates to the published labels of ObsID 573916070.

Three spectra from the original 32-star development split supply the native wavelength sampling, header S/N, masks and wavelength-dependent Gaussian noise. They are the lowest, upper-middle and highest header S/N profiles in that split.

| Development donor ObsID | Header g-band S/N |
| --- | ---: |
| 469312219 | 199.26 |
| 409714038 | 320.51 |
| 469012237 | 557.87 |

The donor pixel variances are rescaled to continuum units before injection. The synthetic FITS files run through the release reader, normalization and full routing logic. The model and grid are loaded from the existing artifacts and the thresholds are read without recalibration. The holdout star informs only the labels of the separate off-node probe. The trials sample the available grid with equal weights and reuse atmosphere and donor profiles across noise draws. The reported rates describe this synthetic test population. The simulations use pre-normalized templates, nominal instrumental broadening, independent pixel noise and exact rest-frame registration.

Coverage is the fraction of all injections that return a gravity. Recovery is the fraction of all injections that return a gravity within 0.30 dex. A false pass is a returned gravity with an absolute error greater than 0.30 dex. The conditional false-pass rate divides by returned gravities.

| Injected profiles | Trials | Coverage | Recovery | False passes per trial | False passes per returned gravity |
| --- | ---: | ---: | ---: | ---: | ---: |
| On-grid, `gfTLUSTYALL` | 1,224 | 161 (13.2%) | 161 (13.2%) | 0/1,224 (0.0%) | 0/161 (0.0%) |
| On-grid, `gfATO` | 1,224 | 221 (18.1%) | 221 (18.1%) | 0/1,224 (0.0%) | 0/221 (0.0%) |
| 573916070 analog, `gfTLUSTYALL` | 24 | 15 (62.5%) | 2 (8.3%) | 13/24 (54.2%) | 13/15 (86.7%) |
| 573916070 analog, `gfATO` | 24 | 10 (41.7%) | 2 (8.3%) | 8/24 (33.3%) | 8/10 (80.0%) |

Every on-grid returned estimate came from the physical fitter. Each library flagged all 504 trials with injected labels on a grid boundary. Among the 720 interior trials per library, coverage was 22.4% for `gfTLUSTYALL` and 30.7% for `gfATO`. The most common flag in both libraries was disagreement between the low-gravity indication and the physical fit.

Every returned analog estimate came from AstroSLAM. Its false passes were all gravity overestimates, from +0.340 to +0.524 dex across the two line lists. The analog reproduces the direction of the holdout error and the routing failure with a smaller gravity offset than the observed +0.874 dex. These analog rates describe one temperature and gravity pair. [Summary by noise level](gravity_injection_summary.csv) · [Per-trial results](gravity_injection_per_trial.csv)

Run from the repository root with the locked release artifact and the alternate local synthesis. Add `--historical` to reproduce the original on-grid and single-analog trials with the original policy.

```powershell
$env:OPENBLAS_NUM_THREADS = "1"
$env:OMP_NUM_THREADS = "1"
experiment/.venv/Scripts/python.exe experiment/gravity_injection_recovery.py `
    --grid "$env:LOCALAPPDATA/TLUSTY-grids/gravity-release-r1800.npz" `
    --alternate-grid "$env:LOCALAPPDATA/TLUSTY-grids/native-r1800.npz" `
    --jobs 6
```

The alternate NPZ has SHA-256 `09b6fb13c4157528e613043ee73476b5b3bbb9cefadd762785dd19ef5375ddfd`. The original AstroSLAM model has SHA-256 `0fed911553f336de25e96df68eea519a80dc962688bdacc4c6c5d06d3811c1ec8`.

## Withdrawn AstroSLAM physical-fit residual check

The experimental policy required a finite physical-fit reduced χ² at or below the existing development cutoff of 41.319 before returning an AstroSLAM gravity. It used the locked helium-first fit configuration in the release NPZ. The cutoff, low-gravity screen, input gate and fallback criteria were carried forward without recalibration.

That policy rejected development star 573916070. Production has reverted to the original routing policy and again returns an AstroSLAM gravity of 3.974 for this star. The paired experiment below retains the withdrawn policy for comparison only.

### On-grid rejections

The paired policy change only applies to accepted AstroSLAM estimates. Every on-grid trial was already routed to a physical estimate or a rejection, so the existing on-grid records give the counts for both policies.

| Rejection flag | Release line list | Alternate line list |
| --- | ---: | ---: |
| Low-gravity line profiles disagree with the physical fit | 548 | 489 |
| Best physical fit lies on the grid boundary | 326 | 352 |
| Helium-first and joint profile gravities disagree | 189 | 161 |
| Physical fit residuals exceed the development-sample limit | 0 | 1 |
| **Total rejections** | **1,063** | **1,003** |

[On-grid counts by flag](gravity_on_grid_rejections.csv)

### Paired off-grid sweep

Sixty-five distinct points span 15,333–29,500 K and log g 1.917–3.1875. Each point lies between atmosphere nodes. The synthesis interpolates the four corners at full-cell centers and the three available corners at triangular-cell centroids along the lower-gravity edge. A second point at log g 3.1875 samples full cells near the routing cutoff. The sweep reuses the same four rotations, three development noise profiles, two draws, and nominal R = 1,800. Each line list contributes 1,560 spectra. The original and required-χ² policies use identical FITS realizations.

| Injected line list | Policy | Coverage | Within 0.30 dex | False passes per trial | False passes per returned gravity |
| --- | --- | ---: | ---: | ---: | ---: |
| `gfTLUSTYALL` | Before | 501/1,560 (32.12%) | 302/1,560 (19.36%) | 199/1,560 (12.76%) | 199/501 (39.72%) |
| `gfTLUSTYALL` | After | 498/1,560 (31.92%) | 299/1,560 (19.17%) | 199/1,560 (12.76%) | 199/498 (39.96%) |
| `gfATO` | Before | 510/1,560 (32.69%) | 324/1,560 (20.77%) | 186/1,560 (11.92%) | 186/510 (36.47%) |
| `gfATO` | After | 501/1,560 (32.12%) | 317/1,560 (20.32%) | 184/1,560 (11.79%) | 184/501 (36.73%) |

The experimental check withheld 12 AstroSLAM estimates, all from the highest-S/N donor. Two were false passes and ten were within 0.30 dex. The 383 remaining false passes comprised 197 AstroSLAM estimates and 186 physical fallback estimates. The false-pass fraction among returned estimates increased slightly for both line lists. The measured rates apply to the interpolated profiles and donor noise used in this sweep. [Off-grid summary by noise level](gravity_off_grid_summary.csv) · [Paired per-trial outcomes](gravity_off_grid_per_trial.csv)

## Diagnostics for the restored policy

The saved AstroSLAM model contains 129 distinct training stars. Two of 85 B stars and one of 44 O stars have log g ≤ 3.25. Their gravities span 3.200–3.206. Every off-grid injection in this sweep lies below the lowest training gravity. The plot uses the model's training labels, checked against catalog star IDs after removing its saved holdout.

![AstroSLAM training temperature and gravity distribution](astroslam_training_gravity.png)

### Off-grid false passes by estimator

The counts use only the `before` rows of the paired sweep. Each denominator counts gravities returned by that estimator. Each line list has 1,560 injections. Routing selects different spectra for each estimator, so the fractions describe performance on their respective subsets.

| Injected line list | AstroSLAM | TLUSTY/SYNSPEC | Total false passes |
| --- | ---: | ---: | ---: |
| gfTLUSTYALL | 100/160 | 99/341 | 199 |
| gfATO | 99/175 | 87/335 | 186 |
| Both | 199/335 (59.4%) | 186/676 (27.5%) | 385 |

All 199 AstroSLAM false passes overestimated gravity. The two estimators each account for about half of the total.

### On-grid rejected physical gravities

Replaying each original donor noise sequence recovers the helium-first fit for every screen disagreement. The signed error is fitted minus injected log g in dex. The screen-disagreement flag requires a fitted log g of at least 3.25, and the largest on-grid injected gravity was 3.00. This selection forces positive errors in this subset.

| Injected line list | Rejections | Mean error | Median error | Error > 0.30 dex |
| --- | ---: | ---: | ---: | ---: |
| gfTLUSTYALL | 548 | +0.686 | +0.75 | 479 |
| gfATO | 489 | +0.638 | +0.50 | 406 |
| Both | 1,037 | +0.663 | +0.75 | 885 (85.3%) |

The errors span +0.25 to +1.50 dex. All 152 within tolerance came from log g 3.00 injections fitted at 3.25. These raw gravities precede subsequent quality checks. [Physical fits by injection](gravity_screen_disagreement_errors.csv)

### On-grid boundary rejections

An injected node is on the true edge if its temperature is an endpoint at fixed gravity or its gravity is an endpoint at fixed temperature in the full grid. The rejection itself depends on the fitted solution, which can also reach the residual-velocity limit. Each line list has 504 true-edge and 720 interior injections.

| Injected line list | True-edge injections rejected for boundary | Interior injections rejected for boundary | Total boundary flags |
| --- | ---: | ---: | ---: |
| gfTLUSTYALL | 240/504 | 86/720 | 326 |
| gfATO | 254/504 | 98/720 | 352 |
| Both | 494/1,008 | 184/1,440 | 678 |

Interior injections account for 27.1% of boundary rejections. Other flags account for the remaining rejected true-edge injections. [Original trials](gravity_injection_per_trial.csv)

To reproduce the diagnostics, run [gravity_rejection_diagnostics.py](../gravity_rejection_diagnostics.py) with the same `--grid` and `--alternate-grid` paths as the paired sweep.

## Staged closure on interior failures

The sample includes all 384 screen disagreements and all 86 boundary rejections from true interior nodes in the matched gfTLUSTYALL sweep. Counts describe these selected failures. Each row below tests the locked physical estimator before routing. A numerical miss means |Δlog g| > 0.30 dex. A boundary fit can also be a numerical miss.

| Cumulative stage | Unavailable | Numerical misses | Boundary fits | First occurrence of any of these |
| --- | ---: | ---: | ---: | ---: |
| Clean matched templates | 5 | 0 | 0 | 5 |
| Matched R = 1,800 | 0 | 0 | 0 | 0 |
| Donor wavelength sampling and resampling | 0 | 169 | 127 | 230 |
| 101-pixel continuum normalization | 0 | 295 | 47 | 155 |
| Donor masks | 0 | 300 | 46 | 8 |
| Original Gaussian noise draws | 0 | 365 | 86 | 65 |

Five clean spectra failed the He I strength check with the donor weights. The other 465 recovered both labels exactly. All 470 recovered exactly after matched broadening. Resampling shifted the helium-selected temperature in 401 cases and produced the first wrong gravities. Seven trials stayed within tolerance and interior at every stage with an available fit. A screen disagreement can occur at +0.25 dex. Of the 86 final boundary cases, 32 first reached an edge at sampling, 18 at normalization, one at masking and 35 at noise. Some fits returned to the interior between stages.

### Representative recoveries

Cells give Teff in kK and log g in dex. The clean and broadened columns both match the injection in these examples. An asterisk marks a fitted boundary. Trial IDs are zero-based row indices in the saved injection CSV.

| Trial | Clean | Broadened | Sampled | Normalized | Masked | Noisy |
| --- | --- | --- | --- | --- | --- | --- |
| 97 | 17 / 2.25 | 17 / 2.25 | 22 / 3.00 | 29 / 3.50 | 29 / 3.50 | 29 / 3.50 |
| 896 | 16 / 2.50 | 16 / 2.50 | 17 / 2.50 | 29 / 3.50 | 30 / 3.75 | 30 / 3.75 |
| 141 | 18 / 2.25 | 18 / 2.25 | 17 / 2.25 | 18 / 2.25 | 18 / 2.25 | 30 / 3.50 |
| 742 | 24 / 3.00 | 24 / 3.00 | 15 / 2.25* | 17 / 2.50 | 17 / 2.50 | 16 / 2.00* |
| 891 | 16 / 2.25 | 16 / 2.25 | 16 / 2.25 | 17 / 2.25 | 25 / 2.75* | 25 / 2.75* |
| 1158 | 24 / 3.00 | 24 / 3.00 | 23 / 3.00 | 27 / 3.25 | 24 / 3.00 | 15 / 2.50* |

### Profile surfaces

The helium ratio selects a single temperature before the local-continuum Balmer-wing fit. The two surfaces therefore have separate minima. The helium score profiles over rotation and the wing χ² profiles over rotation and velocity at each node. Reconstructing the two decisions reproduced the fitted labels and reduced wing χ² at every stage of the four plotted cases. These include three tied +1.25 dex errors and a −1.00 dex boundary error.

In trial 742 after sampling, the helium score at 15 kK was 0.000041 versus 0.000280 at 24 kK after profiling over gravity. The slight preference forced a wing χ² of 882.82 versus 0.65 at the injected node. At the noisy stage the wing minima for trials 97, 141 and 896 occurred at the injected nodes. For 742 the unrestricted wing minimum was 25 kK / 3.00. Restricting temperature to the helium choice excluded those minima in all four cases.

[Noisy-stage surfaces](gravity_closure_surfaces.png) · [All six stages of χ² surfaces](gravity_closure_surfaces.csv) · [All stage recoveries](gravity_closure_stages.csv)

### Reproduction

The clean control retains the rotational kernels, compiler continuum definition and local fit settings. R = 10¹² makes the compiler's discrete Gaussian kernel a single sample. Both matched stages interpolate templates directly to the 2 Å model axis. Sampling adds a round trip through the donor rest wavelengths. The following stages cumulatively enable pipeline continuum estimation, actual bad pixels, and the original noise before normalization. Donor inverse variances are interpolated across gaps until the mask stage. The final screen-disagreement gravities reproduce all 384 saved values.

Run from `experiment` with the original WSL synthesis available. The first command creates the clean cache once.

```powershell
$gridDir = "$env:LOCALAPPDATA/TLUSTY-grids"
$env:OPENBLAS_NUM_THREADS = "1"
./.venv/Scripts/python.exe tlusty_grid.py --manifest "$gridDir/original-linelist-manifest.csv" --resolution 1e12 --output data/LAMOST_cache/closure-unbroadened.npz
./.venv/Scripts/python.exe gravity_closure.py --grid "$gridDir/gravity-release-r1800.npz"
./.venv/Scripts/python.exe gravity_closure.py --grid "$gridDir/gravity-release-r1800.npz" --surfaces 97 742 896 141
```
