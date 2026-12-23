"""The opt-in OpenRouter provider."""

from __future__ import annotations

import io
import json
from unittest import mock

import pytest

from crew_chief.config_loader import LlmConfig, load
from crew_chief.providers import ProviderUnavailableError, build_provider


def reply():
    body = {"choices": [{"message": {"content": "hi"}, "finish_reason": "stop"}]}
    return mock.MagicMock(__enter__=lambda s: io.BytesIO(json.dumps(body).encode()))


def test_requests_go_to_openrouter_with_its_own_key(monkeypatch):
    monkeypatch.setenv("OPENROUTER_API_KEY", "router-key")
    monkeypatch.setenv("OPENAI_API_KEY", "openai-key")
    provider = build_provider("openrouter", LlmConfig(openrouter_model="vendor/model"))
    with mock.patch("urllib.request.urlopen", return_value=reply()) as urlopen:
        assert provider.generate("hello") == "hi"
    request = urlopen.call_args.args[0]
    assert request.full_url == "https://openrouter.ai/api/v1/chat/completions"
    assert request.get_header("Authorization") == "Bearer router-key"
    assert json.loads(request.data)["model"] == "vendor/model"


def test_an_openai_key_is_never_sent_to_openrouter(monkeypatch):
    monkeypatch.delenv("OPENROUTER_API_KEY", raising=False)
    monkeypatch.setenv("OPENAI_API_KEY", "openai-key")
    provider = build_provider("openrouter", LlmConfig(openrouter_model="vendor/model"))
    with mock.patch("urllib.request.urlopen") as urlopen:
        with pytest.raises(ProviderUnavailableError, match="OPENROUTER_API_KEY"):
            provider.generate("hello")
    urlopen.assert_not_called()


def test_it_is_opt_in(monkeypatch):
    monkeypatch.setenv("OPENROUTER_API_KEY", "router-key")
    assert "openrouter" not in LlmConfig().fallback_chain
    with pytest.raises(ProviderUnavailableError, match="openrouter_model"):
        build_provider("openrouter", LlmConfig()).generate("hello")


def test_the_config_file_sets_model_and_key_source(tmp_path):
    path = tmp_path / "config.toml"
    path.write_text(
        '[llm]\nprovider = "openrouter"\nopenrouter_model = "vendor/model"\n'
        'openrouter_api_key_env = "MY_KEY"\nopenrouter_api_key_auto_pass_entry = "your-entry"\n'
    )
    llm = load(path).llm
    assert (llm.openrouter_model, llm.openrouter_api_key_env) == ("vendor/model", "MY_KEY")
    assert llm.openrouter_api_key_auto_pass_entry == "your-entry"


def test_the_agent_command_needs_a_vendor_model_name(monkeypatch, capsys):
    from crew_chief import cli

    monkeypatch.setenv("OPENROUTER_API_KEY", "router-key")
    with pytest.raises(SystemExit):
        cli.main(["--model", "llama3.2", "agent", "hi", "--provider", "openrouter"])
    assert "vendor/model" in capsys.readouterr().err
