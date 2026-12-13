# Gravity recovery with matched templates

The experiment fits all 2,448 on-grid and 3,120 off-grid injections from both line lists, including previously successful fits. The 48 additional development analogs are tabulated separately in the CSV. Each of the 5,616 spectra receives all six fits. The saved AstroSLAM model, grids, development thresholds and injected noise draws are fixed. No real holdout spectra enter the comparison.

## Helium uncertainty audit

Let N and I be the arithmetic mean absorption depths in the two He I and two He II windows respectively. Each mean uses all its unmasked pixels. Its variance under independent pixel noise is the sum of inverse weights divided by the square of the pixel count. For a template depth ratio r = I_model / N_model, the score is

$$
\chi^2 = \frac{(I-rN)^2}{V_I+r^2 V_N}.
$$

This is the weighted residual after fitting a common free amplitude to two depths. On 1,224 matched release-line-list on-grid trials the largest absolute difference from an independent two-depth weighted least-squares calculation over valid templates was 6.37 × 10⁻¹². The 3σ neutral-line requirement and both variance terms are retained.

The independence assumption is approximate. The pipeline interpolates inverse variance directly and treats the estimated continuum as known. Interpolation and continuum estimation can correlate pixels. A covariance between depths would contribute −2r Cov(I,N) to the denominator. At the injected template the standardized contrast had mean +0.236 and standard deviation 0.899, with mean χ² 0.863. The standard deviations for low, middle and high S/N were 0.922, 0.813 and 0.946. These measurements test the scale at truth before minimization. They do not establish calibrated temperature errors. [Audit rows](gravity_helium_audit.csv)

## Experimental design

At each of 17 velocities the matched path shifts the R = 1,800 rotationally broadened templates, samples them on the donor rest wavelengths, and applies the visit's usable pixels, gap filling, 2 Å resampling, 101-pixel median normalization and zero-weight mask. Template flux is noiseless. The original path interpolates the compiled templates directly at the fitting wavelengths. Both paths use the input inverse variances and identical local Balmer sidebands.

Helium-first fixes temperature from the zero-residual-velocity helium ratio before fitting Balmer wings. Balmer-only searches all temperatures on the same wings, excluding the central 8 Å on each side. Joint uses the existing local-continuum Balmer and helium fit including the Balmer cores. The auxiliary routing screen retains its original windows and receives the corresponding template preprocessing. The switch therefore affects routing as well as recovery.

Routed coverage is the fraction of all injections returning labels. False passes are unflagged absolute gravity errors above 0.30 dex divided by all injections. Routed mean absolute errors (MAEs) use returned estimates, including AstroSLAM. Boundary counts use the physical fit on every injection, including those routed elsewhere. They cover temperature, gravity and velocity endpoints.

The physical acceptance checks use the original 3.25 screen cutoff, 41.319 reduced χ² ceiling and 0.30 dex agreement limit. All donors clear the S/N limits. Helium-first and Balmer-only use the original joint comparator. For a joint candidate the comparison is reversed to use helium-first as an independent check. This experimental choice makes joint coverage sensitive to helium failures. The common boundary and residual cuts alone are also reported in the summary CSV. The original helium-first route reproduced every saved flag and returned label. All matched AstroSLAM assignments were a subset of the original assignments, allowing identical saved AstroSLAM estimates to be reused.

## Routed results

| On-grid, 2,448 | Processing | Returned | False passes | Teff MAE (K) | log g MAE (dex) | Boundary fits |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Helium-first | Original | 382 (15.6%) | 0 | 2,173 | 0.143 | 678 |
| Helium-first | Matched | 553 (22.6%) | 0 | 1,794 | 0.126 | 925 |
| Balmer-only | Original | 1,328 (54.2%) | 0 | 236 | 0.020 | 1,054 |
| Balmer-only | Matched | 1,355 (55.4%) | 0 | 175 | 0.008 | 1,010 |
| Joint | Original | 527 (21.5%) | 0 | 0 | 0.000 | 1,008 |
| Joint | Matched | 691 (28.2%) | 0 | 0 | 0.000 | 1,008 |

All 1,008 matched joint boundary fits came from true edges. Interior injections accounted for 351 matched helium-first and 26 matched Balmer-only boundary fits.

| Off-grid, 3,120 | Processing | Returned | False passes | Teff MAE (K) | log g MAE (dex) | Boundary fits |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Helium-first | Original | 1,011 (32.4%) | 385 (12.34%) | 2,446 | 0.248 | 500 |
| Helium-first | Matched | 1,047 (33.6%) | 303 (9.71%) | 2,299 | 0.230 | 830 |
| Balmer-only | Original | 1,741 (55.8%) | 253 (8.11%) | 1,225 | 0.174 | 847 |
| Balmer-only | Matched | 1,675 (53.7%) | 153 (4.90%) | 1,083 | 0.161 | 762 |
| Joint | Original | 1,046 (33.5%) | 199 (6.38%) | 1,711 | 0.193 | 500 |
| Joint | Matched | 1,041 (33.4%) | 127 (4.07%) | 1,624 | 0.178 | 615 |

Matched processing reduced off-grid AstroSLAM assignments from 335 to 233 and AstroSLAM false passes from 199 to 127. The physical branch added 176, 26 and zero false passes for matched helium-first, Balmer-only and joint respectively. With matched processing, Balmer-only returned 634 more gravities than joint and incurred 26 additional false passes.

## Physical recovery before routing or cuts

Each cell gives Teff MAE in K, log g MAE in dex and the number of absolute gravity errors above 0.30 dex. This includes boundary solutions.

| Method | Processing | On-grid | Off-grid |
| --- | --- | ---: | ---: |
| Helium-first | Original | 5,817 / 0.491 / 1,506 | 5,185 / 0.437 / 2,195 |
| Helium-first | Matched | 4,316 / 0.370 / 1,078 | 3,999 / 0.351 / 1,832 |
| Balmer-only | Original | 263 / 0.026 / 3 | 815 / 0.123 / 107 |
| Balmer-only | Matched | 221 / 0.016 / 3 | 790 / 0.118 / 70 |
| Joint | Original | 0.82 / 0.00010 / 0 | 1,071 / 0.108 / 0 |
| Joint | Matched | 0 / 0 / 0 | 1,099 / 0.109 / 0 |

The off-grid spectra interpolate atmospheres from related synthetic libraries. Zero misses for joint fitting apply to these trials. The previous staged closure test and original comparison rows use direct interpolation for reproducibility.

## Reproduction

Run from the experiment directory with the existing locked grids and original injection CSVs.

```powershell
$env:OPENBLAS_NUM_THREADS = "1"
$gridDir = "$env:LOCALAPPDATA/TLUSTY-grids"
./.venv/Scripts/python.exe gravity_comparison.py --grid "$gridDir/gravity-release-r1800.npz" --alternate-grid "$gridDir/native-r1800.npz"
```

The [summary](gravity_comparison_summary.csv) contains pooled and line-list-specific counts, conditional rates, signed biases and MAEs. Column prefixes distinguish all raw fits, residual and boundary cuts alone, screened physical estimates, and routed estimates. The [trial table](gravity_comparison_trials.csv) includes raw and routed labels, reduced χ², flags and injected truth.
