from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

import cdt_solidworks.cli as cli
from cdt_solidworks.cli import (
    _allowed_roots_from_environ,
    _bind_from_environ,
    _bom_template_path_from_environ,
    _topology_reference_secret_from_environ,
    _weldment_profile_roots_from_environ,
)
from cdt_solidworks.native.models import NativeCallResult, NativeCallState, NativeFailure
from cdt_solidworks.platform.errors import StartupConfigError


def test_allowed_roots_are_split_by_platform_path_separator() -> None:
    env = {"CDT_SOLIDWORKS_ALLOWED_ROOTS": os.pathsep.join(("/one", "/two"))}
    assert _allowed_roots_from_environ(env) == ("/one", "/two")


def test_bind_defaults_are_loopback_and_bounded_port() -> None:
    assert _bind_from_environ({}) == ("127.0.0.1", 8000)
    assert _bind_from_environ({"CDT_SOLIDWORKS_BIND_HOST": "0.0.0.0", "CDT_SOLIDWORKS_PORT": "8123"}) == ("0.0.0.0", 8123)


@pytest.mark.parametrize("value", ["0", "65536", "not-a-port"])
def test_bind_rejects_invalid_port(value: str) -> None:
    with pytest.raises(StartupConfigError):
        _bind_from_environ({"CDT_SOLIDWORKS_PORT": value})


def test_bom_template_path_is_explicit_single_dependency() -> None:
    assert _bom_template_path_from_environ({}) is None
    assert _bom_template_path_from_environ(
        {"CDT_SOLIDWORKS_BOM_TEMPLATE_PATH": "  /templates/bom-standard.sldbomtbt  "}
    ) == "/templates/bom-standard.sldbomtbt"


def test_topology_reference_secret_is_required_and_independent() -> None:
    with pytest.raises(StartupConfigError, match="CDT_SOLIDWORKS_TOPOLOGY_REFERENCE_SECRET"):
        _topology_reference_secret_from_environ({})
    assert _topology_reference_secret_from_environ(
        {"CDT_SOLIDWORKS_TOPOLOGY_REFERENCE_SECRET": " topology-signing-key "}
    ) == "topology-signing-key"


def test_weldment_profile_roots_are_independent_from_document_roots() -> None:
    env = {
        "CDT_SOLIDWORKS_ALLOWED_ROOTS": os.pathsep.join(("/docs-a", "/docs-b")),
        "CDT_SOLIDWORKS_WELDMENT_PROFILE_ROOTS": os.pathsep.join(("/profiles-a", "/profiles-b")),
    }
    assert _allowed_roots_from_environ(env) == ("/docs-a", "/docs-b")
    assert _weldment_profile_roots_from_environ(env) == ("/profiles-a", "/profiles-b")


def _install_main_fakes(monkeypatch, events: list[tuple[str, object]], *, run_error=None):
    monkeypatch.setenv("CDT_SOLIDWORKS_TOPOLOGY_REFERENCE_SECRET", "independent-topology-secret")
    class Session:
        def disconnect(self, *, timeout):
            events.append(("disconnect", timeout))
            return NativeCallResult.success(True, call_id="disconnect", dispatched=True)

        def close_dispatcher(self, *, timeout):
            events.append(("close_dispatcher", timeout))
            return True

    class Runtime:
        def __init__(self, **kwargs):
            events.append(("runtime", kwargs))
            self.session = kwargs.get("session") or Session()

    monkeypatch.setattr(cli, "IntegratedProviderRuntime", Runtime)
    monkeypatch.setattr(
        cli.NetworkAuthConfig,
        "from_environ",
        classmethod(lambda cls, environ: SimpleNamespace(bearer_token="test-topology-secret")),
    )
    monkeypatch.setattr(
        cli,
        "build_integrated_network_app",
        lambda config, *, runtime: object(),
    )

    def run(app, *, host, port):
        events.append(("uvicorn", (host, port)))
        if run_error is not None:
            raise run_error

    monkeypatch.setattr(cli.uvicorn, "run", run)


