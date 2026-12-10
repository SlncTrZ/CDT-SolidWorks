# Contributing — CDT-SolidWorks

## Ground rules

- Contract first: 149 tools, closed schemas (`additionalProperties=false`), typed errors with `call_id` + `state`. Do not add a tool without a description and a test.
- Fail closed: missing auth/config, unknown session identity, or an unresolvable path must refuse, never guess or silently continue.
- No secrets in code, tests, or docs. Credentials come from the environment or deployment-managed files only.
- No new native/COM surface without Windows acceptance evidence (`scripts/run_native_windows_gate.ps1`).

## Workflow

- Python 3.12; install the locked environment: `pip install --require-hashes --only-binary=:all: --no-deps -r requirements/release-py312-linux-x86_64.lock` (Windows: `...-windows-amd64.lock`).
- Run `python -m pytest -q` (Linux; native tests skip without Windows + SOLIDWORKS) and `python -m ruff check` before pushing.
- Version/tag discipline: package version in `pyproject.toml` must equal `PROVIDER_VERSION` in `src/cdt_solidworks/platform/identity.py`; releases are tagged `v.<version>` and only publish when exact-source CI passes for that commit.
- Keep `docs/TOOL_GUIDE.md` byte-identical to `src/cdt_solidworks/platform/PROVIDER_GUIDE.md` (the release provenance build enforces this).
- Changelog: add entries under `## [Unreleased]`; the release bump moves them to a versioned section.

## Release

- Bump version + CHANGELOG, commit, push, tag `v.<version>`, then rebuild the wheel and regenerate provenance (`python scripts/release_provenance.py build --manifest dist/release-provenance.json` + `verify`) and stage the wheel + `RELEASE_PROVENANCE.txt` under the matching `v<version>/artifact/` deploy directory. Never redeploy the running service as part of a source release without an explicit owner order.
