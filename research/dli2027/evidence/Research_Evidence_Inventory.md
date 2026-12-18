# Research evidence inventory

Base for the isolated research branch: `177edec062b601e964c50c1284e4ba407802f7c6`, verified by fetching origin/main. Original local main was 4d9db3251fe95fe7a7c7e7f75c5257b75bb86b66 with untracked model comparison, robustness, reporting and submission directories. The new worktree preserves that checkout.

| Artifact in pinned base | SHA-256 |
|---|---|
| data/raw/pv_fault_dataset.csv | 717278fdc338bf6713293c0495421a8be9ea02a0b64144e86e957a531edecb8a |
| models/rf_e4/model.pkl | 55b0e94d86f548b14444182de977f521e4ab79e7d92b339190b45ed23bd5ccdb |
| phase1_strategy/Phase1_Split_Manifest.json | 7677b74f1cd169a77947e70e449daff7cf1f4696348c81bf8ed2cac3074e4731 |
| phase2_implementation/stage2/evidence/sensor_ablation_validation.csv | 172da09e353234aca0d84642770e5299247a7978b3fe095caba5e841706fc151 |
| phase2_implementation/stage3/evidence/final_test_class_metrics.csv | 28c67b6763a95a8d445eec016ad134281d8c3644914f1a5bf0318a2564b78814 |
| phase2_implementation/stage3/evidence/final_hardware_alert_metrics.csv | 7f9bc603ef8ebacd1a2eae3d464cba5ab48a42846f94ea6a13ba39e011563fdc |
| phase2_implementation/stage3/evidence/stage3_protocol.json | 1a7c2af568ecd76d54897c500d40ca84caf6747a690be851780a7b4ba964b65c |

The archive has 1,373,798 rows, raw class counts 1,162,931 / 5,999 / 10,371 / 6,024 / 188,473, and six available columns. Source-position ranges and labels follow the manifest. TRAIN [0,1006129), block 13 [1056990,1089790), block 14 [1140571,1173967), TEST [1227337,1373798). Full reserved validation has 116,977 positions. Two outer omitted separators total 104,231. The original TEST was inspected.

The original predictors are LR F6 (6 raw + 6 indicators, scaling), RF E4 (4 + 4 indicators), LightGBM E4 (4 raw + 5 derived + 4 indicators). Fitting from TRAIN only, seed 42, training medians and balanced class weights. See src/phase2_stage1/models.py, features.py, src/phase2_stage2/models.py, contracts.py, selection.py, resources.py, src/phase2_stage3/common.py, run.py and reports/Model_Selection_and_Deployment.md. The archived benchmark used 100 warm-ups and 2,000 single rows, two threads, original Windows CPU and Python 3.14.7. Stage 3 protocol records original artifact hashes; only the original deployed RF is publicly present as a fitted object. Recovered validation/test/permutation/threshold metrics are in the cited evidence files and reports/model_verification.json.

New research uses four raw E4 inputs for every family, with TRAIN median replacement and TRAIN StandardScaler for LR/ANN/CNN. Historical models are a distinct reference; no archived result is relabeled as a controlled raw-input experiment. All six new models use balanced TRAIN sample weights or weighted loss. Script records validation trial history, frozen artifact hashes and threshold metrics, then a separate retrospective evaluation and shared local benchmark.

## Threshold provenance

src/phase2_stage3/common.py select_threshold and stage3_threshold_selection.json specify combined probabilities for 1,2,3, maximum recall under combined class 0/4 FPR <= .01; ties lower FPR, then higher threshold. Zero-alert sentinel is included. Original thresholds LR F6 .4193821086840833, RF E4 .5913558658757772, LightGBM E4 .13860002397413157. The numeric values are empirical, with source code and CSV above. New models independently use block 14; no original cutoff is transferred.

The existing manuscript auxiliary file confirms Figure 3 (fig:pipeline) and Table 7 (tab:hardware-alert-counts), page 8. The updated manuscript replaces Figure 3's model-input presentation with an explicit representation table. The installed scikit-learn 1.10.0 signature is (estimator=None, *, n_estimators=50, learning_rate=1.0, random_state=None). Its _weight_boosting.py implements discrete SAMME with log((1-error)/error)+log(n_classes-1), multiplied by learning_rate. The six-model experiment passes sample_weight to AdaBoost.fit and does not request an algorithm parameter. Numerical gradient and zero-alert threshold checks passed independently on synthetic data. The original model SHA and raw dataset SHA were checked on the verified base before training.