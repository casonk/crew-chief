"""pytest configuration — activate dyno-lab shared fixtures."""

import pytest

pytest_plugins = ["dyno_lab.fixtures"]


@pytest.fixture(autouse=True)
def _offline_imap_path_check(request, monkeypatch):
    """A simulated mail timeout must not probe the real mail server."""
    if request.module.__name__.endswith("test_listener_imap_diagnostics"):
        return
    from crew_chief import listener

    monkeypatch.setattr(listener, "_describe_imap_path", lambda: "skipped in tests")
