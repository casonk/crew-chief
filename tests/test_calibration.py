"""Calibration of saved decision results and the weighted Bayesian fusion."""

from __future__ import annotations

import json

import pytest

from crew_chief import calibration, cli
from crew_chief import taskbench as tb

SUITE = {
    "name": "demo",
    "questions": {"kind": {"type": "choice", "criteria": {"a": "A", "b": "B"}}},
    "items": [
        *({"state": f"apple {n}", "expected": {"kind": "a"}} for n in range(4)),
        *({"state": f"brick {n}", "expected": {"kind": "b"}} for n in range(4)),
        {"state": "apple x", "expected": {"kind": "a"}, "split": "test"},
        {"state": "brick y", "expected": {"kind": "b"}, "split": "test"},
    ],
}


def result(split, truths, p_right=0.55, runner="systemone:m"):
    rows = []
    for index, truth in enumerate(truths):
        other = "b" if truth == "a" else "a"
        p = {truth: p_right, other: 1 - p_right}
        value = max(p, key=p.get)
        answer = {"value": value, "expected": truth, "p": p}
        rows.append({"item": index, "ms": 1.0, "answers": {"kind": answer}})
    return {
        "runner": runner,
        "task": "demo",
        "rows": rows,
        "protocol": {"split": split, "zero_shot": False},
    }


@pytest.fixture
def files(tmp_path):
    suite, train, test = (tmp_path / n for n in ("demo.json", "train.json", "test.json"))
    suite.write_text(json.dumps(SUITE))
    train.write_text(json.dumps([result("train", "aaaabbbb")]))
    test.write_text(json.dumps([result("test", "ab"), result("test", "ab", runner="bayes")]))
    return suite, train, test


def test_unit_weights_are_the_existing_fusion(files):
    task = tb.load_task(files[0])
    prior = tb.BayesRunner(task).prior(task, "apple z")
    likelihood = {"kind": {"a": 0.3, "b": 0.7}}
    assert prior.posterior("apple z", likelihood) == prior.posterior("apple z", likelihood, 1, 1)


def test_a_zero_prior_weight_leaves_the_model_alone(files):
    task = tb.load_task(files[0])
    prior = tb.BayesRunner(task).prior(task, "apple z")
    got = prior.posterior("apple z", {"kind": {"a": 0.3, "b": 0.7}}, 1.0, 0.0)
    assert got["kind"]["a"] == pytest.approx(0.3)


def test_reliability_measures_the_gap_between_confidence_and_accuracy(files):
    task = tb.load_task(files[0])
    rows = calibration.load_predictions(files[2], task, "test")["systemone:m"]
    score = calibration.reliability(task, rows)
    assert score["accuracy"] == 1.0
    assert score["ece"] == pytest.approx(0.45)
    assert score["brier"] == pytest.approx(2 * 0.45**2)


def test_an_underconfident_model_is_sharpened_by_weights_fitted_on_train(files):
    task = tb.load_task(files[0])
    train = calibration.load_predictions(files[1], task, "train")["systemone:m"]
    assert calibration.fit(task, train)[0] == max(calibration.LIKELIHOOD_WEIGHTS)


def test_a_run_of_another_split_is_refused(files):
    task = tb.load_task(files[0])
    with pytest.raises(calibration.CalibrationError, match="train run"):
        calibration.load_predictions(files[2], task, "train")


def test_a_run_of_a_changed_suite_is_refused(files, tmp_path):
    changed = tmp_path / "changed.json"
    changed.write_text(json.dumps([result("test", "ba")]))
    with pytest.raises(calibration.CalibrationError, match="changed"):
        calibration.load_predictions(changed, tb.load_task(files[0]), "test")


def test_the_command_reports_raw_fused_and_fitted(files, capsys):
    suite, train, test = map(str, files)
    cli.main(["calibrate", suite, "--test", test, "--train", train])
    out = capsys.readouterr().out
    assert "| systemone:m | model | 2 |" in out and "fitted on train" in out
    assert "| bayes |" not in out
