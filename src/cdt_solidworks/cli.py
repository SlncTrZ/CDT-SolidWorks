"""Minimal production entrypoint for the integrated CDT-SolidWorks provider."""

from __future__ import annotations

import os
from collections.abc import Mapping
from typing import Any

import uvicorn

from cdt_solidworks.auth.config import NetworkAuthConfig
from cdt_solidworks.integration.runtime import IntegratedProviderRuntime
from cdt_solidworks.integration.server import build_integrated_network_app
from cdt_solidworks.native.models import NativeCallState
from cdt_solidworks.platform.errors import StartupConfigError
from cdt_solidworks.runtime.remote_adapter import RemoteSessionAdapter
from cdt_solidworks.runtime.transport import RemoteSolidWorksTransport, RuntimeTransportError
from cdt_solidworks.server.factory import ServerConfig


ALLOWED_ROOTS_ENV = "CDT_SOLIDWORKS_ALLOWED_ROOTS"
WELDMENT_PROFILE_ROOTS_ENV = "CDT_SOLIDWORKS_WELDMENT_PROFILE_ROOTS"
BOM_TEMPLATE_PATH_ENV = "CDT_SOLIDWORKS_BOM_TEMPLATE_PATH"
BIND_HOST_ENV = "CDT_SOLIDWORKS_BIND_HOST"
PORT_ENV = "CDT_SOLIDWORKS_PORT"
VERSION_ENV = "CDT_SOLIDWORKS_VERSION"
TOPOLOGY_REFERENCE_SECRET_ENV = "CDT_SOLIDWORKS_TOPOLOGY_REFERENCE_SECRET"
RUNTIME_MODE_ENV = "CDT_SOLIDWORKS_RUNTIME_MODE"
RUNTIME_ENDPOINT_ENV = "CDT_SOLIDWORKS_RUNTIME_ENDPOINT"
RUNTIME_TOKEN_ENV = "CDT_SOLIDWORKS_RUNTIME_TOKEN"


def _allowed_roots_from_environ(environ: Mapping[str, str]) -> tuple[str, ...]:
    raw = environ.get(ALLOWED_ROOTS_ENV, "")
    return tuple(item.strip() for item in raw.split(os.pathsep) if item.strip())


def _weldment_profile_roots_from_environ(environ: Mapping[str, str]) -> tuple[str, ...]:
    raw = environ.get(WELDMENT_PROFILE_ROOTS_ENV, "")
    return tuple(item.strip() for item in raw.split(os.pathsep) if item.strip())


def _bom_template_path_from_environ(environ: Mapping[str, str]) -> str | None:
    raw = environ.get(BOM_TEMPLATE_PATH_ENV, "").strip()
    return raw or None


def _bind_from_environ(environ: Mapping[str, str]) -> tuple[str, int]:
    host = environ.get(BIND_HOST_ENV, "127.0.0.1").strip() or "127.0.0.1"
    raw_port = environ.get(PORT_ENV, "8000").strip()
    try:
        port = int(raw_port)
    except ValueError as exc:
        raise StartupConfigError(f"{PORT_ENV} must be an integer port.") from exc
    if not 1 <= port <= 65535:
        raise StartupConfigError(f"{PORT_ENV} must be between 1 and 65535.")
    return host, port


def _topology_reference_secret_from_environ(environ: Mapping[str, str]) -> str:
    secret = environ.get(TOPOLOGY_REFERENCE_SECRET_ENV, "").strip()
    if not secret:
        raise StartupConfigError(f"{TOPOLOGY_REFERENCE_SECRET_ENV} is required.")
    return secret


def _version_from_environ(environ: Mapping[str, str]) -> int | None:
    raw = environ.get(VERSION_ENV, "").strip()
    if not raw:
        return None
    try:
        return int(raw)
    except ValueError as exc:
        raise StartupConfigError(f"{VERSION_ENV} must be a SolidWorks year integer.") from exc


