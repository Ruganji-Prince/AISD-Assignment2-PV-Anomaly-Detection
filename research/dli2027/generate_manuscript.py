"""Generate anonymous manuscript from the completed frozen research results."""
from pathlib import Path
import json
import sys

root = Path(__file__).resolve().parent
out = root / "results"
source = root / "manuscript"
freeze = json.loads((out / "freeze.json").read_text())
final = json.loads((out / "final.json").read_text())
families = ["LR", "RF", "LightGBM", "ANN", "CNN", "AdaBoost"]
vm = freeze["models"]
tm = final["models"]
selected = freeze["selected"]
representative = selected or max(families, key=lambda f: vm[f]["validation"]["macro_f1"])
val = vm[representative]["validation"]
test = tm[representative]["test"]
bench = tm[representative]["benchmark"]
alerts = tm[representative]["test_alert"]
configs = {f: vm[f]["config"] for f in families}


def row(values):
    return " & ".join(map(str, values)) + r" \\"


def fmt(value):
    return f"{value:.4f}"


def table(columns, headers, rows, caption, label):
    return "\n".join([r"\begin{table}[tb]", r"\centering",
        r"\begin{tabular}{" + columns + "}", r"\hline", row(headers), r"\hline",
        *rows, r"\hline", r"\end{tabular}",
        r"\caption{" + caption + r"}\label{" + label + "}", r"\end{table}"])


hyper = [
    row(["LR", "L-BFGS, $C=1$, 2000 iterations"]),
    row(["RF", "100 trees, depth 10, leaf 20, sqrt features"]),
    row(["LightGBM", "150 trees, .05 rate, depth 6, 31 leaves"]),
    row(["ANN", f'{configs["ANN"]["width"]} hidden units, epoch {configs["ANN"]["selected_epoch"]}, {configs["ANN"]["parameters"]} parameters']),
    row(["CNN", f'{configs["CNN"]["width"]} filters, epoch {configs["CNN"]["selected_epoch"]}, {configs["CNN"]["parameters"]} parameters']),
    row(["AdaBoost", f'{configs["AdaBoost"]["n_estimators"]} trees, depth 2, .5 rate'])
]

rows = []
for f in families:
    v, t, b = vm[f]["validation"], tm[f]["test"], tm[f]["benchmark"]
    rows.append(row([f, "4/4", fmt(v["macro_f1"]), fmt(v["macro_precision"]), fmt(v["macro_recall"]),
                     fmt(v["macro_ap"]), fmt(v["hardware_recall_argmax"]), f'{b["p50_ms"]:.3f}', f'{b["p95_ms"]:.3f}',
                     f'{b["size_MiB"]:.4f}']))
result_table = table("lrrrrrrrrr", ["Model", "Phys./math.", "F1", "Prec.", "Rec.", "AP", "HW rec.", "p50 ms", "p95 ms", "MiB"], rows,
    "Block-13 macro-F1, macro recall, argmax hardware recall, controlled p95 and model size. All configurations use four physical and four mathematical inputs.", "tab:controlled").replace(r"\begin{table}[tb]",r"\begin{table*}[t]").replace(r"\end{table}",r"\end{table*}")
rows = [row([f, fmt(tm[f]["test"]["macro_f1"]),
             *[f'{r:.3f}' for r in tm[f]["test"]["class_recall"]]])
        for f in families]
class_table = table("lrrrrrr", ["Model","F1","0","1","2","3","4"], rows,
    "Retrospective TEST macro-F1 and per-class recall (0 normal, 1 short, 2 degradation, 3 open, 4 shade). Previously inspected TEST.", "tab:test").replace(r"\centering", r"\centering\setlength{\tabcolsep}{3.5pt}")
rows = [row([i, *[fmt(tm[f]["test"]["class_f1"][i]) for f in families]]) for i in range(5)]
f1_table = table("lrrrrrr", ["Class", "LR", "RF", "LGBM", "ANN", "CNN", "Ada"], rows,
    "Per-class F1-score on retrospective TEST. Classes 0 and 4 remain nonhardware.", "tab:classf1").replace(r"\centering", r"\centering\setlength{\tabcolsep}{3.5pt}")
