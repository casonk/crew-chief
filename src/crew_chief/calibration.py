"""crew_chief.calibration — how far to trust a model's probabilities, and how to fuse them.

Works from saved ``taskbench`` results, so no model is run. ``reliability`` measures a runner's
probabilities (Brier score, expected calibration error and the bins behind it). ``fit`` picks the
two weights of the Bayesian fusion, ``posterior ∝ prior**prior_weight × likelihood**likelihood_weight``,
by the Brier score on a **train** run (leave-one-out), and only then are they scored on a test run.
"""

from __future__ import annotations

import json
import statistics
from pathlib import Path
from typing import Any

from crew_chief import taskbench as tb

LIKELIHOOD_WEIGHTS = (0.25, 0.5, 0.75, 1.0, 1.5, 2.0)
PRIOR_WEIGHTS = (0.0, 0.25, 0.5, 0.75, 1.0)
BINS = 5


class CalibrationError(ValueError):
    """A result that cannot be used to calibrate this suite."""


def load_predictions(path: Path, task: tb.Task, split: str) -> dict[str, list[dict[str, Any]]]:
    """Per runner, each scored item's state, probabilities and truth from a result of *split*."""
    items = task.select(split).items
    out: dict[str, list[dict[str, Any]]] = {}
    for result in json.loads(path.read_text(encoding="utf-8")):
        runner = result.get("runner", "")
        how = result.get("protocol") or {}
        if runner.startswith(("bayes", "rules")):
            continue
        if result.get("task") != task.name or how.get("split") != split or how.get("zero_shot"):
            raise CalibrationError(
                f"{path.name}: {runner} is not a standard-protocol {split} run of {task.name}"
            )
        rows = []
        for row in result.get("rows", []):
            answers = row.get("answers", {})
            if not any(a.get("p") for a in answers.values()):
                continue
            if row["item"] >= len(items):
                raise CalibrationError(f"{path.name}: the suite has changed since this run")
            item = items[row["item"]]
            truth = {}
            for qid, a in answers.items():
                if tb.normalize(task.questions[qid], item["expected"].get(qid)) != a["expected"]:
                    raise CalibrationError(f"{path.name}: the suite has changed since this run")
                truth[qid] = a["expected"]
            likelihood = {qid: a["p"] for qid, a in answers.items() if a.get("p")}
            rows.append({"state": item["state"], "p": likelihood, "truth": truth})
        if rows:
            out[runner] = rows
    return out


def fused(
    task: tb.Task, rows: list[dict[str, Any]], likelihood_weight: float, prior_weight: float
) -> list[dict[str, Any]]:
    """The rows with their probabilities replaced by the fusion at these weights."""
    runner = tb.BayesRunner(task)
    return [
        row
        | {
            "p": runner.prior(task, row["state"]).posterior(
                row["state"], row["p"], likelihood_weight, prior_weight
            )
        }
        for row in rows
    ]


def reliability(task: tb.Task, rows: list[dict[str, Any]], bins: int = BINS) -> dict[str, Any]:
    """Brier score, accuracy and expected calibration error of the top answer's confidence."""
    briers, scored = [], []
    for row in rows:
        for qid, truth in row["truth"].items():
            probs = row["p"].get(qid)
            if not probs:
                continue
            top = max(probs, key=probs.get)
            briers.append(tb.brier(probs, truth, task.questions[qid].labels))
            scored.append((probs[top], top == truth))
    if not scored:
        raise CalibrationError("no probabilities to score")
    table = []
    for index in range(bins):
        low, high = index / bins, (index + 1) / bins
        inside = [s for s in scored if low < s[0] <= high or (index == 0 and s[0] <= low)]
        if inside:
            table.append(
                {
                    "from": low,
                    "to": high,
                    "n": len(inside),
                    "confidence": statistics.fmean(c for c, _ in inside),
                    "accuracy": statistics.fmean(ok for _, ok in inside),
                }
            )
    return {
        "n": len(scored),
        "accuracy": statistics.fmean(ok for _, ok in scored),
        "brier": statistics.fmean(briers),
        "ece": sum(b["n"] * abs(b["confidence"] - b["accuracy"]) for b in table) / len(scored),
        "bins": table,
    }


def fit(task: tb.Task, train_rows: list[dict[str, Any]]) -> tuple[float, float]:
    """(likelihood weight, prior weight) with the lowest Brier score on the train rows; a tie goes
    to the plain product (1, 1)."""
    grid = [(lw, pw) for lw in LIKELIHOOD_WEIGHTS for pw in PRIOR_WEIGHTS]
    grid.sort(key=lambda w: abs(w[0] - 1) + abs(w[1] - 1))
    return min(grid, key=lambda w: reliability(task, fused(task, train_rows, *w))["brier"])


def report(suite: Path, test: Path, train: Path | None = None) -> str:
    """A Markdown table of each runner's calibration on the test run, raw and fused."""
    task = tb.load_task(suite)
    test_rows = load_predictions(test, task, "test")
    if not test_rows:
        raise CalibrationError(f"{test.name}: no runner with probabilities")
    train_rows = load_predictions(train, task, "train") if train else {}
    lines = [
        f"# Calibration: {task.name}",
        "",
        "| Runner | Probabilities | n | Accuracy | Brier | ECE |",
        "|---|---|---:|---:|---:|---:|",
    ]
    for runner, rows in test_rows.items():
        variants = [("model", rows), ("fused (1, 1)", fused(task, rows, 1.0, 1.0))]
        if runner in train_rows:
            weights = fit(task, train_rows[runner])
            variants.append(
                (f"fused ({weights[0]:g}, {weights[1]:g}), fitted on train",
                 fused(task, rows, *weights))
            )  # fmt: skip
        for name, scored in variants:
            r = reliability(task, scored)
            lines.append(
                f"| {runner} | {name} | {r['n']} | {r['accuracy']:.3f} | {r['brier']:.3f} "
                f"| {r['ece']:.3f} |"
            )
    lines += ["", "Fusion weights are (likelihood, prior). Lower Brier and ECE are better."]
    return "\n".join(lines) + "\n"
