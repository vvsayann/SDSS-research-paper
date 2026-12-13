# Matched joint gravity experiment

Branch `codex/matched-joint-gravity` returns Teff and log g from one local-continuum Balmer and helium fit including line cores. The prediction command requires a usable grid. It withholds both labels when a fit fails. The branch bypasses AstroSLAM, the empirical routing screen and the helium-first agreement veto. The original hybrid route is retained only for historical comparisons.

## Frozen policy

The [configuration](joint_freeze.json) was fixed before stress scoring. It carries forward the earlier S/N limits, velocity range, atmosphere boundaries and development-derived reduced χ² ceiling. The ceiling was originally derived for helium-first, so its calibration for the joint objective remains uncertain. No new numerical thresholds were fitted. The runs used only synthetic flux and the existing three development noise donors.

The first applicable flag wins. A missing grid or unavailable fit prevents estimation. For completed fits, reject missing or low g-band S/N (below 198.01 for fitted Teff under 26,000 K, otherwise below 127.64), then |RV| at 200 km/s, then a temperature or gravity endpoint on its atmosphere slice, then nonfinite or excessive reduced χ² (above 41.319287297429234). The 0.30 dex absolute-error criterion is used only for evaluation.

## Recovery

Coverage counts returned pairs divided by trials. False passes are returned gravities with absolute error above 0.30 dex. The final column counts withheld gravities that met the tolerance. The MAEs use returned labels.

| Injections | Returned / trials | Coverage | False passes | Teff MAE (K) | log g MAE (dex) | Rejected within tolerance / rejected |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| On-grid, both line lists | 1,440 / 2,448 | 58.8% | 0 | 0 | 0.000 | 1,008 / 1,008 |
| Off-grid, both line lists | 2,505 / 3,120 | 80.3% | 0 | 1,095 | 0.109 | 615 / 615 |
| Development analog | 48 / 48 | 100% | 0 | 405 | 0.101 | 0 / 0 |
| Solar controls | 48 / 48 | 100% | 0 | 0 | 0.000 | 0 / 0 |
| Rotation | 187 / 192 | 97.4% | 0 | 283 | 0.005 | 5 / 5 |
| Residual RV | 192 / 288 | 66.7% | 0 | 0 | 0.000 | 96 / 96 |
| Continuum | 24 / 192 | 12.5% | 0 | 1,292 | 0.083 | 150 / 168 |
| Helium | 96 / 96 | 100% | 0 | 125 | 0.016 | 0 / 0 |
| Metals | 96 / 96 | 100% | 0 | 219 | 0.005 | 0 / 0 |
| Combined | 102 / 384 | 26.6% | 5 | 2,382 | 0.174 | 268 / 282 |

### Primary flags across all 6,912 trials

| Flag | Rejected | Within 0.30 dex | Above 0.30 dex |
| --- | ---: | ---: | ---: |
| Atmosphere boundary | 1,747 | 1,743 | 4 |
| Velocity boundary | 96 | 96 | 0 |
| Residual limit | 331 | 303 | 28 |
| S/N or unavailable | 0 | 0 | 0 |
| Total | 2,174 | 2,142 | 32 |

All on-grid boundary flags came from injected edge nodes. All off-grid rejections also reached an atmosphere boundary. In the continuum test, 42 of 45 atmosphere flags and 108 of 123 residual flags were within tolerance. In the combined test these figures were 73 of 74 and 195 of 208 respectively. See [flags by test](joint_flags.csv), [summary](joint_summary.csv) and [raw and accepted fits](joint_trials.csv).

## Stress design and limitations

Eight fixed solar BSTAR2006 atmospheres span 16,000–30,000 K and log g 2.50–3.50. Each condition has three development S/N profiles and two draws, paired across perturbations. The control uses 100 km/s projected rotation and zero residual velocity. SYNSPEC 54 reproduced all eight archived solar spectra byte for byte. The abundance experiments used ICHEMC and unit 56 to scale helium alone or elements 3–30 together by 0.5 or 2 relative to the reference abundances. These are line-formation perturbations at fixed atmospheric structure. Every altered synthesis differed from its solar control.

Rotation tests use 50, 150, 275 and 425 km/s before detector sampling. All five rotation rejections occurred at 425 km/s, outside the fitted rotation library. The velocity tests recovered all ±87.5 and ±162.5 km/s cases within gravity tolerance and rejected every ±225 km/s case. The continuum test multiplies the noiseless spectrum by a sinusoidal ripple of period 160 Å at signed amplitudes ±2% and ±5% before noise and normalization. It returned 24 of 96 at 2% and zero of 96 at 5%.

The combined cases pair 275 km/s rotation with each abundance variant and either (+87.5 km/s, +2%) or (−87.5 km/s, −2%). The signs are paired, so the two effects cannot be separated in this subset. Five false passes represent 1.30% of combined trials and 4.90% of their returned estimates. All five used the lowest S/N donor (199.26), four with half metals and one with half helium. Their gravity errors ranged from −1.00 to +0.50 dex. The selected conditions and shared noise draws limit population-level interpretation.

## Reproduction

From the experiment directory run the WSL synthesis with the archived inputs under `~/tlusty/original-linelist-validation` and the existing `~/tlusty/tl208-s54` installation. Then run the Windows scoring script. The script checks the frozen release artifact and compares a sample of batched fits against direct grid fits.

```powershell
wsl.exe -d Ubuntu -- python3 /mnt/c/Users/yoboy/Desktop/SDSS-research-paper/experiment/synthesize_joint_stress.py
$env:OPENBLAS_NUM_THREADS = "1"
$gridDir = "$env:LOCALAPPDATA/TLUSTY-grids"
./.venv/Scripts/python.exe joint_stress.py --grid "$gridDir/gravity-release-r1800.npz" --alternate-grid "$gridDir/native-r1800.npz"
```