rows = [row([f, *[fmt(x) for x in vm[f]["validation"]["class_recall"][1:4]],
             "Yes" if f in freeze["eligible"] else "No",
             "Yes" if f in freeze["eligible"] and tm[f]["benchmark"]["p95_ms"] <= 10 and tm[f]["benchmark"]["size_MiB"] <= 10 else "No"])
        for f in families]
eligibility_table = table("lrrrrr", ["Model", "Short", "Degr.", "Open", "Pred.", "Joint"], rows,
    "Block-13 hardware subtype recall. Pred. denotes predictive eligibility; Joint denotes predictive eligibility plus both resource budgets.", "tab:eligibility")
rows = [row([f, f'{vm[f]["threshold_validation"]["threshold"]:.6f}',
             fmt(vm[f]["threshold_validation"]["hardware_recall"]),
             fmt(vm[f]["threshold_validation"]["fpr"]),
             fmt(tm[f]["test_alert"]["hardware_recall"]),
             fmt(tm[f]["test_alert"]["fpr"])]) for f in families]
alert_table = table("lrrrrr", ["Model","Thr.","B14 R","FPR","TEST R","FPR"], rows,
    "Frozen block-14 alert thresholds, hardware recall (R) and nonhardware false-positive rate (FPR) on block 14 and retrospective TEST. Thresholds shown rounded.", "tab:alerts").replace(r"\centering", r"\centering\setlength{\tabcolsep}{2.5pt}")
cm = test["confusion"]
conf_table = table("rrrrrr", ["True","0","1","2","3","4"],
    [row([i, *values]) for i, values in enumerate(cm)],
    f"Retrospective TEST confusion matrix for {representative} raw E4; rows true class and columns predicted class.", "tab:confusion")

# A simple vector plot with actual validation macro-F1 values.
plot = [r'\begin{figure}[tb]',r'\centering',r'\setlength{\unitlength}{1pt}',r'\begin{picture}(225,103)',
        r'\put(48,13){\line(1,0){142}}',r'\put(48,3){\makebox(0,8){0}}',
        r'\put(190,3){\makebox(0,8){1}}',r'\put(48,96){\makebox(0,8)[l]{Macro-F1 on block 13}}']
for i, f in enumerate(families):
    y = 81-i*11
    score = vm[f]["validation"]["macro_f1"]
    plot += [rf'\put(0,{y}){{\makebox(0,8)[l]{{{f}}}}}',
             rf'\put(48,{y}){{\rule{{{142*score:.2f}pt}}{{5pt}}}}',
             rf'\put(193,{y}){{\makebox(0,8)[l]{{{score:.3f}}}}}']
plot += [r'\end{picture}',r'\caption{Controlled six-family validation scores.}\label{fig:validation}',r'\end{figure}']

figures = root / "figures"
figures.mkdir(exist_ok=True)
(figures / "validation.tex").write_text("\n".join(plot), encoding="utf8")
# Plot p95 on a log axis to keep sub-millisecond models visible.
import math
latencies = [tm[f]["benchmark"]["p95_ms"] for f in families]
lower = min(-2, math.floor(math.log10(min(latencies))))
upper = max(2, math.ceil(math.log10(max(latencies))))
def xpos(ms):
    return 49 + 136 * (math.log10(ms) - lower) / (upper - lower)
resource = [r'\begin{figure}[tb]',r'\centering',r'\setlength{\unitlength}{1pt}',
            r'\begin{picture}(225,111)',r'\put(49,13){\line(1,0){136}}',
            r'\put(49,103){\makebox(0,8)[l]{Local p95 latency (ms, log scale)}}']
for exponent in range(lower, upper+1):
    x = round(xpos(10**exponent))
    resource += [rf'\put({x},10){{\line(0,1){{3}}}}',
                 rf'\put({x},0){{\makebox(0,8){{$10^{{{exponent}}}$}}}}']
