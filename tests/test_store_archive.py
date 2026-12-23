"""Archiving the result store as compressed JSON Lines, and the optional Parquet export."""

from __future__ import annotations

import json
import sys
import types

import pytest

from crew_chief import cli, resultstore

RUN = [
    {
        "runner": "fast",
        "task": "mail",
        "questions": {"kind": {"accuracy": 1.0, "n": 1}},
        "latency_ms_mean": 10.0,
        "latency_ms_median": 10.0,
        "latency_ms_p90": 12.0,
        "rows": [{"item": 0, "ms": 10.0, "answers": {"kind": {"value": "a", "expected": "a"}}}],
    }
]
TABLES = ("runs", "measures", "answers")


def dump(conn):
    """Every row with the run id replaced by its source, so two stores can be compared."""
    out = {"runs": conn.execute("SELECT source, kind, task, created, sha256, meta FROM runs")}
    for table in ("measures", "answers"):
        columns = [r[1] for r in conn.execute(f"PRAGMA table_info({table})") if r[1] != "run_id"]
        out[table] = conn.execute(
            f"SELECT source, {', '.join('t.' + c for c in columns)} "
            f"FROM {table} t JOIN runs ON runs.id = t.run_id"
        )
    return {name: sorted(map(tuple, cursor), key=repr) for name, cursor in out.items()}


@pytest.fixture
def results(tmp_path):
    directory = tmp_path / "results"
    directory.mkdir()
    (directory / "taskbench-mail-1.json").write_text(json.dumps(RUN))
    (directory / "taskbench-mail-2.json").write_text(json.dumps(RUN * 2))
    return directory


@pytest.fixture
def store(results):
    conn = resultstore.connect()
    resultstore.import_dir(conn, results)
    yield conn
    conn.close()


@pytest.mark.parametrize("name", ["a.jsonl", "a.jsonl.gz", "a.jsonl.zst"])
def test_an_archive_rebuilds_the_same_rows(store, tmp_path, name):
    if name.endswith(".zst"):
        pytest.importorskip("compression.zstd")
    path = tmp_path / name
    assert resultstore.export_jsonl(store, path)["runs"] == 2
    target = resultstore.connect()
    assert resultstore.import_jsonl(target, path)["runs"] == 2
    resultstore.import_jsonl(target, path)  # a second import replaces, never duplicates
    assert dump(target) == dump(store)


def test_zstd_without_python_314_says_what_to_use(store, tmp_path, monkeypatch):
    monkeypatch.setitem(sys.modules, "compression.zstd", None)
    with pytest.raises(resultstore.ArchiveError, match=r"\.jsonl\.gz"):
        resultstore.export_jsonl(store, tmp_path / "a.jsonl.zst")
    assert list(tmp_path.glob("a.*")) == []


def test_a_foreign_or_damaged_archive_changes_nothing(store, tmp_path):
    good = tmp_path / "a.jsonl"
    resultstore.export_jsonl(store, good)
    before = dump(store)
    for body in ('{"format": "other"}\n', good.read_text() + '{"table": "runs"'):
        bad = tmp_path / "bad.jsonl"
        bad.write_text(body)
        with pytest.raises(resultstore.ArchiveError):
            resultstore.import_jsonl(store, bad)
        assert dump(store) == before


def test_parquet_needs_pyarrow(store, tmp_path, monkeypatch):
    monkeypatch.setitem(sys.modules, "pyarrow", None)
    with pytest.raises(resultstore.ArchiveError, match="pyarrow"):
        resultstore.export_parquet(store, tmp_path / "out")
    assert not (tmp_path / "out").exists()


def test_parquet_writes_one_file_per_table(store, tmp_path, monkeypatch):
    written = {}
    fake = types.ModuleType("pyarrow")
    fake.Table = types.SimpleNamespace(from_pylist=lambda rows: rows)
    parquet = types.ModuleType("pyarrow.parquet")
    parquet.write_table = lambda table, path: written.__setitem__(path.name, len(table))
    monkeypatch.setitem(sys.modules, "pyarrow", fake)
    monkeypatch.setitem(sys.modules, "pyarrow.parquet", parquet)
    counts = resultstore.export_parquet(store, tmp_path / "out")
    assert written == {f"{t}.parquet": counts[t] for t in TABLES}


def test_the_command_line_exports_and_imports(results, tmp_path, capsys):
    archive, db = tmp_path / "a.jsonl.gz", tmp_path / "store.sqlite"
    cli.main(["store", "export", str(archive), "--results", str(results)])
    cli.main(["store", "import", str(archive), "--db", str(db)])
    conn = resultstore.connect(db)
    assert len(resultstore.runs(conn)) == 2
    conn.close()
    assert "2 runs" in capsys.readouterr().out
