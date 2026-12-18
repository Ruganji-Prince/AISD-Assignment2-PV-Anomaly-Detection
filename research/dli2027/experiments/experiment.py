"""Frozen E4 controlled experiment (train and evaluate are deliberately separate)."""
import argparse
import hashlib
import inspect
import json
import os
import platform
import sys
import time
from pathlib import Path

for key in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS",
            "NUMEXPR_NUM_THREADS"):
    os.environ[key] = "2"

import joblib
import lightgbm as lgb
import numpy as np
import pandas as pd
import sklearn
from sklearn.ensemble import AdaBoostClassifier, RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (average_precision_score, confusion_matrix,
                             precision_recall_fscore_support)
from sklearn.preprocessing import StandardScaler
from sklearn.tree import DecisionTreeClassifier
from threadpoolctl import threadpool_limits

CHANNELS = ["vdc1", "vdc2", "idc1", "idc2"]
RANGES = {"train": (0, 1006129), "validation": (1056990, 1089790),
          "threshold": (1140571, 1173967), "test": (1227337, 1373798)}
EXPECTED_HASH = "717278fdc338bf6713293c0495421a8be9ea02a0b64144e86e957a531edecb8a"
SEED = 42
LABELS = np.arange(5)
FAMILIES = ["LR", "RF", "LightGBM", "ANN", "CNN", "AdaBoost"]


