# P3-3: workstation agent CLI entry (arg parsing + token resolution; no COM).

from __future__ import annotations

import pytest

from cdt_solidworks.runtime.workstation_agent import (
    _resolve_agent_token,
    main,
    parse_agent_args,
)


def test_agent_args_require_a_bounded_port() -> None:
    with pytest.raises(SystemExit):
        parse_agent_args([])
    with pytest.raises(SystemExit):
        parse_agent_args(["--port", "0"])
    with pytest.raises(SystemExit):
        parse_agent_args(["--port", "70000"])
    args = parse_agent_args(["--port", "9877"])
    assert (args.host, args.port) == ("127.0.0.1", 9877)


def test_agent_token_prefers_file_then_flag_then_env(tmp_path, monkeypatch) -> None:
    token_file = tmp_path / "token"
    token_file.write_text("  file-token\n", encoding="utf-8")
    monkeypatch.setenv("CDT_SOLIDWORKS_AGENT_TOKEN", "env-token")
    args = parse_agent_args(["--port", "9877", "--token-file", str(token_file), "--token", "flag-token"])
    assert _resolve_agent_token(args) == "file-token"
    args = parse_agent_args(["--port", "9877", "--token", "flag-token"])
    assert _resolve_agent_token(args) == "flag-token"
    args = parse_agent_args(["--port", "9877"])
    assert _resolve_agent_token(args) == "env-token"
    monkeypatch.delenv("CDT_SOLIDWORKS_AGENT_TOKEN")
    assert _resolve_agent_token(args) == ""


def test_agent_main_refuses_to_start_without_a_token(monkeypatch) -> None:
    monkeypatch.delenv("CDT_SOLIDWORKS_AGENT_TOKEN", raising=False)
    assert main(["--port", "9877"]) == 2