def test_main_cleans_up_native_runtime_after_normal_server_return(monkeypatch) -> None:
    events: list[tuple[str, object]] = []
    _install_main_fakes(monkeypatch, events)

    cli.main()

    runtime_kwargs = next(value for event, value in events if event == "runtime")
    assert runtime_kwargs["topology_reference_secret"] == "independent-topology-secret"
    assert runtime_kwargs["topology_reference_secret"] != "test-topology-secret"
    assert events[-3:] == [
        ("uvicorn", ("127.0.0.1", 8000)),
        ("disconnect", 30.0),
        ("close_dispatcher", 5.0),
    ]


def test_shutdown_runtime_rejects_failed_disconnect_and_dispatcher_close(monkeypatch) -> None:
    events: list[tuple[str, object]] = []
    _install_main_fakes(monkeypatch, events)
    class BadSession:
        def disconnect(self, *, timeout):
            return NativeCallResult.failed(
                NativeFailure("disconnect_refused", "disconnect", "no"),
                call_id="bad",
                dispatched=True,
            )
        def close_dispatcher(self, *, timeout):
            return False

    runtime = SimpleNamespace(session=BadSession())
    with pytest.raises(RuntimeError, match="disconnect_refused"):
        cli._shutdown_runtime(runtime, suppress_errors=False)


def test_main_cleans_up_native_runtime_without_masking_server_failure(monkeypatch) -> None:
    events: list[tuple[str, object]] = []
    failure = RuntimeError("server failed")
    _install_main_fakes(monkeypatch, events, run_error=failure)

    with pytest.raises(RuntimeError, match="server failed"):
        cli.main()

    assert events[-3:] == [
        ("uvicorn", ("127.0.0.1", 8000)),
        ("disconnect", 30.0),
        ("close_dispatcher", 5.0),
    ]


def test_main_cleans_up_native_runtime_when_app_construction_fails(monkeypatch) -> None:
    events: list[tuple[str, object]] = []
    _install_main_fakes(monkeypatch, events)

    def fail_build(config, *, runtime):
        raise RuntimeError("app build failed")

    monkeypatch.setattr(cli, "build_integrated_network_app", fail_build)

    with pytest.raises(RuntimeError, match="app build failed"):
        cli.main()

    assert ("uvicorn", ("127.0.0.1", 8000)) not in events
    assert events[-2:] == [
        ("disconnect", 30.0),
        ("close_dispatcher", 5.0),
    ]


# -- P3-3: remote runtime mode selection (W2 split-host wiring) --


def test_runtime_mode_defaults_to_local() -> None:
    assert cli._runtime_mode_from_environ({}) == "local"
    assert cli._runtime_mode_from_environ({cli.RUNTIME_MODE_ENV: " remote "}) == "remote"


@pytest.mark.parametrize("value", ["split", "REMOTE2", ""])
def test_runtime_mode_rejects_unknown_values(value: str) -> None:
    with pytest.raises(StartupConfigError, match="CDT_SOLIDWORKS_RUNTIME_MODE"):
        cli._runtime_mode_from_environ({cli.RUNTIME_MODE_ENV: value})


def test_remote_runtime_config_requires_endpoint_and_token() -> None:
    with pytest.raises(StartupConfigError, match="CDT_SOLIDWORKS_RUNTIME_ENDPOINT"):
        cli._remote_runtime_config_from_environ({})
    with pytest.raises(StartupConfigError, match="CDT_SOLIDWORKS_RUNTIME_TOKEN"):
        cli._remote_runtime_config_from_environ({cli.RUNTIME_ENDPOINT_ENV: "http://127.0.0.1:19877"})
    assert cli._remote_runtime_config_from_environ({
        cli.RUNTIME_ENDPOINT_ENV: "http://127.0.0.1:19877",
        cli.RUNTIME_TOKEN_ENV: " agent-token ",
    }) == ("http://127.0.0.1:19877", "agent-token")


