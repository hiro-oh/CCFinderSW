#!/usr/bin/env python3
"""Apply documented manual decisions and produce final Precision/Recall tables."""

from __future__ import annotations

import csv
from collections import Counter
from pathlib import Path

from run_eval import ratio, write_csv


DECISIONS = {
    "python_block_006_": (
        "true_positive_real_clone",
        "The ranges are the same MSVC linker sequence in CPython distutils compiler variants.",
    ),
    "python_block_017_": (
        "true_positive_overlapping_source",
        "The distractor is a nested tokenize.py block contained in the selected original block.",
    ),
}


def main() -> None:
    root = Path("phase3-clone-accuracy-eval/results")
    with (root / "runs.csv").open(encoding="utf-8", newline="") as handle:
        runs = list(csv.DictReader(handle))
    with (root / "manual-review.csv").open(encoding="utf-8", newline="") as handle:
        reviews = list(csv.DictReader(handle))
    counts: Counter[tuple[str, str]] = Counter()
    for row in reviews:
        decision = next((value for prefix, value in DECISIONS.items()
                         if row["case_id"].startswith(prefix)), None)
        if decision is None:
            raise RuntimeError(f"unreviewed candidate: {row}")
        row["final_classification"], row["reason"] = decision
        counts[(row["case_id"], row["mode"])] += 1
    for row in runs:
        converted = counts[(row["case_id"], row["mode"])]
        initial_fp = int(row["fp_reports_initial"])
        if converted != initial_fp:
            raise RuntimeError(f"review/run count mismatch: {row['case_id']} {row['mode']}")
        row["tp_reports_final"] = str(int(row["tp_reports_initial"]) + converted)
        row["fp_reports_final"] = "0"
    groups: dict[tuple[str, str, str, str], list[dict[str, str]]] = {}
    for row in runs:
        for clone_type in (row["clone_type"], "all"):
            groups.setdefault((row["language"], row["granularity"], clone_type, row["mode"]), []).append(row)
    summary = []
    for (language, granularity, clone_type, mode), values in sorted(groups.items()):
        total = len(values)
        successful = sum(value["status"] == "ok" for value in values)
        detected = sum(int(value["detected"]) for value in values)
        tp = sum(int(value["tp_reports_final"]) for value in values if value["status"] == "ok")
        fp = sum(int(value["fp_reports_final"]) for value in values if value["status"] == "ok")
        summary.append({
            "language": language, "granularity": granularity,
            "clone_type": clone_type, "mode": mode, "cases": str(total),
            "successful_runs": str(successful), "execution_failures": str(total - successful),
            "detected_cases": str(detected), "recall_end_to_end": ratio(detected, total),
            "recall_successful_runs": ratio(detected, successful),
            "tp_reports_final": str(tp), "fp_reports_final": str(fp),
            "precision_final": ratio(tp, tp + fp),
        })
    write_csv(root / "manual-review-final.csv", reviews)
    write_csv(root / "runs-final.csv", runs)
    write_csv(root / "summary-final.csv", summary)


if __name__ == "__main__":
    main()
