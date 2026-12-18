"""Export summary and all per-class metrics from frozen JSON receipts."""
import csv
import json
from pathlib import Path

root = Path(__file__).resolve().parent
out = root / "results"
f = json.loads((out / "freeze.json").read_text())
t = json.loads((out / "final.json").read_text())
rows = []
class_rows = []
confusion_rows = []
alert_rows = []
for family, record in f["models"].items():
    final = t["models"][family]
    for partition, metrics in [("block13", record["validation"]), ("retrospective_test", final["test"])]:
        row = {"model":family, "partition":partition, "observations":metrics["n"],
               "physical_inputs":4, "mathematical_inputs":4,
               **{k: metrics[k] for k in ["macro_f1","macro_recall","macro_precision","macro_ap",
                                          "hardware_recall_argmax","nonhardware_fpr_argmax"]},
               **final["benchmark"]}
        rows.append(row)
        for i in range(5):
            class_rows.append({"model":family,"partition":partition,"class":i,
                               "support":metrics["support"][i],
                               "precision":metrics["class_precision"][i],
                               "recall":metrics["class_recall"][i],
                               "f1":metrics["class_f1"][i]})
            for j in range(5):
                confusion_rows.append({"model":family,"partition":partition,
                                       "true":i,"predicted":j,"count":metrics["confusion"][i][j]})
    for partition, metrics in [("block14", record["threshold_validation"]),
                               ("retrospective_test", final["test_alert"])]:
        alert_rows.append({"model":family,"partition":partition,**metrics})

for name, data in [("summary.csv",rows),("per_class.csv",class_rows),
                   ("confusion_counts.csv",confusion_rows),("alerts.csv",alert_rows)]:
    with (out / name).open("w", newline="", encoding="utf8") as file:
        writer = csv.DictWriter(file, fieldnames=list(data[0]))
        writer.writeheader()
        writer.writerows(data)
