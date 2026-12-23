"""The llama-swap service: its entrypoint and rendered unit."""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
RUN = REPO / "scripts" / "run_serve_swap.sh"


def run(tmp_path, **extra):
    fake = tmp_path / "bin"
    fake.mkdir(exist_ok=True)
    python = fake / "python3"
    python.write_text('#!/bin/sh\necho "$@"\n')
    python.chmod(0o755)
    env = {
        "PATH": f"{fake}:{os.environ['PATH']}",
        "HOME": str(tmp_path),
        "XDG_CONFIG_HOME": str(tmp_path / "config"),
        **extra,
    }
    return subprocess.run(["bash", str(RUN)], env=env, capture_output=True, text=True)


def test_without_models_it_fails_and_says_where_to_set_them(tmp_path):
    done = run(tmp_path)
    assert done.returncode == 2
    assert "CREW_CHIEF_SWAP_MODELS" in done.stderr and "serve-swap.env" in done.stderr


def test_the_models_and_port_come_from_the_env_file(tmp_path):
    folder = tmp_path / "config" / "crew-chief"
    folder.mkdir(parents=True)
    (folder / "serve-swap.env").write_text(
        'CREW_CHIEF_SWAP_MODELS="a:1 b:2"\nCREW_CHIEF_SWAP_PORT=9000\n'
    )
    done = run(tmp_path)
    assert done.stdout.split() == [
        "-m",
        "crew_chief",
        "serve",
        "--swap",
        "--port",
        "9000",
        "--ttl",
        "300",
        "a:1",
        "b:2",
    ]


def test_the_unit_renders_and_is_not_enabled_at_boot(tmp_path):
    clockwork = REPO.parent / "clockwork"
    if not (clockwork / "src" / "clockwork").is_dir():
        clockwork = Path(os.environ.get("CLOCKWORK_REPO", ""))
    if not (clockwork / "src" / "clockwork").is_dir():
        pytest.skip("the sibling clockwork checkout is not here")
    subprocess.run(
        [
            "bash",
            str(REPO / "scripts" / "install_serve_swap_systemd.sh"),
            "--render-only",
            "--unit-dir",
            str(tmp_path / "units"),
            "--clockwork-repo",
            str(clockwork),
        ],
        check=True,
        capture_output=True,
        env={**os.environ, "TMPDIR": str(tmp_path)},
    )
    unit = (tmp_path / "units" / "crew-chief-serve-swap.service").read_text()
    assert f"ExecStart={REPO}/scripts/run_serve_swap.sh" in unit
    assert "WantedBy" not in unit
