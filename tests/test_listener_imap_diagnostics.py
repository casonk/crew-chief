"""A Gmail timeout says where the path to the mail server stopped."""

from __future__ import annotations

import logging
import subprocess
from unittest import mock

from crew_chief import listener
from crew_chief.config_loader import GmailConfig

ADDRESS = [(2, 1, 6, "", ("192.0.2.1", 993))]


def poll_with_timeout(caplog, **probe):
    cfg = GmailConfig(enabled=True, shock_relay_dir="/relay", config_path="/relay/c.yaml")
    timeout = subprocess.TimeoutExpired("check_inbox", 30)
    with (
        mock.patch.object(subprocess, "run", side_effect=timeout),
        mock.patch.object(listener.socket, "getaddrinfo", **probe.get("dns", {})),
        mock.patch.object(listener.socket, "create_connection", **probe.get("tcp", {})),
        caplog.at_level(logging.ERROR),
    ):
        assert listener.poll_gmail(cfg) == []
    return caplog.text


def test_a_dns_failure_is_named(caplog):
    text = poll_with_timeout(caplog, dns={"side_effect": OSError("temporary failure")})
    assert "DNS lookup failed" in text and "temporary failure" in text


def test_a_blocked_connection_is_named(caplog):
    text = poll_with_timeout(
        caplog,
        dns={"return_value": ADDRESS},
        tcp={"side_effect": TimeoutError("timed out")},
    )
    assert "DNS ok" in text and "TCP connect to port 993 failed" in text


def test_a_working_path_points_at_the_mail_session(caplog):
    text = poll_with_timeout(caplog, dns={"return_value": ADDRESS}, tcp={})
    assert "TCP connect ok" in text
