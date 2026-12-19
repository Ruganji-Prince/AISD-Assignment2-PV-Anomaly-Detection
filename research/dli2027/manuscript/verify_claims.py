"""Cross-check manuscript numerical sources, without training or prediction."""
import csv
import json
import math
from pathlib import Path

root = Path(__file__).resolve().parent.parent
results = root / "results"
freeze = json.loads((results / "freeze.json").read_text())
final = json.loads((results / "final.json").read_text())

def records(name):
    with (results / name).open(newline="") as stream:
        return list(csv.DictReader(stream))

def same(actual, expected):
    assert math.isclose(float(actual), float(expected), rel_tol=1e-10, abs_tol=1e-12), (actual, expected)

def metrics(model, partition):
    if partition == "block13":
        return freeze["models"][model]["validation"]
    return final["models"][model]["test"]

for row in records("summary.csv"):
    model = row["model"]
    report = metrics(model, row["partition"])
    for key in ("macro_f1", "macro_recall", "macro_precision", "macro_ap",
                "hardware_recall_argmax", "nonhardware_fpr_argmax"):
        same(row[key], report[key])
    matrix = report["confusion"]
    same(report["macro_recall"], sum(report["class_recall"]) / 5)
    same(report["macro_precision"], sum(report["class_precision"]) / 5)
    for classes, key in (([1, 2, 3], "hardware_recall_argmax"),
                         ([0, 4], "nonhardware_fpr_argmax")):
        same(report[key], sum(matrix[i][j] for i in classes for j in (1, 2, 3))
             / sum(sum(matrix[i]) for i in classes))
    same(row["observations"], report["n"])
    same(row["physical_inputs"], 4)
    same(row["mathematical_inputs"], 4)
    for key in ("p50_ms", "p95_ms", "size_MiB", "n", "warmups"):
        same(row[key], final["models"][model]["benchmark"][key])

for row in records("per_class.csv"):
    report = metrics(row["model"], row["partition"])
    k = int(row["class"])
    same(row["support"], report["support"][k])
    for key in ("precision", "recall", "f1"):
        same(row[key], report["class_" + key][k])

for row in records("confusion_counts.csv"):
    report = metrics(row["model"], row["partition"])
    same(row["count"], report["confusion"][int(row["true"])][int(row["predicted"])])

for row in records("alerts.csv"):
    model, partition = row["model"], row["partition"]
    validation = partition == "block14"
    report = (freeze["models"][model]["threshold_validation"] if validation
              else final["models"][model]["test_alert"])
    for key in ("threshold", "hardware_recall", "fpr", "tp", "fn", "fp"):
        same(row[key], report[key])
    hardware, nonhardware = (3568, 29828) if validation else (7041, 139420)
    same(report["tp"] + report["fn"], hardware)
    same(report["hardware_recall"], report["tp"] / hardware)
    same(report["fpr"], report["fp"] / nonhardware)
    if validation:
        assert report["fpr"] <= .01

eligible = [model for model, record in freeze["models"].items()
            if record["validation"]["macro_f1"] >= .8
            and min(record["validation"]["class_recall"][1:4]) >= .9]
assert set(eligible) == set(freeze["eligible"])
rank = lambda model: freeze["models"][model]["validation"]["macro_f1"]
assert max(eligible, key=rank) == freeze["selected"] == "RF"
joint = [model for model in eligible
         if final["models"][model]["benchmark"]["p95_ms"] <= 10
         and final["models"][model]["benchmark"]["size_MiB"] <= 10]
assert set(joint) == {"ANN", "CNN"}
assert max(joint, key=rank) == "ANN"
assert max(final["models"], key=lambda model: final["models"][model]["test"]["macro_f1"]) == "ANN"
assert final["prior_test_exposure"]
print("PASS: CSV/JSON agreement, argmax and alert rates, RF predictive and ANN joint ranking")
