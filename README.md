# Resource-Efficient and Explainable PV Anomaly Detection

**[Open the application](https://pv-anomaly-detection-prince-r-k.vercel.app)** | [Azure inference API](https://pv-anomaly-detection.wittygrass-37610045.francecentral.azurecontainerapps.io)

A research system for five-class photovoltaic operating-state classification under sparse sensing constraints. The project combines an audited preprocessing workflow, retrospective model comparison, and a static web application that submits four electrical measurements to the preserved Random Forest E4 model on Azure.

## Problem statement and objectives

The objective is to compare predictive performance, physical measurement requirements, interpretability and computational cost. Natural building shade is treated as an environmental operating condition rather than hardware failure. The deployed application demonstrates original-model inference; hosting does not establish field reliability or independent generalization.

## Dataset and operating classes

**Task Type: Multiclass Classification.** The [original dataset](https://github.com/clayton-h-costa/pv_fault_dataset), pinned at `e9ed8ad8072dcb3ffc643b0f3604219798708551`, accompanies [Lazzaretti et al. (2020)](https://doi.org/10.3390/s20174688).

| Property | Description |
| --- | --- |
| Initial N × P | 1,373,798 × 7 |
| Predictors | vdc1, vdc2 (V); idc1, idc2 (A); irr (W/m²); pvt (°C) |
| Target | f_nv, a nominal label; integer codes are neither ordinal nor continuous |
| Source | Released MAT vectors exported to an immutable CSV in original source order |

| Label | Operating class |
| ---: | --- |
| 0 | Normal operation |
| 1 | Short circuit |
| 2 | Resistive degradation |
| 3 | Open circuit |
| 4 | Natural building shade |

The source describes DC RMS electrical quantities calculated every second, one-second irradiance/temperature averages and a 16-day experiment. Released MAT/CSV files contain no timestamps. Absolute acquisition times and uninterrupted one-second spacing cannot be reconstructed; row order denotes source position. The 16 signal-defined blocks are not verified days, sessions or hours.

[Raw CSV](data/raw/pv_fault_dataset.csv) | [Source and conversion provenance](data/raw/README.md) | [Variable inventory](phase1_strategy/Variable_Inventory.csv) | [Source license](phase1_strategy/PRIMARY_SOURCE_LICENSE.txt)

![First ten raw observations](figures/raw_dataset_preview.png)

Preview of the raw photovoltaic monitoring dataset. First ten observations in exported source order. All ten have f_nv = 0.

## System architecture

```mermaid
flowchart LR
    B[Browser: validation and visualization] --> V[Vercel static HTML/CSS/JavaScript]
    B -->|HTTPS: four electrical measurements| A[Azure Container Apps: FastAPI]
    A --> M[Original fitted RF E4 pipeline]
    M -->|Five-class prediction| A
    A -->|JSON response| B
```

The browser loads static assets from Vercel and sends prediction requests directly to Azure. Four physical channels—vdc1, vdc2, idc1 and idc2—produce eight mathematical model inputs: four imputed measurements and four retained missingness indicators. Irradiance, temperature, target labels, timestamps and source indices are not inference inputs. Client-side checks and charts do not perform classification. No model files, Python runtime or inference functions are deployed on Vercel.

| Current production component | Verified identity |
| --- | --- |
| Vercel deployment | `dpl_2vL2km2fbH8GYrppVnXtXh3zysZG` |
| Azure revision | `pv-anomaly-detection--cors-replay-20261128` |
| Immutable image digest | `sha256:8c233e77ec370131f44670fcaf812a5aa27a79f7ca56bb8b7eff1beebc9cd946` |
| RF E4 model SHA-256 | `55b0e94d86f548b14444182de977f521e4ab79e7d92b339190b45ed23bd5ccdb` |
| Azure allocation | Linux Consumption, 0.5 vCPU, 1 GiB, minimum 0 / maximum 1 replicas, HTTPS port 8000 |

[API contract](deployment/decoupled/API_Contract.md) | [Current production evidence and rollback](docs/replay-preview/production-release/README.md) | [Container provenance](deployment/azure/Container_Provenance.json)

## Data preprocessing and feature engineering

The export contains zero conventional missing cells and 1,373,798 complete rows; this does not identify MCAR/MAR/MNAR or prove uninterrupted monitoring. The 62 paired irr/pvt zeros remain observed suspicious values rather than confirmed missingness. The single irradiance value of −0.0381 W/m² follows the existing −1 ≤ irr < 0 clamp convention; valid negative Celsius values remain unchanged. No automatic statistical outlier deletion or capping is applied.

Quality handling, contingency median imputation, scaling and missingness indicators are fitted on TRAIN only. Logistic Regression uses StandardScaler; tree models retain native-scale inputs. Physical-derived features are documented for the corresponding candidate, not silently added to RF E4. The irradiance-qualified subset contains 515,958 observations, but low-irradiance rows are retained rather than filtered to force agreement with literature counts.

| Partition | Half-open source positions | N |
| --- | --- | ---: |
| TRAIN | [0, 1006129) | 1,006,129 |
| VALIDATION | [1056990, 1173967) | 116,977 |
| TEST | [1227337, 1373798) | 146,461 |

The frozen split excludes 104,231 separator positions. The separator criterion is irr < 100 W/m² for at least 3,600 consecutive source positions, not a verified hour. Block 13 is used for model/settings selection and block 14 for the archived hardware-alert threshold. No naive random row split is introduced. Five TRAIN predictor pairs have |r| ≥ 0.85 and five VIF values exceed 10; dependence is assessed with physical interpretation and ablation evidence rather than automatic deletion. Exploratory PCA is mathematical reduction, not physical sensor reduction.

[Approved Phase 1 report](phase1_strategy/Phase1_Strategy_Report.pdf) | [Executed preprocessing notebook](phase2_implementation/notebooks/Phase2_Preprocessing_Implementation.ipynb) | [Assignment 3 preprocessing report](phase2_implementation/reports/Assignment3_Phase2.pdf) | [Eight diagnostics](phase2_implementation/preprocessing_diagnostics/README.md) | [Preprocessing reproduction](phase2_implementation/Reproduction_Guide.md)

## Model training, comparison and selection

The recovered original candidates are Logistic Regression F6, Random Forest E4 and LightGBM E4. All 21 archived sensor/family configurations were compared on validation block 13. RF E4 was the only evaluated configuration meeting the four archived validation sensing/performance constraints; separate size and latency targets were not met. This is not a globally minimum-sensor claim.

The preserved RF has 100 trees, max_depth=10, min_samples_leaf=20, max_features=sqrt, seed 42, n_jobs=2 and TRAIN-balanced class weights. Fitted preprocessing and original model bytes are unchanged. Later public reconstructions and experimental calibration are separate artifacts, not replacements for the production model.

[Model-selection protocol and report](reports/Model_Selection_and_Deployment.md) | [Reproduction evidence](reports/model_verification.json) | [Validation sensor comparisons](phase2_implementation/stage2/evidence/sensor_ablation_validation.csv) | [Model provenance](models/rf_e4/provenance.json)

## Experimental results and evaluation metrics

**VALIDATION block 13 only: 32,800 observations; model selection.**

| Model | Physical / mathematical inputs | Macro precision | Macro recall | Macro-F1 | Macro AP |
| --- | --- | --- | --- | --- | --- |
| LR__F6 | 6 / 12 | 0.872022940 | 0.927024112 | 0.893869804 | 0.942431868 |
| RF__E4 | 4 / 8 | 0.955450596 | 0.962811690 | 0.956297122 | 0.989740014 |
| LightGBM__E4 | 4 / 13 | 0.908327034 | 0.866445735 | 0.855657128 | 0.991518322 |

**Retrospective TEST reporting only: 146,461 observations; prior exposure disclosed.**

| Model | Physical / mathematical inputs | Macro precision | Macro recall | Macro-F1 | Macro AP |
| --- | --- | --- | --- | --- | --- |
| LR__F6 | 6 / 12 | 0.889885493 | 0.912349415 | 0.898389062 | 0.917422666 |
| RF__E4 | 4 / 8 | 0.926440050 | 0.985651058 | 0.950481150 | 0.976218899 |
| LightGBM__E4 | 4 / 13 | 0.940383125 | 0.896340685 | 0.902137434 | 0.993577665 |

Historical TEST had already been inspected. These results are retrospective, not pristine independent or prospective generalization estimates. TRAIN predictive scores are not invented. Macro precision, recall, F1 and average precision are distinct measures; aggregate scores do not replace class-specific error analysis. LightGBM TEST short-circuit recall is .499364676 despite high aggregate hardware-alert recall.

RF E4 archived p95 latency is 36.808295 ms and artifact size is 11.665363312 MiB; both exceed the separate 10 ms / 10 MiB targets. Archived model timing, server timing and network latency are different quantities. [RF confusion matrix](phase2_implementation/stage3/figures/test_confusion_RF__E4.png) | [Resource comparisons](phase2_implementation/stage3/evidence/final_candidate_comparison.csv) | [Measured cloud comparison](deployment/azure/Cloud_Comparison.md)

## Explainability and class-specific electrical patterns

Permutation importance and native LightGBM Tree SHAP use a fixed balanced validation sample; vdc2 has the largest mean permutation loss for each frozen candidate. These predictive associations do not establish causality. Descriptive mutual information, model explanations and observed class distributions have different purposes.

The following intervals are the observed TRAIN P5–P95 marginal ranges, rounded to four decimals; these are not guaranteed classification thresholds, safety limits or Random Forest decision boundaries. Joint voltage/current patterns and channel imbalances matter, and class distributions overlap.

| Source class | TRAIN N | vdc1 P5–P95 (V) | vdc2 P5–P95 (V) | idc1 P5–P95 (A) | idc2 P5–P95 (A) |
| --- | ---: | --- | --- | --- | --- |
| 0 — Normal operation | 844,805 | 0.4668–292.5700 | 0.4250–290.0140 | 0.0510–8.2122 | 0.0064–7.8652 |
| 1 — Short circuit | 1,226 | 258.7753–267.7080 | 200.5577–209.1983 | 8.7727–9.4214 | 8.4549–9.1426 |
| 2 — Resistive degradation | 5,695 | 246.8404–267.2385 | 227.2595–258.5468 | 7.8330–9.3198 | 6.6115–8.8145 |
| 3 — Open circuit | 1,204 | 1.6395–266.8979 | 2.1527–273.0028 | 0.1015–9.1426 | 0.0432–9.0932 |
| 4 — Natural building shade | 153,199 | 258.3207–320.4700 | 242.9450–348.6480 | 0.4538–7.2223 | 0.0994–6.1335 |

[Complete class statistics and joint-pattern analysis](reports/evaluation/PV_Class_Measurement_Ranges.md) | [Full-precision CSV](reports/evaluation/PV_Class_Measurement_Ranges.csv) | [Deterministic analysis script](reports/evaluation/class_measurement_ranges.py)

## Web application and inference modes

The four-step interface covers PV Measurements, PV Scenarios, Graphical Analysis and Model Assessment. Keyboard navigation, responsive layouts, input validation, loading/error states and actual-class explanations are retained.

- **Manual Inference:** enter four finite nonnegative measurements or load a recorded example, then explicitly submit. Example loading fills inputs only; actual model output can disagree with the source label. Out-of-TRAIN-range inputs produce warnings rather than silent clipping.
- **Automatic Monitoring Demo:** replay actual TRAIN observations from the frozen 150-record selection, with 30 source observations per class. Each session stops after 25 observations and waits approximately five seconds after inference completes before advancing. Pause, Restart, mode switching and hidden-tab handling stop pending browser work and invalidate stale responses. Source labels remain separate from predictions.

The full selected TRAIN pool has 137/150 agreements (91.33%) and 13 retained disagreements. This is **selected TRAIN-subset agreement, not independent accuracy**. Replay is reordered historical data, not a live sensor stream or continuous chronological recording. The five original TEST-derived reference fixtures establish serving parity only. Synthetic scenario inputs are illustrative and can disagree with the returned class; no desired prediction is substituted. Class 4 remains environmental shade. No calibrated confidence percentage or confirmed physical diagnosis is supplied.

[Web setup and interface documentation](web/README.md) | [Replay selection method](reports/evaluation/PV_Replay_Selection_Method.md) | [Replay provenance](reports/evaluation/PV_Replay_Verification.json) | [Five original reference cases](deployment/example_cases.json)

## Installation and reproducibility

Run from repository root with Python 3.14.10, Git and Node available. Original training used Python 3.14.7; runtime compatibility is recorded separately. Only the trusted supplied pickle is supported; arbitrary pickle replacement is unsafe.

```sh
python -m venv .venv
# Activate the environment: Windows PowerShell .\.venv\Scripts\Activate.ps1
# Linux/macOS: source .venv/bin/activate
python -m pip install -r reports/evaluation/requirements.txt
python -B -m src.inference.cli --input deployment/example_input.json
python -m uvicorn web.app:app --host 127.0.0.1 --port 8000
```

The local FastAPI application provides an offline inference option. For the separately hosted static frontend, build to a fresh destination:

```sh
python -m frontend.build --output .cache/static-release/.vercel/output --manifest .cache/static-release-manifest.json
```

The build includes exactly eleven allowlisted files, including the curated replay fixture. It defaults to the approved Azure API; arbitrary preview origins require explicit CORS approval. Source builds remain fail-closed. Full preprocessing execution rewrites notebook outputs and receipts and should run only in a disposable clone, not over approved scientific artifacts.

The scientific reproduction package is organized under `reports/evaluation/`, alongside its reports and evidence. Application code remains in `src/`, `web/` and `frontend/`; the production runtime does not import the evaluation package. Historical receipts retain their original paths, resolved by the documented relocation checker.

```sh
python -B -m reports.evaluation.relocation
python -B -m reports.evaluation.class_measurement_ranges --check
python -B -m reports.evaluation.prepare_pv_replay --check --tests
```

[Detailed environment and reproduction guide](reports/evaluation/Reproduction_Guide.md) | [Preprocessing reproduction](phase2_implementation/Reproduction_Guide.md) | [Runtime lock](web/requirements.lock)

## Testing and deployment

```sh
python -B -m unittest reports.evaluation.tests reports.evaluation.refinement.tests deployment.azure.test_context deployment.azure.test_deployment deployment.decoupled.test_backend deployment.decoupled.test_frontend
python -B -m unittest discover -s web/tests
python -B -m unittest discover -s tests
node --test web/tests-browser/replay.test.mjs
```

The verified production release passed 53 Python tests, 14 Node tests, five manual classes and 25 genuine Azure replay observations. Four source/model disagreements remained visible. Production was released by promoting the tested static output; all served asset hashes matched the preview. Current deployment evidence is dated and distinct from earlier engineering checkpoints.

[Production verification and screenshots](docs/replay-preview/production-release/README.md) | [API contract](deployment/decoupled/API_Contract.md) | [Security controls](deployment/decoupled/Security_Verification.md) | [Startup handling](deployment/decoupled/Cold_Start_Handling.md) | [Cost analysis](deployment/azure/Cost_Analysis.md)

## Limitations and future work

Historical TEST exposure, a single experimental study, rare-fault concentration and absent timestamps limit generalization claims. Induced faults, simulated noise/dropout and selected TRAIN demonstrations are not independent field validation. Missing-channel experiments do not mean the deployed API accepts absent electrical channels. Prospective multi-site evaluation, trustworthy timestamps, calibration/safety review, operational monitoring and distributed abuse controls remain future work.

Azure scales to zero. A historical zero-to-running request took 56.94 seconds; startup polling is bounded at 120 seconds and normal prediction requests at 60 seconds. No always-on SLA, scheduled warming or industrial safety certification is claimed. The original model-size and complete-path latency targets remain unmet. Cost estimates depend on allocated activity and shared grants; delayed billing evidence does not establish zero charges or remaining student credit. Accessibility checks are sampled, not exhaustive assistive-technology certification.

## References and important supporting documents

- Lazzaretti et al. (2020), [dataset-associated paper](https://doi.org/10.3390/s20174688), [original release](https://github.com/clayton-h-costa/pv_fault_dataset), [source README](phase1_strategy/PRIMARY_SOURCE_README.md) and [license](phase1_strategy/PRIMARY_SOURCE_LICENSE.txt).
- [Phase 1 strategy and audit evidence](phase1_strategy/Supporting_Evidence_Index.md).
- [Assignment 3 preprocessing report](phase2_implementation/reports/Assignment3_Phase2.pdf), [strategy versus implementation](phase2_implementation/compliance/Strategy_vs_Reality.md) and [reproduction guide](phase2_implementation/Reproduction_Guide.md).
- [Model-selection report and methodological references](reports/Model_Selection_and_Deployment.md), [recovery manifest](reports/Recovery_Manifest.json) and [historical methodology disclosure](phase2_implementation/stage3/Methodology_Disclosure.md).
- [Technical evaluation report](reports/evaluation/Technical_Evaluation_Report.md) and [limitations](reports/evaluation/Limitations_and_Risks.md). These are dated scientific/engineering records, not statements of the current deployment state.

Original authorship, source attribution, citations and Git history remain intact. The protected submission tag `submission-ready-20261124` remains unchanged. Dated historical deployment IDs and verification receipts are preserved as provenance, not presented as current production identifiers.
