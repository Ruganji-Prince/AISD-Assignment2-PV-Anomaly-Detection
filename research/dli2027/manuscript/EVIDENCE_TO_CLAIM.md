# Evidence-to-claim audit

Review date: 18 December 2026. Scope: saved experiment receipts, source code, historical documentation and manuscript generation. No fitting, prediction or threshold search was rerun.

## Reproducibility

Run `python -S verify_results.py` from the research directory. All six local artifact SHA-256 hashes and sizes, freeze hash, validation/TEST support, class precision/recall/F1 and their macro-F1, frozen thresholds and benchmark counts pass. The raw data SHA-256 is 717278fdc338bf6713293c0495421a8be9ea02a0b64144e86e957a531edecb8a. The production RF SHA-256 is 55b0e94d86f548b14444182de977f521e4ab79e7d92b339190b45ed23bd5ccdb. Neither was changed.

| Model | B13 macro-F1 | TEST macro-F1 | B13 min hardware recall | p95 ms | MiB |
|---|---:|---:|---:|---:|---:|
| LR | .588554 | .638477 | .980519 | .603650 | .001577 |
| RF | .964072 | .952140 | .958265 | 53.534100 | 8.141055 |
| LightGBM | .771175 | .894224 | .337662 | .352315 | 1.642821 |
| ANN | .950331 | .971848 | .978723 | .679125 | .002460 |
| CNN | .945276 | .959547 | .984452 | .653365 | .003451 |
| AdaBoost | .894224 | .813028 | .931818 | 14.859030 | .058561 |

Predictive eligibility requires B13 macro-F1 >= .80 and each hardware subtype recall >= .90. RF, ANN, CNN and AdaBoost qualify. RF is highest. ANN and CNN meet the additional p95 <= 10 ms and size <= 10 MiB criteria; ANN has the higher validation macro-F1. ANN's retrospective TEST lead is descriptive. ANN gives up 0.0137403 validation macro-F1 relative to RF, with approximately 79-fold lower measured p95 on this host. Resource criteria were committed before retrospective TEST reporting. The resource benchmark was recorded after TEST predictions, with ranking based on validation and resource measurements.

## Hardware alert verification

B14 hardware/nonhardware counts 3,568/29,828; TEST counts 7,041/139,420. Recall equals TP/(TP+FN), FPR equals FP/nonhardware. Exact cutoffs are stored in freeze.json and copied into final.json.

| Model | Cutoff (rounded) | B14 TP/FN/FP | TEST TP/FN/FP |
|---|---:|---|---|
| LR | .999973 | 680/2888/297 | 1323/5718/567 |
| RF | .497629 | 3568/0/96 | 7033/8/152 |
| LightGBM | .681027 | 3568/0/78 | 6905/136/109 |
| ANN | .625469 | 3568/0/68 | 7039/2/129 |
| CNN | .689327 | 3568/0/79 | 7041/0/146 |
| AdaBoost | .596329 | 3427/141/103 | 6195/846/206 |

Every B14 FPR is <= .01. Argmax subtype classification and summed-probability binary alerts are distinct decisions. RF normal-to-shade errors = 6,134; ANN = 2,733; CNN = 4,426, each out of 124,512 normal TEST rows. RF short-to-degradation = 0; LightGBM = 715; AdaBoost = 663. See confusion_counts.csv and the per-model JSON files. These counts describe source rows, not independent events.

## Claim provenance

| Manuscript claim | Evidence | Verification |
|---|---|---|
| 1,373,798 rows; per-class 1,162,931/5,999/10,371/6,024/188,473 | Original dataset audit and archived class distribution, counts.tex | Counts sum to total; three hardware classes each <1% |
| TRAIN 1,006,129; reserved validation 116,977; TEST 146,461; omitted 104,231 | freeze.json ranges, experiment.py, split.tex | Counts sum to released population; B13 32,800 + B14 33,396 + internal unused 50,781 = 116,977 |
| Four raw channels; offline irradiance segmentation | experiment.py, freeze.json channels | Inference channel list, TRAIN-only transform fitting; offline block construction uses irradiance |
| Six selected configurations and trial selection | freeze.json models/config/trials; experiment.py | Selected settings and neural epoch histories; unequal bounded searches |
| Validation, retrospective TEST, per-class scores, confusion matrices, AP | freeze.json, final.json, summary.csv, per_class.csv, confusion_counts.csv | Confusion-derived quantities reproduced; AP checked against saved summaries |
| Alert thresholds and reported B14/TEST recall/FPR | freeze.json threshold_validation, final.json test_alert, alerts.csv | Threshold equality and count arithmetic; all B14 FPR satisfy cap |
| p50/p95, number of warmups/calls, bytes | final.json benchmark, experiment.py, model artifacts | Benchmark summaries checked, artifact bytes verified; each model 100 warmups and 2,000 single-record calls |
| Historical LR F6, RF E4, LightGBM E4 scores, thresholds and sizes | archived assignment evidence and research evidence inventory | Earlier representations and environment kept distinct |
| Original TEST exposure | final.json prior_test_exposure; historical reports | Retrospective label retained throughout |
| Literature and geographic claims | CITATION_AUDIT.md | Bibliographic and publicly available substantive source checks |

Raw probability arrays and individual timing samples are not available in the saved receipts. Therefore AP, empirical threshold optimality and latency quantiles cannot be independently recomputed from arrays; the review checks their persisted values and the algorithms producing them. No independent event-level uncertainty or cross-installation estimate is available. Timing includes input transformation and probability prediction, excludes model loading and transport, and uses the recorded CPU/software environment. The native LightGBM call differs from the other prediction paths.

The generated figures and tables derive from unchanged receipts, except the historical and dataset description values taken from the prior evidence. No experimental results were modified.
