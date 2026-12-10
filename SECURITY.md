# Security — CDT-SolidWorks

## Reporting a vulnerability

Report suspected vulnerabilities privately to the repository owner (SlncTrZ) via a GitHub Security Advisory on this repository. Do not open a public issue for a vulnerability, and do not include secrets, tokens, or production credentials in any report.

## What is protected

- Bearer-token auth is fail-closed: network mode refuses to serve without a bearer token, issuer URL, and resource URL; topology references require a signing secret; file paths are constrained to configured allowed roots and must be absolute.
- Tokens/secrets are never logged (`repr=False`, Bearer redaction) and must never be committed (see `.gitignore`: `.env`, `*.secret`, `*.pem`, `*.key`).
- The remote workstation agent binds loopback by default; `--allow-remote-bind` is opt-in and not recommended.

## Known weakness: fixed fallback defaults in start scripts

`scripts/start_service.sh` and `scripts/start_service.bat` fall back to fixed default values for `CDT_SOLIDWORKS_TOPOLOGY_REFERENCE_SECRET` and `SOLIDWORKS_MCP_TOKEN` when the environment provides none. The defaults are stable across restarts by design (so a registered gateway token does not break), but anyone who can read the repository knows them. For any real deployment, always set both variables from deployment-managed secrets and never rely on the defaults. Rotating them requires updating the registered gateway token at the same time.

## Dependencies

Release dependencies are hash-pinned in `requirements/release-py312-*.lock`. There is no automated vulnerability scanning in CI yet; dependency bumps must record the resolver evidence (pinned version + SHA-256).