target = round(xpos(10))
resource += [rf'\put({target},13){{\line(0,1){{84}}}}']
for i,f in enumerate(families):
    y = 85 - 12*i
    x = round(xpos(latencies[i]))
    resource += [rf'\put(0,{y}){{\makebox(0,8)[l]{{{f}}}}}',
                 rf'\put({x},{y+3}){{\circle*{{5}}}}',
                 rf'\put(190,{y}){{\makebox(0,8)[l]{{{latencies[i]:.3f}}}}}']
resource += [r'\end{picture}',
             r'\caption{Controlled p95 latency per model, log scale. Vertical line indicates the 10 ms target.}\label{fig:resource}',
             r'\end{figure}']
(figures / "resource.tex").write_text("\n".join(resource), encoding="utf8")

selection_text = (f"{representative} satisfied the recorded predictive constraints and was preferred on block 13."
                  if selected else f"No pipeline satisfied all predictive constraints. {representative} had the highest macro-F1 and is shown descriptively.")
qualifiers = freeze["eligible"]
resource_eligible = [f for f in qualifiers if tm[f]["benchmark"]["p95_ms"] <= 10
                     and tm[f]["benchmark"]["size_MiB"] <= 10]
resource_selected = max(resource_eligible, key=lambda f: vm[f]["validation"]["macro_f1"]) if resource_eligible else None
resource_text = ("The predictive and resource criteria were satisfied by " + (" and ".join(resource_eligible) if len(resource_eligible) <= 2 else ", ".join(resource_eligible)) + ". The highest validation macro-F1 among those was " + resource_selected + "."
                 if resource_eligible else "No model met both resource targets and the predictive criteria.")
performance = "\n".join([result_table, eligibility_table, "\n".join(plot),
    r"Table~\ref{tab:controlled} and Figure~\ref{fig:validation} summarize the common block-13 comparison. "
    + selection_text + f" Its macro-F1 of {val['macro_f1']:.4f} exceeds that of the two neural models. "
    + r"Table~\ref{tab:eligibility} identifies the eligible candidates. "
    + f"LR recalls hardware well but has normal recall of {vm['LR']['validation']['class_recall'][0]:.4f}; "
    + f"LightGBM short-circuit recall is only {vm['LightGBM']['validation']['class_recall'][1]:.4f}. "
    + f"The minimum hardware subtype recalls of ANN and CNN are {min(vm['ANN']['validation']['class_recall'][1:4]):.4f} and {min(vm['CNN']['validation']['class_recall'][1:4]):.4f}. "
    + "Aggregate hardware recall can therefore conceal poor discrimination among fault types."])

errors = "\n".join([class_table, f1_table, conf_table,
    rf"Tables~\ref{{tab:test}} and \ref{{tab:classf1}} report retrospective TEST class recall and F1. {representative} obtained macro-F1 {test['macro_f1']:.4f}; ANN has the highest retrospective score. "
    + rf"Table~\ref{{tab:confusion}} records {cm[0][4]:,} normal rows classified as shade and "
    + rf"{cm[1][2]:,} short-circuit rows classified as degradation by {representative}. "
    + f"Open-circuit recall was {test['class_recall'][3]:.4f}. "
    + f"The ANN and CNN assigned {tm['ANN']['test']['confusion'][0][4]:,} and {tm['CNN']['test']['confusion'][0][4]:,} normal observations to shade, respectively. "
    + f"LightGBM and AdaBoost assigned {tm['LightGBM']['test']['confusion'][1][2]} and {tm['AdaBoost']['test']['confusion'][1][2]} short-circuit rows to degradation. "
    + "Normal and shade overlap in TRAIN electrical distributions; an instantaneous operating point cannot reliably establish environmental cause. "
    + "Subtype errors affect maintenance diagnosis even when the broader hardware alert is correct. Prior TEST exposure makes these comparisons descriptive."])

