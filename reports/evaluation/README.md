# Scientific evaluation and reproducibility

This self-contained package preserves the project's scientific evaluation reports, measured evidence, figures, frozen protocols and executable reproduction tools. It was relocated from the former top-level `technical_evaluation/` directory without changing dataset populations, fitted models, statistics or experimental conclusions. Keeping the evidence layout together avoids rewriting scientific processing logic or adding dependencies to production inference.

## Reports and evidence

- [Technical evaluation report](Technical_Evaluation_Report.md), [limitations](Limitations_and_Risks.md) and [requirement traceability](Rubric_Compliance_Matrix.md).
- [Class-specific TRAIN measurement distributions](PV_Class_Measurement_Ranges.md) and [full-precision CSV](PV_Class_Measurement_Ranges.csv).
- [Historical replay selection](PV_Replay_Selection_Method.md) and [original 150-observation verification receipt](PV_Replay_Verification.json).
- [Refinement report](refinement/Final_Report.md), [recorded results](refinement/results), [scientific evidence](evidence) and [figures](figures).
- [Detailed reproduction guide](Reproduction_Guide.md), [technical explanations](defense/Technical_Defense_Guide.md) and [current project overview](../../README.md).

## Current read-only verification

From repository root, using Python 3.14.10 and the unchanged [dependency pins](requirements.txt):

```sh
python -B -m reports.evaluation.relocation
python -B -m reports.evaluation.class_measurement_ranges --check
python -B -m reports.evaluation.prepare_pv_replay --check --tests
```

The relocation check verifies every pre-move tracked artifact against the reviewed [relocation manifest](Relocation_Manifest.json). Statistics are recalculated from frozen TRAIN only. Replay checks reproduce the deterministic selection and all 150 original-model predictions, retain every disagreement, and make no network calls or writes to published evidence. These checks do not retrain the model or establish independent accuracy.

## Historical records and path resolution

Original JSON receipts, CSV evidence, figures, dependency pins and frozen ledgers remain byte-identical. Their recorded commands, old `technical_evaluation/` paths, hashes, deployment identifiers and execution dates are historical metadata, not current file locations. The [path resolver](relocation.py) translates that single historical directory prefix during verification; no compatibility directory, symlink or duplicate evidence is created at repository root.

Python entry points now use `reports.evaluation` rather than the historical module namespace. Markdown links and CI input paths follow the relocation. Markdown report text changes are limited to navigation and command paths; numerical results and scientific meaning are preserved. The manifest records source and destination hashes, including the files whose path references required edits.

Earlier whole-tree audit commands describe their dated baselines and can reject later approved engineering changes. Their frozen receipts remain preserved; current supported checks are listed above and in the root README. Expensive model reconstruction, notebook execution and cloud benchmarks remain separate opt-ins and were not repeated for this relocation.

Historical TEST exposure, absence of timestamps/external sites, simulated robustness assumptions and unmet resource targets remain explicit in the scientific reports. Selected TRAIN replay agreement is not independent accuracy. Original source attribution and licenses remain at their established locations.
