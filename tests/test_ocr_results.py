"""OCR reports in the result store, the renderers and the interface."""

from __future__ import annotations

import json
import sys

import pytest

from crew_chief import benchui, render, resultstore, scoring


def case(name, runner="tesseract", passed=True, ms=100.0, cer=0.0, error=None):
    return {
        "case": name,
        "runner": runner,
        "passed": passed,
        "elapsed_ms": ms,
        "character_error_rate": cer,
        "word_error_rate": cer * 2,
        "field_accuracy": 1.0 if passed else 0.5,
        "error": error,
    }


REPORT = {
    "schema_version": 1,
    "suite": {"name": "synthetic-receipts-v1"},
    "summary": [],
    "results": [
        case("clean", ms=100),
        case("blurred", passed=False, ms=300, cer=0.2),
        case("clean", "ollama:v", ms=4000),
        case("blurred", "ollama:v", passed=False, ms=6000, error="timed out"),
    ],
}


@pytest.fixture
def store(tmp_path):
    path = tmp_path / "ocr-bench-synthetic-receipts-v1-1.json"
    path.write_text(json.dumps(REPORT))
    conn = resultstore.connect()
    assert resultstore.import_file(conn, path) == "new"
    yield conn
    conn.close()


def test_an_ocr_report_is_imported_with_pass_rate_and_latency(store):
    (run,) = resultstore.runs(store)
    assert (run["kind"], run["task"]) == ("ocrbench", "synthetic-receipts-v1")
    perf = {p["performer"]: p for p in resultstore.performers(store, run["id"])}
    assert perf["tesseract"]["accuracy"] == 0.5
    assert perf["tesseract"]["n"] == 2
    assert perf["tesseract"]["ms_mean"] == 200


def test_cases_render_with_error_rates_and_field_accuracy(store):
    body, _ = render.render(store, 1, "cases", "csv")
    lines = body.decode().splitlines()
    assert lines[0] == "case,performer,outcome,cer,wer,field_accuracy,ms,error"
    assert "blurred,tesseract,failed,0.200,0.400,0.500,300.0," in lines
    assert any(line.startswith("blurred,ollama:v,error,") and "timed out" in line for line in lines)


def test_an_ocr_report_can_be_scored_under_a_profile():
    kind, entries = benchui.result_entries(REPORT)
    assert kind == "ocrbench"
    assert entries["tesseract"] == (0.5, 200, 300)


def test_an_ocr_job_is_validated_and_leased_when_it_uses_the_gpu(tmp_path, monkeypatch):
    spec = benchui.validate_spec(
        {"kind": "ocrbench", "suites": ["synthetic-receipts"], "runners": ["tesseract"]}, []
    )
    monkeypatch.setattr(benchui.shutil, "which", lambda name: "/usr/bin/ecu")
    (step,) = benchui.build_steps(spec, tmp_path, None)
    assert step[0] == sys.executable and step[1].endswith("scripts/ocr_benchmark.py")
    assert step[step.index("--runner") + 1] == "tesseract"
    spec["runners"] = ["ollama:qwen3.5:27b"]
    (leased,) = benchui.build_steps(spec, tmp_path, None)
    assert leased[:4] == ["/usr/bin/ecu", "run", "--gpu", "exclusive"]
    assert leased[leased.index("--") + 1] == sys.executable


@pytest.mark.parametrize(
    "bad",
    [
        {"suites": ["nope"], "runners": ["tesseract"]},
        {"suites": ["synthetic-receipts"], "runners": ["rules"]},
        {"suites": ["synthetic-receipts"], "runners": ["ollama:x; rm -rf /"]},
        {"suites": [], "runners": ["tesseract"]},
    ],
)
def test_a_bad_ocr_job_is_refused(bad):
    with pytest.raises(benchui.BenchError):
        benchui.validate_spec({"kind": "ocrbench", **bad}, [])


def test_ocr_reports_are_listed_and_viewable(tmp_path):
    results = tmp_path / "results"
    results.mkdir()
    (results / "ocr-bench-synthetic-receipts-v1-1.json").write_text(json.dumps(REPORT))
    app = benchui.BenchApp(tmp_path / "state", results)
    (row,) = benchui.list_results(app.results_dirs, [])
    assert row["kind"] == "ocrbench"
    views = dict(app.view_items("results", "ocr-bench-synthetic-receipts-v1-1"))
    assert views["cases"] == "/render/1/cases.html"
    assert scoring.load_profiles