alert_results = "\n".join([alert_table,
    r"Table~\ref{tab:alerts} records model-specific frozen thresholds and both validation and retrospective rates. "
    + f"The {representative} threshold was {alerts['threshold']:.6f}; retrospective hardware recall was {alerts['hardware_recall']:.4f}, FPR {alerts['fpr']:.5f}. "
    + f"LR's threshold yielded TEST alert recall of {tm['LR']['test_alert']['hardware_recall']:.4f}, illustrating the sensitivity cost of limiting nonhardware false alerts. "
    + "A subtype classification error may still produce a binary hardware alert; alert performance must be interpreted separately from argmax classification."])
fast = min(families, key=lambda f: tm[f]["benchmark"]["p95_ms"])
compute = "\n".join(["\n".join(resource),
    f"{fast} yielded the lowest measured p95 in Figure~\\ref{{fig:resource}} ({tm[fast]['benchmark']['p95_ms']:.2f} ms), but failed the predictive eligibility criteria. "
    + f"{representative} measured {bench['p95_ms']:.2f} ms p95 and {bench['size_MiB']:.4f} MiB. "
    + resource_text + (f" {resource_selected} recorded {vm[resource_selected]['validation']['macro_f1']:.4f} block-13 macro-F1, "
        f"{tm[resource_selected]['test']['macro_f1']:.4f} retrospective TEST macro-F1, "
        f"{tm[resource_selected]['benchmark']['p95_ms']:.3f} ms p95 and {tm[resource_selected]['benchmark']['size_MiB']:.5f} MiB." if resource_selected else "")
    + " The neural models trade a small validation F1 reduction for substantially lower local latency. The model ranking depends on the predictive and computational constraints."])
conclusion = (
    "We evaluated six established model families with the same four electrical measurements, source-order split and fault-sensitivity criteria. "
    + selection_text + " Under the additional local resource budgets, " + resource_selected + " was selected. "
    + "The comparison is limited by prior TEST exposure, induced faults and a single installation. "
    + "Future work requires independent timestamped fault events across installations, event-level uncertainty, operational cost assessment, and repeatable timing, peak memory and energy measurements on the intended processor.")
abstract = (
    "Photovoltaic operating-state diagnosis requires identifying rare hardware faults while distinguishing natural shade using limited measurements. "
    "Existing studies vary in input modalities and evaluation protocols, complicating comparisons of diagnostic performance and computational cost. "
    "We compare six established model families using four electrical predictors from 1,373,798 records at one Brazilian installation. "
    "All candidates use frozen source-order partitions, TRAIN-fitted preprocessing, block-13 model selection and separate block-14 hardware-alert thresholds. "
    + f"Random forest achieves the highest validation macro F1-score ({val['macro_f1']:.4f}) while satisfying minority hardware recall constraints. "
    + f"The artificial neural network is selected when local latency and serialized size budgets are added, achieving {vm[resource_selected]['validation']['macro_f1']:.4f} validation macro-F1, "
    + f"{tm[resource_selected]['benchmark']['p95_ms']:.3f} ms 95th-percentile latency and {tm[resource_selected]['benchmark']['size_MiB']:.5f} MiB. "
    + f"Its retrospective TEST macro-F1 is {tm[resource_selected]['test']['macro_f1']:.4f}. "
    + "The results distinguish predictive and resource-constrained selection and show class-specific error patterns. "
    + "Prior TEST exposure and the single installation limit claims of independent field generalization."
)
template = (source / "body-template.tex").read_text(encoding="utf8")
split = (source / "split.tex").read_text(encoding="utf8")
for key, value in {"ABSTRACT": abstract, "HYPER": "\n".join(hyper), "SPLIT": split,
                   "PERFORMANCE": performance, "ERRORS": errors, "ALERTS": alert_results, "COMPUTE": compute, "CONCLUSION": conclusion, "COUNTS": (source / "counts.tex").read_text(encoding="utf8")}.items():
    template = template.replace("@@" + key + "@@", value)
if "@@" in template:
    raise ValueError("Unresolved manuscript placeholder")
(source / "our paper.tex").write_text((source / "preamble.tex").read_text(encoding="utf8") + template, encoding="utf8")
print("Abstract words", len(abstract.split()), "preferred", selected)