def test_build_remote_session_round_trip_over_real_agent() -> None:
    from cdt_solidworks.native.session import SolidWorksSession
    from cdt_solidworks.runtime.local_adapter import LocalSessionAdapter
    from cdt_solidworks.runtime.workstation_agent import (
        WorkstationAgentConfig,
        WorkstationSolidWorksRuntimeAgent,
    )
    from tests.runtime.test_local_port import FakeComApi

    session = SolidWorksSession(api=FakeComApi(attach_app=object(), registered=True))
    agent = WorkstationSolidWorksRuntimeAgent(
        LocalSessionAdapter(session), WorkstationAgentConfig(auth_token="secret-token")
    )
    try:
        base_url = agent.start()
        adapter = cli._build_remote_session({
            cli.RUNTIME_ENDPOINT_ENV: base_url,
            cli.RUNTIME_TOKEN_ENV: "secret-token",
        })
        assert adapter.session_id == session.session_id
        assert adapter.expected_generation == agent.generation
        probe = adapter.probe(timeout=3.0)
        assert probe.state is NativeCallState.SUCCESS
        assert probe.value is not None and probe.value.registered is True
        assert adapter.health()["transport"] == "remote"
    finally:
        agent.stop()
        session.close_dispatcher(timeout=0.5)


def test_build_remote_session_fails_closed_without_agent() -> None:
    with pytest.raises(StartupConfigError, match="remote runtime unavailable"):
        cli._build_remote_session({
            cli.RUNTIME_ENDPOINT_ENV: "http://127.0.0.1:9",
            cli.RUNTIME_TOKEN_ENV: "secret-token",
        })


def test_shutdown_runtime_skips_dispatcher_close_for_remote_session() -> None:
    events: list[str] = []

    class RemoteSession:
        supports_native_services = False

        def disconnect(self, *, timeout):
            events.append("disconnect")
            return NativeCallResult.success(True, call_id="disconnect", dispatched=True)

        def close_dispatcher(self, *, timeout):  # pragma: no cover - must not run
            raise AssertionError("remote close_dispatcher must not be called")

    cli._shutdown_runtime(SimpleNamespace(session=RemoteSession()), suppress_errors=False)
    assert events == ["disconnect"]


def test_main_remote_mode_builds_remote_session_and_skips_dispatcher_close(monkeypatch) -> None:
    events: list[tuple[str, object]] = []
    _install_main_fakes(monkeypatch, events)

    class RemoteSession:
        supports_native_services = False

        def disconnect(self, *, timeout):
            events.append(("disconnect", timeout))
            return NativeCallResult.success(True, call_id="disconnect", dispatched=True)

        def close_dispatcher(self, *, timeout):
            events.append(("close_dispatcher", timeout))
            return True

    remote = RemoteSession()
    monkeypatch.setattr(cli, "_build_remote_session", lambda environ: remote)
    monkeypatch.setenv("CDT_SOLIDWORKS_RUNTIME_MODE", "remote")
    monkeypatch.setenv("CDT_SOLIDWORKS_RUNTIME_ENDPOINT", "http://127.0.0.1:19877")
    monkeypatch.setenv("CDT_SOLIDWORKS_RUNTIME_TOKEN", "agent-token")

    cli.main()

    runtime_kwargs = next(value for event, value in events if event == "runtime")
    assert runtime_kwargs["session"] is remote
    assert ("close_dispatcher", 5.0) not in events
    assert events[-2:] == [("uvicorn", ("127.0.0.1", 8000)), ("disconnect", 30.0)]


def test_module_entrypoint_executes_main_and_fails_closed_without_auth() -> None:
    """python -m cdt_solidworks.cli must run main(), not exit silently on import.

    Regression test for the dead -m start path: both start scripts invoke
    python -m cdt_solidworks.cli, which used to import and exit 0 without
    serving. With no auth env configured, main() must fail closed instead.
    """
    repo_root = Path(__file__).resolve().parents[2]
    env = {
        key: value
        for key, value in os.environ.items()
        if not key.startswith("CDT_SOLIDWORKS_")
    }
    env["PYTHONPATH"] = str(repo_root / "src")
    result = subprocess.run(
        [sys.executable, "-m", "cdt_solidworks.cli"],
        capture_output=True,
        text=True,
        env=env,
        cwd=repo_root,
        timeout=60,
    )
    assert result.returncode != 0
    assert "Network authentication is incomplete" in result.stderr