def _shutdown_runtime(
    runtime: IntegratedProviderRuntime,
    *,
    suppress_errors: bool,
) -> None:
    """Release native ownership without masking an active server/startup exception."""

    first_error: Exception | None = None
    try:
        disconnect = runtime.session.disconnect(timeout=30.0)
        if getattr(disconnect, "state", None) is not NativeCallState.SUCCESS:
            failure = getattr(disconnect, "failure", None)
            code = getattr(failure, "code", None) or "disconnect_failed"
            first_error = RuntimeError(f"native shutdown failed: {code}")
    except Exception as exc:
        first_error = exc
    try:
        if getattr(runtime.session, "supports_native_services", True):
            closed = runtime.session.close_dispatcher(timeout=5.0)
            if closed is not True and first_error is None:
                first_error = RuntimeError("native shutdown failed: dispatcher_close_failed")
        # Remote sessions: the dispatcher lifecycle belongs to the workstation host.
    except Exception as exc:
        if first_error is None:
            first_error = exc
    if first_error is not None and not suppress_errors:
        raise first_error


def _runtime_mode_from_environ(environ: Mapping[str, str]) -> str:
    raw = environ.get(RUNTIME_MODE_ENV, "local").strip().lower()
    if raw not in ("local", "remote"):
        raise StartupConfigError(f"{RUNTIME_MODE_ENV} must be 'local' or 'remote'.")
    return raw


def _remote_runtime_config_from_environ(environ: Mapping[str, str]) -> tuple[str, str]:
    endpoint = environ.get(RUNTIME_ENDPOINT_ENV, "").strip()
    token = environ.get(RUNTIME_TOKEN_ENV, "").strip()
    if not endpoint:
        raise StartupConfigError(
            f"{RUNTIME_ENDPOINT_ENV} is required when {RUNTIME_MODE_ENV} is 'remote'."
        )
    if not token:
        raise StartupConfigError(
            f"{RUNTIME_TOKEN_ENV} is required when {RUNTIME_MODE_ENV} is 'remote'."
        )
    return endpoint, token


def _build_remote_session(environ: Mapping[str, str]) -> RemoteSessionAdapter:
    # Bootstrap the W2 remote lifecycle session; fail closed before serving.
    # Pins the workstation session id and the agent generation observed over
    # the transport, so a stale or foreign agent can never serve this provider.
    endpoint, token = _remote_runtime_config_from_environ(environ)
    try:
        transport = RemoteSolidWorksTransport(endpoint, token)
        health = transport.health()
        generation = health.get("generation") if isinstance(health, dict) else None
        identity = transport.call("session_identity")
        session_id = identity.get("session_id") if isinstance(identity, dict) else None
        if not isinstance(generation, str) or not generation:
            raise StartupConfigError("remote runtime health did not report a generation")
        if not isinstance(session_id, str) or not session_id:
            raise StartupConfigError("remote runtime did not report a workstation session id")
        return RemoteSessionAdapter(
            transport,
            workstation_session_id=session_id,
            expected_generation=generation,
        )
    except StartupConfigError:
        raise
    except (RuntimeTransportError, ValueError, TypeError) as exc:
        raise StartupConfigError(f"remote runtime unavailable: {exc}") from exc

def main() -> None:
    """Build the authenticated integrated provider and serve Streamable HTTP."""

    auth = NetworkAuthConfig.from_environ(os.environ)
    runtime_kwargs: dict[str, Any] = {
        "allowed_roots": _allowed_roots_from_environ(os.environ),
        "weldment_profile_roots": _weldment_profile_roots_from_environ(os.environ),
        "drawing_bom_template_path": _bom_template_path_from_environ(os.environ),
        "version": _version_from_environ(os.environ),
        "topology_reference_secret": _topology_reference_secret_from_environ(os.environ),
    }
    if _runtime_mode_from_environ(os.environ) == "remote":
        runtime_kwargs["session"] = _build_remote_session(os.environ)
    runtime = IntegratedProviderRuntime(**runtime_kwargs)
    failed = False
    try:
        app = build_integrated_network_app(
            ServerConfig(network_mode=True, network_auth=auth),
            runtime=runtime,
        )
        host, port = _bind_from_environ(os.environ)
        uvicorn.run(app, host=host, port=port)
    except BaseException:
        failed = True
        raise
    finally:
        _shutdown_runtime(runtime, suppress_errors=failed)


if __name__ == "__main__":
    main()

