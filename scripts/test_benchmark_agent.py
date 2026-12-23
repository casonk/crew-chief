#!/usr/bin/env python3
"""Restricted local tool loop used by the test-based benchmark."""

from __future__ import annotations

import argparse
import json
import pathlib
import subprocess
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))

from crew_chief.agent import Agent  # noqa: E402
from crew_chief.providers.ollama import OllamaProvider  # noqa: E402
from crew_chief.tools import Tool  # noqa: E402

# Recorded with every report: trials run with different tools are not comparable.
AGENT_TOOLSET = "read-paged+search-v2"
READ_LIMIT = 12000
SEARCH_LIMIT = 50


def readable_file(root: pathlib.Path, path: pathlib.Path) -> pathlib.Path | None:
    """The real file behind a relative source or test path, or None when it is off limits."""
    candidate = root / path
    target = candidate.resolve()
    if not target.is_relative_to(root) or not target.is_file() or candidate.is_symlink():
        return None
    return target


class ReadRepoFile(Tool):
    name = "read_file"
    description = (
        "Read a UTF-8 source or test file in this checkout. Paths are relative to the checkout. "
        "A long file is returned in parts: pass start_line to read the next one."
    )
    parameters = {
        "type": "object",
        "properties": {"path": {"type": "string"}, "start_line": {"type": "integer"}},
        "required": ["path"],
    }

    def __init__(self, root: pathlib.Path, calls: dict[str, int]):
        self.root = root
        self.calls = calls

    def execute(self, arguments: dict) -> str:
        self.calls[self.name] += 1
        path = pathlib.Path(str(arguments.get("path", "")))
        if path.is_absolute() or ".." in path.parts:
            return "Access denied: use a relative path within the checkout."
        target = readable_file(self.root, path)
        if target is None:
            return "Access denied: file is outside the checkout or missing."
        if not (path.parts and path.parts[0] in ("src", "tests")):
            return "Access denied: only source and test files are readable."
        try:
            start = max(1, int(arguments.get("start_line") or 1))
        except (TypeError, ValueError):
            start = 1
        lines = target.read_text(errors="replace").splitlines(keepends=True)
        if start > 1 and start > len(lines):
            return f"No content: the file has {len(lines)} lines."
        rest = "".join(lines[start - 1 :])
        if len(rest) <= READ_LIMIT:
            return rest
        budget, end = READ_LIMIT - 200, start - 1
        while end < len(lines) and len(lines[end]) <= budget:
            budget -= len(lines[end])
            end += 1
        # A single line longer than the limit is cut, so reading always moves forward.
        chunk = "".join(lines[start - 1 : end]) or lines[end][: READ_LIMIT - 200] + "\n"
        end = max(end, start)
        return (
            f"{chunk}[truncated: lines {start}-{end} of {len(lines)}; "
            f"continue with start_line={end + 1}]"
        )


class SearchRepo(Tool):
    name = "search"
    description = (
        "Find the lines containing an exact text in the source and test files. "
        "Returns path:line: text, so read_file can start at that line."
    )
    parameters = {
        "type": "object",
        "properties": {"text": {"type": "string"}},
        "required": ["text"],
    }

    def __init__(self, root: pathlib.Path, calls: dict[str, int]):
        self.root = root
        self.calls = calls

    def execute(self, arguments: dict) -> str:
        self.calls[self.name] += 1
        text = str(arguments.get("text", ""))
        if not text.strip():
            return "No search: text must be nonempty."
        matches = []
        for folder in ("src", "tests"):
            for found in sorted((self.root / folder).rglob("*.py")):
                path = found.relative_to(self.root)
                target = readable_file(self.root, path)
                if target is None:
                    continue
                for number, line in enumerate(target.read_text(errors="replace").splitlines(), 1):
                    if text in line:
                        matches.append(f"{path.as_posix()}:{number}: {line.strip()[:200]}")
        if len(matches) > SEARCH_LIMIT:
            matches[SEARCH_LIMIT:] = [f"[{len(matches) - SEARCH_LIMIT} more matches not shown]"]
        return "\n".join(matches) or "No matches."


class ReplaceText(Tool):
    name = "replace_text"
    description = (
        "Replace one exact text span in an allowed source file. Paths are relative to the checkout."
    )
    parameters = {
        "type": "object",
        "properties": {
            "path": {"type": "string"},
            "old": {"type": "string"},
            "new": {"type": "string"},
        },
        "required": ["path", "old", "new"],
    }

    def __init__(self, root: pathlib.Path, allowed: list[str], calls: dict[str, int]):
        self.root = root
        self.allowed = set(allowed)
        self.calls = calls

    def execute(self, arguments: dict) -> str:
        self.calls[self.name] += 1
        path = str(arguments.get("path", ""))
        if path not in self.allowed:
            return "Access denied: path is not editable."
        candidate = self.root / path
        target = candidate.resolve()
        if not target.is_relative_to(self.root) or not target.is_file() or candidate.is_symlink():
            return "Access denied: invalid file."
        old = str(arguments.get("old", ""))
        new = str(arguments.get("new", ""))
        if not old or old == new:
            return "No change: old text must be nonempty and different."
        original = target.read_text()
        count = original.count(old)
        if count != 1:
            return f"No change: old text occurs {count} times; expected exactly once."
        target.write_text(original.replace(old, new, 1))
        return "Replaced one occurrence."


class RunTests(Tool):
    name = "run_tests"
    description = "Run the fixed repository test command and return its exit code and brief output."
    parameters = {"type": "object", "properties": {}, "required": []}

    def __init__(self, root: pathlib.Path, command: list[str], timeout: int, calls: dict[str, int]):
        self.root = root
        self.command = command
        self.timeout = timeout
        self.calls = calls

    def execute(self, arguments: dict) -> str:  # noqa: ARG002
        self.calls[self.name] += 1
        try:
            result = subprocess.run(
                self.command,
                cwd=self.root,
                text=True,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                timeout=self.timeout,
                check=False,
            )
            return f"exit code: {result.returncode}\n{result.stdout[-4000:]}"
        except subprocess.TimeoutExpired:
            return "Tests timed out."


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--work", type=pathlib.Path, required=True)
    parser.add_argument("--model", required=True)
    parser.add_argument("--url", default="http://127.0.0.1:11434")
    parser.add_argument("--test-timeout", type=int, required=True)
    parser.add_argument("--provider-timeout", type=int, default=90)
    parser.add_argument("--max-iterations", type=int, default=12)
    parser.add_argument("--editable-path", action="append", required=True)
    parser.add_argument("--test-command-json", required=True)
    args = parser.parse_args()
    root = args.work.resolve()
    calls = {"read_file": 0, "search": 0, "replace_text": 0, "run_tests": 0}
    tools = [
        ReadRepoFile(root, calls),
        SearchRepo(root, calls),
        ReplaceText(root, args.editable_path, calls),
        RunTests(root, json.loads(args.test_command_json), args.test_timeout, calls),
    ]
    agent = Agent(
        provider=OllamaProvider(base_url=args.url, model=args.model, timeout=args.provider_timeout),
        tools=tools,
        max_iterations=args.max_iterations,
        system_prompt=(
            "You are repairing a deliberately broken repository. Find the relevant code with search, "
            "read it and the tests (read_file continues from start_line), "
            "use replace_text to edit only the allowed file, then run_tests. Do not claim success "
            "until the tests pass. You have no shell tool. Keep changes minimal."
        ),
    )
    try:
        print(agent.run(sys.stdin.read()))
    finally:
        print("BENCHMARK_TOOL_CALLS=" + json.dumps(calls), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
