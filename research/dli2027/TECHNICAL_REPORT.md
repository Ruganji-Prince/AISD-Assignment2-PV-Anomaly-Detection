# Six-model research results and evidence-to-claim audit

All six controlled configurations were fitted on the identical 1,006,129 TRAIN observations using four electrical columns. Block 13 has 32,800 observations, block 14 has 33,396, and the retrospective TEST contains 146,461. The distinct historical representations and production forest remain in the verified base.

| Raw E4 model | Block 13 macro-F1 | TEST macro-F1 | p50 ms | p95 ms | MiB |
|---|---:|---:|---:|---:|---:|
| LR | .588554 | .638477 | .2487 | .6037 | .001577 |
| RF | .964072 | .952140 | 50.1565 | 53.5341 | 8.141055 |
| LightGBM | .771175 | .894224 | .2306 | .3523 | 1.642821 |
| ANN | .950331 | .971848 | .3959 | .6791 | .002460 |
| CNN | .945276 | .959547 | .4215 | .6534 | .003451 |
| AdaBoost | .894224 | .813028 | 12.2585 | 14.8590 | .058561 |

RF, ANN, CNN and AdaBoost pass the predictive criteria on block 13. RF maximizes eligible macro-F1. ANN and CNN also meet both resource limits; ANN maximizes validation macro-F1 among those. The previously inspected TEST results are descriptive and did not select either candidate. ANN has the highest observed retrospective macro-F1.

## Selected architectures

Each pipeline uses four TRAIN-median-imputed raw measurements. LR and neural nets additionally use TRAIN-fitted StandardScaler. There are no missingness flags or engineered inputs in this comparison. The recorded balanced weights are N/(5n_k); neural gradients use weighted cross-entropy.

- LR — L-BFGS, C=1, 2,000 max iterations, seed 42.
- RF — 100 trees, depth 10, minimum leaf 20, sqrt feature sampling, 2 workers, seed 42.
- LightGBM — 150 trees, learning rate .05, depth 6, 31 leaves, minimum child 50, max bin 127, L2 1, deterministic col-wise fit, 2 threads, seed 42.
- ANN — 4–32–5 fully connected ReLU/softmax, 325 parameters, checkpoint epoch 12 of 15. Other candidate had width 16.
- CNN — one feature-axis convolution, 1 input channel, kernel 2, 32 filters, 3 output positions per filter, flatten 96 units to 5 softmax outputs, 581 parameters, checkpoint epoch 14 of 15, alternative 16 filters. The sequence order is vdc1, vdc2, idc1, idc2. No time sequence is assumed.
- Both neural families use batch size 4096, NumPy float32 Adam with learning rate .003, L2 weight coefficient .0001, cap 15 epochs, validation patience 4, seed 42. Numerical gradient checks passed.
- AdaBoost — SAMME from installed sklearn 1.10.0, 40 depth-2 trees, rate .5, seed 42. 20-estimator candidate was also fitted. Weighted training implements the documented multiclass update.

## Error analysis

RF retrospective normal-to-shade errors 6,134; ANN 2,733; CNN 4,426. The original archived RF with indicators had 6,604. LightGBM and AdaBoost classify 715 and 663 short-circuit observations as degradation on retrospective TEST. LR normal recall on block 13 = .0557, even while its minimum hardware subtype recall is .9805. LightGBM short-circuit recall on block 13 = .3377. Six complete confusion matrices on each scored partition and all per-class precision/recall/F1 are recorded in results/confusion_counts.csv and results/per_class.csv. Metrics independently recomputed from the confusion counts passed; probability-based AP uses recorded model outputs.

## Hardware alert

| Model | Frozen block-14 cutoff | Block-14 hardware recall | Retrospective TEST hardware recall | TEST nonhardware FPR |
|---|---:|---:|---:|---:|
| LR | .999973109 | .190583 | .187899 | .004067 |
| RF | .497628582 | 1.000000 | .998864 | .001090 |
| LightGBM | .681027425 | 1.000000 | .980685 | .000782 |
| ANN | .625469246 | 1.000000 | .999716 | .000925 |
| CNN | .689326829 | 1.000000 | 1.000000 | .001047 |
| AdaBoost | .596328764 | .960482 | .879847 | .001478 |

Block-14 FPR was <= .01 for every cutoff; all thresholds were committed in validation freeze commit 23ef080 prior to TEST. The existing paper's Table 7 used earlier fixed thresholds on configurations LR F6, RF E4 and LightGBM E4. The new cutoffs follow the same validation criterion on independently trained raw E4 scores. Numeric cutoffs are derived from data, not copied from literature. LR's threshold has very low hardware recall under the false-alert constraint. CNN has no missed hardware observations at the retrospective threshold, which says nothing about independent incidents or site performance.

## Resource method

Windows 11 build 26100, Intel Core Ultra 7 155H, 22 logical processors. Python 3.14.7, NumPy 2.5.5, pandas 3.1.2, scikit-learn 1.10.0, LightGBM 4.7.0, joblib 1.6.0, two-thread limits. A common seed-42 block-13 sample of 2,000 observations, batch size one, 100 warmups, probability predictions timed with preprocessing and model loading excluded. Pipeline artifact byte size divided by 2^20. LightGBM uses the frozen native Booster prediction routine; other conventional estimators use predict_proba and neural models use their NumPy forward pass. RF costs include Python/joblib backend overhead. This is not a GPU, network, edge or FPGA measurement.

## Claim-to-evidence mapping

| Claim | Record |
|---|---|
| Base and original evidence preserved | evidence/Research_Evidence_Inventory.md; original dataset and RF artifact SHA-256 |
| Full TRAIN and no extra inputs | experiments/experiment.py, results/freeze.json (counts, weights, channels, ranges) |
| Six configurations actually fitted | results/*-validation.json (trials, architecture, elapsed time, selected checkpoint, artifact hashes), local *.joblib |
| Selection pre-TEST | commit 23ef080, results/freeze.json; final.json contains the exact freeze file hash |
| Class-specific scores | results/per_class.csv and confusion_counts.csv; verify_results.py PASS |
| Hardware thresholds | results/alerts.csv, freeze and final receipts; sentinel test passed |
| Common benchmark | results/final.json and summary.csv |
| Literature limitations | literature/IEEE_9668848_Paper_and_Dataset_Review.md, African_PV_Research_Literature_Analysis.md and Literature_Dataset_Comparison.md |

## Open scientific questions

No independent field site, authenticated event identifiers, reliable timestamps or prospective generalization estimates. Class weights were used consistently but not ablated; default family implementations and bounded search budgets differ. The CNN is a feature-axis architectural test; no time sequence or physical convolution interpretation is assumed. No calibrated probability guarantee is available. IEEE record 9668848 remains inaccessible pending the exact PDF. The two earlier Masita and Ye full texts remain unverified beyond publisher material. No external dataset was merged or trained.

The source directory contains the validated source, results and generated anonymous manuscript. Large trained artifacts are intentionally local and ignored for Git transport; reproduction uses the pinned environment, data digest and seed.
