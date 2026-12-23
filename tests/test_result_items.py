"""Per-item views of a decision run, and the separate store for private results."""

from __future__ import annotations

import json
import threading
import urllib.error
import urllib.request

import pytest

from crew_chief import benchui, render, resultstore


def runner(name, answers):
    return {
        "runner": name,
        "task": "mail",
        "questions": {"kind": {"accuracy": 0.5, "n": len(answers)}},
        "latency_ms_mean": 10.0,
        "latency_ms_median": 10.0,
        "latency_ms_p90": 12.0,
        "rows": [
            {"item": i, "ms": 10.0, "answers": {"kind": {"value": v, "expected": e}}}
            for i, (v, e) in enumerate(answers)
        ],
    }


RUN = [
    runner("fast", [("a", "a"), ("a", "b"), ("b", "a")]),
    runner("slow", [("a", "a"), ("a", "b"), ("a", "a")]),
]


@pytest.fixture
def store(tmp_path):
    path = tmp_path / "taskbench-mail-1.json"
    path.write_text(json.dumps(RUN))
    conn = resultstore.connect()
    resultstore.import_file(conn, path)
    yield conn
    conn.close()


def _csv(conn, chart):
    return render.render(conn, 1, chart, "csv")[0].decode().splitlines()


def test_missed_lists_only_the_items_every_performer_got_wrong(store):
    assert _csv(store, "missed") == [
        "task,question,item,expected,answers",
        "mail,kind,1,b,fast=a; slow=a",
    ]


def test_confusion_counts_each_expected_and_answered_pair(store):
    lines = _csv(store, "confusion")
    assert lines[0] == "task,question,performer,expected,answered,count"
    assert "mail,kind,slow,a,a,2" in lines
    assert "mail,kind,fast,b,a,1" in lines and "mail,kind,fast,a,b,1" in lines


def test_a_run_without_items_has_no_item_views(tmp_path):
    path = tmp_path / "routebench-1.json"
    path.write_text(json.dumps({"strategies": {"a": {"n": 1, "accuracy": 1.0, "ms_mean": 1}}}))
    conn = resultstore.connect()
    resultstore.import_file(conn, path)
    with pytest.raises(render.RenderError):
        render.render(conn, 1, "missed", "csv")
    conn.close()


@pytest.fixture
def server(tmp_path):
    public = tmp_path / "results"
    public.mkdir()
    (public / "taskbench-public-1.json").write_text(json.dumps(RUN))
    httpd = benchui.make_server(tmp_path / "state", public, port=0)
    private = tmp_path / "state" / "private-results"
    (private / "taskbench-secret-1.json").write_text(json.dumps(RUN))
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{httpd.server_address[1]}"
    httpd.shutdown()
    httpd.server_close()


def _get(url):
    with urllib.request.urlopen(url, timeout=10) as response:
        return response.read().decode()


def test_private_runs_live_in_their_own_store(server, tmp_path):
    public = json.loads(_get(f"{server}/api/store/runs"))["runs"]
    private = json.loads(_get(f"{server}/api/store/runs?dir=private"))["runs"]
    assert [r["source"] for r in public] == ["taskbench-public-1.json"]
    assert [r["source"] for r in private] == ["taskbench-secret-1.json"]
    assert _get(f"{server}/render/private/1/missed.csv").startswith("task,question,item")
    page = _get(f"{server}/render/private/1/table.html")
    assert "/files/private/taskbench-secret-1.json" in page
    assert b"secret" not in (tmp_path / "state" / "store.sqlite").read_bytes()


def test_an_unknown_store_folder_is_refused(server):
    with pytest.raises(urllib.error.HTTPError) as caught:
        _get(f"{server}/api/store/runs?dir=elsewhere")
    assert caught.value.code == 400
