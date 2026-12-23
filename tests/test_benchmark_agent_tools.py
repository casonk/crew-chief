"""The benchmark agent's read and search tools must reach every line of a large source file."""

import pathlib
import sys

import pytest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "scripts"))

import test_benchmark_agent as agent  # noqa: E402


@pytest.fixture
def repo(tmp_path):
    (tmp_path / "src").mkdir()
    body = "".join(f"line_{n} = {n}  # {'x' * 40}\n" for n in range(1, 901))
    (tmp_path / "src" / "big.py").write_text(body + "def needle():\n    pass\n")
    (tmp_path / "secret.txt").write_text("needle\n")
    return tmp_path.resolve()


def _read(repo, **arguments):
    return agent.ReadRepoFile(repo, {"read_file": 0}).execute(arguments)


def test_a_truncated_read_says_where_to_continue(repo):
    first = _read(repo, path="src/big.py")
    assert len(first) <= 12000
    assert "def needle" not in first
    assert "start_line=" in first.splitlines()[-1]


def test_reads_can_be_continued_to_the_end_without_gaps(repo):
    seen, start = [], 1
    for _ in range(20):
        chunk = _read(repo, path="src/big.py", start_line=start)
        lines = chunk.splitlines()
        if "start_line=" not in lines[-1]:
            seen += lines
            break
        seen += lines[:-1]
        start = int(lines[-1].split("start_line=")[1].split()[0].rstrip(".]"))
    assert seen == (repo / "src" / "big.py").read_text().splitlines()


def test_a_small_file_is_returned_verbatim(repo):
    (repo / "src" / "small.py").write_text("A = 1\n")
    assert _read(repo, path="src/small.py") == "A = 1\n"


@pytest.mark.parametrize("start", ["nonsense", 0, -3, None])
def test_a_bad_start_line_reads_from_the_top(repo, start):
    assert _read(repo, path="src/big.py", start_line=start).startswith("line_1 = 1")


def test_a_start_line_past_the_end_says_so(repo):
    assert "902 lines" in _read(repo, path="src/big.py", start_line=5000)


def test_search_finds_a_line_past_the_read_limit(repo):
    tool = agent.SearchRepo(repo, {"search": 0})
    assert tool.execute({"text": "def needle"}) == "src/big.py:901: def needle():"
    assert tool.calls["search"] == 1


def test_search_stays_inside_source_and_tests_and_bounds_output(repo):
    tool = agent.SearchRepo(repo, {"search": 0})
    (repo / "src" / "link.py").symlink_to(repo / "secret.txt")
    assert "secret" not in tool.execute({"text": "needle"})
    assert "link.py" not in tool.execute({"text": "needle"})
    many = tool.execute({"text": "line_"})
    assert len(many.splitlines()) == 51 and "more matches" in many
    assert tool.execute({"text": ""}).startswith("No search")
    assert tool.execute({"text": "absent-thing"}) == "No matches."


def test_resume_refuses_trials_recorded_with_another_tool_set(tmp_path):
    import argparse
    import json

    import test_benchmark as bench

    assert bench.agent_toolset() == agent.AGENT_TOOLSET
    partial = tmp_path / "partial.json"
    partial.write_text(json.dumps({"results": []}))
    report = {"agent_toolset": agent.AGENT_TOOLSET, "tasks": [], "results": []}
    problem = bench.resume_from(partial, report, argparse.Namespace(models=[]))
    assert "not comparable" in problem
