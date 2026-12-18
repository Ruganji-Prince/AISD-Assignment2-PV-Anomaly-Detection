"""Check frozen receipts without re-reading TEST observations or retuning."""
import hashlib
import json
from pathlib import Path

root = Path(__file__).resolve().parent
out = root / "results"
fpath = out / "freeze.json"
freeze = json.loads(fpath.read_text())
final = json.loads((out / "final.json").read_text())
assert final["freeze_sha256"] == hashlib.sha256(fpath.read_bytes()).hexdigest()
assert final["prior_test_exposure"]
assert sum(freeze["train_counts"]) == 1006129
assert len(freeze["models"]) == len(final["models"]) == 6
expected = {"validation": [18504, 1232, 1222, 1206, 10636],
            "test": [124512, 2361, 2270, 2410, 14908]}
for family, record in freeze["models"].items():
    path = out / record["artifact"]
    assert record["sha256"] == hashlib.sha256(path.read_bytes()).hexdigest()
    assert abs(record["size_MiB"] - path.stat().st_size / 2**20) < 1e-12
    for partition, metrics in [("validation", record["validation"]),
                               ("test", final["models"][family]["test"])]:
        matrix = metrics["confusion"]
        assert [sum(row) for row in matrix] == expected[partition]
        assert metrics["support"] == expected[partition]
        scores = []
        for k in range(5):
            tp = matrix[k][k]
            pred = sum(row[k] for row in matrix)
            actual = sum(matrix[k])
            precision = tp / pred if pred else 0
            recall = tp / actual
            score = 2 * tp / (pred + actual)
            assert abs(precision - metrics["class_precision"][k]) < 1e-10
            assert abs(recall - metrics["class_recall"][k]) < 1e-10
            assert abs(score - metrics["class_f1"][k]) < 1e-10
            scores.append(score)
        assert abs(sum(scores)/5 - metrics["macro_f1"]) < 1e-10
    assert record["threshold_validation"]["fpr"] <= .01 + 1e-12
    assert final["models"][family]["test_alert"]["threshold"] == record["threshold_validation"]["threshold"]
    assert final["models"][family]["benchmark"]["n"] == 2000
print("PASS: six artifact hashes, count support and confusion-derived metrics, frozen thresholds, benchmark counts")
