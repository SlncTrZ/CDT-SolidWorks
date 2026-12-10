# CDT-SolidWorks — Release and deployment

**CDT package:** `0.1.3` · tag `v.0.1.3` · **separate** API contract `0.1.0`. The exact-tag provider currently advertises **149 MCP tools**. Native acceptance targets **SOLIDWORKS 2024 SP0.1 on Windows** with the required STA/COM session.

[GitHub release](https://github.com/SlncTrZ/CDT-SolidWorks/releases) availability alone does not prove that a native COM deployment is installed or working. Tag `v.0.1.3` exists, but no GitHub Release object exists for it yet (the publish run failed when the tag push raced CI); creating the Release object is a separate release decision.

## Install and connect

1. From a trusted stable checkout and supported Windows environment, run `python -m pip install .` in an isolated environment, then start `cdt-solidworks` using the documented [runtime guide](TOOL_GUIDE.md). No general CAD automation is permitted without verified STA ownership.
2. Configure managed bearer authentication, topology-reference signing secret, issuer/resource URL and explicit allowed file roots. Never publish credentials or put them in release artifacts.
3. Before native work, call `help`, `system_status`, `system_capabilities` and `application_probe`. Check source/runtime contract, signing/token validation and the actual Windows SOLIDWORKS build. A healthy service does not prove a drawing or part has passed rebuild/verification.

## Managed `.227` deployment

The managed service is `cdt-solidworks.service`, running an immutable wheel built from an exact release tag (current release tag `v.0.1.3`; the GitHub Release object for it is still pending) and serving authenticated Streamable HTTP at `http://127.0.0.1:8815/mcp`. The `.227` install currently runs the `v.0.1.2` wheel (commit `aa7ec07`); the `v.0.1.3` wheel is staged for redeploy. Live Gateway routing is OFF since 2026-12-10 10:38 (gateway de-registration only; no provider processes were stopped) — the earlier Gateway-adapter acceptance (149 tools, zero normalized drift) was recorded before the shutdown and is not current state. Service health is separate from native SOLIDWORKS session availability.

## Upgrade and rollback

Use an immutable side-by-side provider install and retain the previous profile, signing/auth material and bridge identity. Execute only safe scratch-document tests, independently verify rebuild state and object readback, and reconcile timeouts before replay. If native, signing or OAuth auth fails, restore the previous managed provider registration; do not overwrite or automatically close a user's dirty document.

The `dist/` wheel in this checkout (`cdt_solidworks-0.1.3-py3-none-any.whl`, built from post-tag HEAD) is a local build, not the tagged-release artifact. The exact-tag `v.0.1.3` wheel is the staged artifact under the managed provider install (`v0.1.3/artifact/`, built from `76848ed`); do not treat the repo `dist/` wheel as the release.

[Tool guide](TOOL_GUIDE.md) · [Specification baseline](SPEC_BASELINE.md) · [Contributor tests](../tests/README.md).
