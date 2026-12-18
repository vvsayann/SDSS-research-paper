# Matched joint gravity validation

18 December 2026 | `matched-joint-gravity` | Checkpoint `9ea35d8`

The joint estimator completed synthetic stress testing. Its main remaining weakness is the combination of rotation, abundance changes, velocity offsets and continuum errors. Independent observations are still needed to measure performance on real stars.

## Completed work

- Preserved the [LAMOST gravity checkpoint](experiment/validation/gravity_validation.md) at `788d9a6` for comparison.
- Fitted effective temperature and surface gravity together using Balmer and helium lines, including their cores, with local continuum normalization. Failed fits withhold both labels.
- Froze the [quality cuts](experiment/validation/joint_freeze.json) before scoring. The reduced chi-square ceiling came from the earlier helium-first fit. Its suitability for the joint fit remains uncertain.

## Synthetic results

The estimator returned 4,738 pairs from 6,912 trials (68.5%). Five returned gravities exceeded the 0.30 dex error tolerance. All five came from combined perturbations with the lowest signal-to-noise donor.

| Selected trials | Returned / tested | Mean absolute log g error on returns (dex) | Returns above tolerance |
| --- | ---: | ---: | ---: |
| On-grid | 1,440 / 2,448 | 0.000 | 0 |
| Off-grid | 2,505 / 3,120 | 0.109 | 0 |
| Continuum errors alone | 24 / 192 | 0.083 | 0 |
| Combined perturbations | 102 / 384 | 0.174 | 5 |

Continuum errors alone reduced coverage to 12.5%. Of the 168 rejected fits in that group, 150 were within tolerance. The tests reused noise from three development spectra, so these rates cannot establish accuracy across LAMOST.

[Trial data](experiment/validation/joint_trials.csv) | [All subsets](experiment/validation/joint_summary.csv) | [Test design and reproduction](experiment/validation/joint_stress.md)

## Next checks

1. Vary velocity and continuum offsets independently to isolate the five failures.
2. Check the residual ceiling on development data and freeze any revisions before evaluating held-out stars.
3. Report coverage, rejected fits and gravity errors separately for the 15 holdout stars and four frozen benchmarks. Use repeat visits to measure precision.
