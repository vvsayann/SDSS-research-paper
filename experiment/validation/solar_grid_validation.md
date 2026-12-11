# Solar TLUSTY grid validation

## Executables and templates

Ubuntu under WSL identified TLUSTY 208 and SYNSPEC 54 as ELF 64-bit x86-64 executables. The bundled 35,000 K hydrogen–helium TLUSTY case completed its LTE and two NLTE stages. Its final atmosphere agreed with the bundled reference to a maximum relative difference of 1.33 × 10⁻⁶ across 3,012 numeric values. The bundled SYNSPEC B-star case reproduced the reference spectrum byte for byte.

I verified the ZIP CRCs of the solar atmosphere inputs (`.5`, `.7`, and `.nst`) for 163 BSTAR2006 and 69 OSTAR2002 models from the PRISMAS mirror. The WSL synthesis ran SYNSPEC 54 over 3,850–6,850 Å using the archived model atoms and the original `gfTLUSTYALL` optical line list. The compiled grid uses 216 unique solar atmospheres, choosing BSTAR2006 through 30,000 K and OSTAR2002 above it. The compiler converted air wavelengths to vacuum, applied an instrumental profile at R = 1,800, and included rotations of 0, 100, 200 and 350 km/s. [PRISMAS mirror](https://github.com/DGalanDieguez/PRISMAS#6-linelists-and-atomic-data-configuration) · [BSTAR2006](https://arxiv.org/abs/astro-ph/0611891) · [OSTAR2002](https://arxiv.org/abs/astro-ph/0210157)

## Benchmark and routing

The four frozen low-gravity stars have a grid-fit log g mean absolute error of 0.475 dex, compared with 0.919 dex for AstroSLAM. The fits to the two stars missed by the existing input gate overshot their Guo labels by 0.75 and 0.55 dex. The sensitivity run using the `gfATO` line list bundled with TLUSTY 208 gave a mean error of 0.663 dex. For 469009030, both grid fits gave 3.50 versus the independent IACOB gravity of 3.04. [Real-star benchmark](tlusty_native_benchmark.csv) · [IACOB high-resolution analysis](https://cdsarc.cds.unistra.fr/viz-bin/cat/J/A%2BA/687/A228)

The empirical screen uses normalized Balmer core and wing depths and helium line depths. It was calibrated on the separate 48-star LAMOST coverage sample using five-fold stratified cross-validation and a threshold based on the 90th percentile of out-of-fold scores for stars with published log g of at least 3.25. It flagged 8 of 19 low-gravity stars and 3 of 29 other stars out of fold. On the ten frozen stars it routed both low-gravity visits the PCA gate had accepted and also flagged one of the six comparison stars. The prediction path withheld estimates when the empirical screen indicated low gravity and the physical fit disagreed.

## Archive and repeat visits

The DR7 v1.3 mirror supplied all 48 coverage and 91 missing repeat FITS files. Cache indexing verified the requested FITS ObsIDs. AstroSLAM fit 48 of 48 coverage visits, with mean absolute errors of 3,745 K and 0.433 dex against Guo. [Coverage results](independent_regions.csv) · [LAMOST DR7](https://dr7.lamost.org/)

The repeat run fit all 96 requested visits. The precision calculation uses distinct nights and a consistent FITS designation within each target. It measures within-star scatter without training controls. For all finite fits it gave 990 K and 0.128 dex across 21 stars and 49 nights. Among visits passing the existing input gate it gave 1,045 K and 0.138 dex across 18 stars and 42 nights. [Repeat visit rows](repeat_campaign.csv) · [Repeat precision](repeat_campaign_precision.csv)

## Independent calibration check

The cross-match searched 449 unique northern IACOB and published B-star positions against Xiang et al.'s HotPayne DR6 table. It used a 2-arcsecond positional match and selected the highest g-band S/N label per target. Eight stars matched. The corrected temperature MAE decreased from 3,272 K to 1,840 K and gravity MAE decreased from 0.476 dex to 0.456 dex. Six stars received a clamped endpoint correction because their raw temperatures were outside the calibration range. The remaining two stars provide limited evidence for the correction within its fitted range. The CSV records which sources report rotation-corrected gravity. [Per-star labels](label_calibration_independent.csv) · [HotPayne DR6](https://vizier.cfa.harvard.edu/viz-bin/VizieR-3?-source=J%2FA%2BA%2F662%2FA66) · [IACOB O-star labels](https://cdsarc.cds.unistra.fr/viz-bin/cat/J/A+A/638/A157) · [IACOB B-star labels](https://cdsarc.cds.unistra.fr/viz-bin/cat/J/A%2BA/687/A228)

## Uncertainties and luminosity

Ensemble errors and luminosity remain deferred pending stronger physical-fit and calibration results. A Gaia distance gives a bolometric luminosity when paired with extinction-corrected bolometric flux. A radius from an independent constraint also gives a luminosity when paired with Teff. [Bolometric luminosity calculation](https://academic.oup.com/mnras/article/493/2/2377/5771406)