def sha(path):
    with open(path, "rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def write_json(path, data):
    temporary = path.with_suffix(".tmp")
    temporary.write_text(json.dumps(data, indent=2, default=str), encoding="utf8")
    temporary.replace(path)


def load_data(path):
    if sha(path) != EXPECTED_HASH:
        raise ValueError("Raw CSV hash differs from frozen research source")
    frame = pd.read_csv(path, usecols=CHANNELS + ["f_nv"])
    if len(frame) != 1373798:
        raise ValueError("Unexpected record count")
    x = frame[CHANNELS].to_numpy(dtype=np.float32)
    y = frame["f_nv"].to_numpy(dtype=np.int64)
    return x, y


def subset(x, y, name):
    start, end = RANGES[name]
    return x[start:end], y[start:end]


class Pipeline:
    def __init__(self, family, config, median, scaler, model):
        self.family, self.config = family, config
        self.median, self.scaler, self.model = median, scaler, model

    def transform(self, x):
        x = np.where(np.isfinite(x), x, self.median).astype(np.float32)
        if self.scaler is not None:
            x = self.scaler.transform(x).astype(np.float32)
        return x

    def predict_proba(self, x):
        data = self.transform(x)
        if self.family in ("ANN", "CNN"):
            return self.model.predict_proba(data)
        if self.family == "LightGBM":
            return self.model.booster_.predict(data, num_threads=2)
        return self.model.predict_proba(data)


class Neural:
    """Float32 compact ANN or valid 1-D feature-axis CNN, NumPy Adam."""
    def __init__(self, family, width):
        self.family, self.width = family, width
        rng = np.random.default_rng(SEED)
        # Convolution: one input channel, 2 adjacent feature positions, width filters.
        def weight(shape, fan):
            return (rng.normal(size=shape) * np.sqrt(2 / fan)).astype(np.float32)
        if family == "ANN":
            self.params = [weight((4, width), 4), np.zeros(width, np.float32),
                           weight((width, 5), width), np.zeros(5, np.float32)]
        else:
            self.params = [weight((2, width), 2), np.zeros(width, np.float32),
                           weight((3 * width, 5), 3 * width), np.zeros(5, np.float32)]

    def forward(self, x):
        w, b, v, c = self.params
        inputs = x if self.family == "ANN" else np.stack((x[:, :3], x[:, 1:]), axis=-1)
        z = inputs @ w + b
        hidden = np.maximum(z, 0).reshape(len(x), -1)
        logits = hidden @ v + c
        logits -= logits.max(axis=1, keepdims=True)
        probs = np.exp(logits)
        probs /= probs.sum(axis=1, keepdims=True)
        return inputs, z, hidden, probs

    def predict_proba(self, x):
        return np.concatenate([self.forward(x[i:i + 8192])[-1]
                               for i in range(0, len(x), 8192)])

    def gradients(self, x, y, weights):
        inputs, z, hidden, probs = self.forward(x)
        delta = probs.copy()
        delta[np.arange(len(y)), y] -= 1
        delta *= (weights / weights.sum())[:, None]
        w, b, v, c = self.params
        dz = (delta @ v.T).reshape(z.shape) * (z > 0)
        return [inputs.reshape(-1, inputs.shape[-1]).T @ dz.reshape(-1, w.shape[-1]),
                dz.reshape(-1, w.shape[-1]).sum(axis=0),
                hidden.T @ delta, delta.sum(axis=0)]

    def fit(self, x, y, weights, xv, yv, config):
        rng = np.random.default_rng(SEED)
        first = [np.zeros_like(p) for p in self.params]
        second = [np.zeros_like(p) for p in self.params]
        step, best, stale = 0, -1.0, 0
        history = []
        for epoch in range(config["max_epochs"]):
            order = rng.permutation(len(x))
            for offset in range(0, len(x), config["batch_size"]):
                idx = order[offset:offset + config["batch_size"]]
                grads = self.gradients(x[idx], y[idx], weights[idx])
                step += 1
                for j, (p, g) in enumerate(zip(self.params, grads)):
                    if p.ndim == 2:
                        g += config["l2"] * p
                    first[j] = .9 * first[j] + .1 * g
                    second[j] = .999 * second[j] + .001 * g * g
                    p -= config["lr"] * (first[j] / (1 - .9 ** step)) / (
                        np.sqrt(second[j] / (1 - .999 ** step)) + 1e-8)
            score = metrics(yv, self.predict_proba(xv), ranking=False)["macro_f1"]
            history.append({"epoch": epoch + 1, "macro_f1": score})
            print(self.family, self.width, "epoch", epoch + 1, score, flush=True)
            if score > best + 1e-7:
                best = score
                best_params = [p.copy() for p in self.params]
                config["selected_epoch"] = epoch + 1
                stale = 0
            else:
                stale += 1
                if stale >= config["patience"]:
                    break
        self.params = best_params
        config["epochs_run"] = len(history)
        config["parameters"] = sum(p.size for p in self.params)
        return history


def metrics(y, probabilities, ranking=True):
    pred = np.argmax(probabilities, axis=1)
    precision, recall, f1, support = precision_recall_fscore_support(
        y, pred, labels=LABELS, zero_division=0)
    result = {"n": len(y), "macro_f1": float(f1.mean()),
              "macro_precision": float(precision.mean()),
              "macro_recall": float(recall.mean()),
              "class_precision": precision.tolist(), "class_recall": recall.tolist(),
              "class_f1": f1.tolist(), "support": support.tolist(),
              "confusion": confusion_matrix(y, pred, labels=LABELS).tolist()}
    real = np.isin(y, [1, 2, 3])
    detected = np.isin(pred, [1, 2, 3])
    result["hardware_recall_argmax"] = float(detected[real].mean())
    result["nonhardware_fpr_argmax"] = float(detected[~real].mean())
    if ranking:
        result["macro_ap"] = float(np.mean([
            average_precision_score(y == k, probabilities[:, k]) for k in LABELS]))
    return result


def alert_metrics(y, p, threshold):
    real = np.isin(y, [1, 2, 3])
    alert = p[:, 1:4].sum(axis=1, dtype=np.float64) >= threshold
    return {"threshold": float(threshold), "hardware_recall": float(alert[real].mean()),
            "fpr": float(alert[~real].mean()), "tp": int((alert & real).sum()),
            "fn": int((~alert & real).sum()), "fp": int((alert & ~real).sum())}


def choose_threshold(y, p):
    scores = p[:, 1:4].sum(axis=1, dtype=np.float64)
    hardware = np.isin(y, [1, 2, 3])
    order = np.argsort(-scores, kind="stable")
    sorted_scores, sorted_hw = scores[order], hardware[order]
    end = np.r_[np.flatnonzero(sorted_scores[1:] != sorted_scores[:-1]), len(scores)-1]
    tp = np.cumsum(sorted_hw)[end]
    fp = end + 1 - tp
    eligible = np.flatnonzero(fp <= .01 * (~hardware).sum())
    if not len(eligible):
        return float(np.nextafter(float(scores.max()), np.inf))
    i = max(eligible, key=lambda j: (tp[j], -fp[j], sorted_scores[end[j]]))
    if tp[i] == 0:
        return float(np.nextafter(float(scores.max()), np.inf))
    return float(sorted_scores[end[i]])


def candidates(family):
    if family == "LR":
        return [{"C": 1, "solver": "lbfgs", "max_iter": 2000, "random_state": SEED}]
    if family == "RF":
        return [{"n_estimators": 100, "max_depth": 10, "min_samples_leaf": 20,
                 "max_features": "sqrt", "n_jobs": 2, "random_state": SEED}]
    if family == "LightGBM":
        return [{"n_estimators": 150, "learning_rate": .05, "max_depth": 6,
                 "num_leaves": 31, "min_child_samples": 50, "max_bin": 127,
                 "reg_lambda": 1, "deterministic": True, "force_col_wise": True,
                 "n_jobs": 2, "random_state": SEED, "verbosity": -1}]
    if family in ("ANN", "CNN"):
        return [{"width": width, "max_epochs": 15, "patience": 4, "batch_size": 4096,
                 "lr": .003, "l2": .0001, "seed": SEED, "optimizer": "Adam",
                 "kernel_size": 2 if family == "CNN" else None}
                for width in (16, 32)]
    return [{"n_estimators": count, "learning_rate": .5, "max_depth": 2,
             "random_state": SEED} for count in (20, 40)]


def train(args, x, y):
    output = args.output
    output.mkdir(parents=True, exist_ok=True)
    if (output / "freeze.json").exists():
        raise RuntimeError("Training is frozen. Use an independent output directory.")
    xt, yt = subset(x, y, "train")
    xv, yv = subset(x, y, "validation")
    xh, yh = subset(x, y, "threshold")
    counts = np.bincount(yt, minlength=5)
    weights = (len(yt) / (5 * counts))[yt].astype(np.float32)
    median = np.nanmedian(xt, axis=0)
    clean = np.where(np.isfinite(xt), xt, median)
    scaler = StandardScaler().fit(clean)
    summary = {}
    for family in FAMILIES:
        checkpoint = output / (family + "-validation.json")
        if checkpoint.exists():
            record = json.loads(checkpoint.read_text())
            if sha(output / record["artifact"]) != record["sha256"]:
                raise RuntimeError("Checkpoint artifact hash mismatch")
            summary[family] = record
            continue
        scale = scaler if family in ("LR", "ANN", "CNN") else None
        best = None
        trial_records = []
        for config in candidates(family):
            started = time.perf_counter()
            history = None
            if family == "LR":
                model = LogisticRegression(**config)
            elif family == "RF":
                model = RandomForestClassifier(**config)
            elif family == "LightGBM":
                model = lgb.LGBMClassifier(**config)
            elif family in ("ANN", "CNN"):
                model = Neural(family, config["width"])
            else:
                options = dict(config)
                depth = options.pop("max_depth")
                signature = inspect.signature(AdaBoostClassifier)
                if "algorithm" in signature.parameters:
                    options["algorithm"] = "SAMME"
                model = AdaBoostClassifier(estimator=DecisionTreeClassifier(
                    max_depth=depth, random_state=SEED), **options)
            pipe = Pipeline(family, config, median, scale, model)
            if family in ("ANN", "CNN"):
                history = model.fit(pipe.transform(xt), yt, weights, pipe.transform(xv), yv, config)
            else:
                model.fit(pipe.transform(xt), yt, sample_weight=weights)
            val = metrics(yv, pipe.predict_proba(xv))
            trial_records.append({"config": config.copy(), "validation": val,
                                  "training_seconds": time.perf_counter() - started,
                                  "epoch_history": history})
            print(family, config, "validation F1", val["macro_f1"], flush=True)
            if best is None or val["macro_f1"] > best[0]["macro_f1"]:
                best = val, pipe
        val, pipe = best
        artifact = output / (family + "-raw-E4.joblib")
        joblib.dump(pipe, artifact, compress=0)
        threshold = choose_threshold(yh, pipe.predict_proba(xh))
        summary[family] = {"artifact": artifact.name, "sha256": sha(artifact),
                           "size_MiB": artifact.stat().st_size / 2**20,
                           "config": pipe.config, "validation": val,
                           "threshold_validation": alert_metrics(yh, pipe.predict_proba(xh), threshold),
                           "trials": trial_records}
        write_json(checkpoint, summary[family])
    rule = "Maximize block13 macro-F1 subject to macro-F1 >= .80 and each hardware subtype recall >= .90; resource eligibility reported separately; ties by family name."
    eligible = [f for f, v in summary.items() if v["validation"]["macro_f1"] >= .80
                and min(v["validation"]["class_recall"][1:4]) >= .90]
    selected = max(eligible, key=lambda f: (summary[f]["validation"]["macro_f1"], f)) if eligible else None
    write_json(output / "freeze.json", {"data_sha256": EXPECTED_HASH, "ranges": RANGES,
               "train_counts": counts.tolist(), "weights": (len(yt)/(5 * counts)).tolist(),
               "channels": CHANNELS, "rule": rule, "selected": selected,
               "eligible": eligible, "models": summary, "runtime": environment()})
    print("FROZEN", selected, flush=True)


def environment():
    return {"python": sys.version, "platform": platform.platform(),
            "processor": platform.processor(), "logical_cpu": os.cpu_count(),
            "numpy": np.__version__, "pandas": pd.__version__, "sklearn": sklearn.__version__,
            "lightgbm": lgb.__version__, "joblib": joblib.__version__, "threads": 2,
            "ada_signature": str(inspect.signature(AdaBoostClassifier))}


def evaluate(args, x, y):
    output = args.output
    freeze_path = output / "freeze.json"
    if not freeze_path.exists():
        raise RuntimeError("Freeze all candidates before TEST")
    if (output / "final.json").exists():
        raise RuntimeError("Retrospective evaluation already recorded.")
    freeze = json.loads(freeze_path.read_text())
    xv, yv = subset(x, y, "validation")
    xt, yt = subset(x, y, "test")
    rng = np.random.default_rng(SEED)
    rows = xv[rng.choice(len(xv), 2000, replace=False)]
    results = {}
    for family in FAMILIES:
        record = freeze["models"][family]
        artifact = output / record["artifact"]
        if sha(artifact) != record["sha256"]:
            raise ValueError("Frozen artifact changed")
        pipe = joblib.load(artifact)
        probability = pipe.predict_proba(xt)
        test = metrics(yt, probability)
        alert = alert_metrics(yt, probability, record["threshold_validation"]["threshold"])
        # Same warmed, single-row pipeline call for every family; exclude loading.
        for row in rows[:100]:
            pipe.predict_proba(row[None, :])
        ms = []
        for row in rows:
            start = time.perf_counter_ns()
            pipe.predict_proba(row[None, :])
            ms.append((time.perf_counter_ns() - start) / 1e6)
        results[family] = {"test": test, "test_alert": alert,
                           "benchmark": {"p50_ms":float(np.median(ms)),
                                         "p95_ms":float(np.quantile(ms, .95)),
                                         "size_MiB":record["size_MiB"],
                                         "n":len(ms), "warmups":100}}
        print(family, "retrospective TEST", test["macro_f1"], results[family]["benchmark"], flush=True)
        write_json(output / (family + "-test.json"), results[family])
    write_json(output / "final.json", {"freeze_sha256":sha(freeze_path),
               "prior_test_exposure":True, "runtime":environment(), "models":results})


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("stage", choices=["train", "evaluate"])
    parser.add_argument("--data", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    print(environment(), flush=True)
    with threadpool_limits(limits=2):
        x, y = load_data(args.data)
        if args.stage == "train":
            train(args, x, y)
        else:
            evaluate(args, x, y)


if __name__ == "__main__":
    main()
