# Controlled E4 experiment

Run with Python 3.14.7 and the pinned environment recorded in requirements.txt.

From repository root:

```sh
python research/dli2027/experiments/check_experiment.py
python research/dli2027/experiments/experiment.py train --data data/raw/pv_fault_dataset.csv --output research/dli2027/results
python research/dli2027/experiments/experiment.py evaluate --data data/raw/pv_fault_dataset.csv --output research/dli2027/results
python research/dli2027/generate_manuscript.py
```

The train stage checks the exact original data digest, uses the frozen TRAIN and blocks 13/14, and writes per-family validation receipts and artifact SHA-256 hashes. All six families use identical four raw electrical measurements; scaling is applied only for LR and neural models. Neural widths and filters and the AdaBoost estimator count are bounded selections. The NumPy CNN convolves a length-four feature vector, not time. Batch-weighted cross-entropy and Adam use float32. The result of synthetic numerical gradient tests and the threshold sentinel check was PASS.

The separate evaluation stage checks all frozen artifact hashes and reports the previously inspected TEST partition. The same block-13 raw rows are used for 100 warmups and 2,000 CPU timings; the model loads outside the timer. Two-thread limits are set before imports.

Large fitted joblib artifacts are excluded from Git by the workspace-specific ignore rule. Keep local artifacts in results/ and regenerate on a fresh output directory using the exact data hash, environment and seed. Trusted joblib artifacts are loaded only via the experiment script. JSON records store artifact hashes, sizes, timing, metric arrays and architecture/trial history. For anonymous review, omit the identifying repository URL and prepare an independent artifact bundle if needed. 

Selection rule prior to TEST: preferred predictive model maximizes block-13 macro-F1 among candidates with macro-F1 >= 0.80 and every hardware-class recall >= 0.90. The secondary resource-constrained model maximizes the same validation score among those candidates satisfying the controlled p95 <= 10 ms and serialized size <= 10 MiB. If none, report no feasible candidate. No selection uses retrospective TEST scores.