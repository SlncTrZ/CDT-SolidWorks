# Changelog — CDT-SolidWorks

## [Unreleased]

- P4 discovery tool: new read-only `system_tool_catalog` tool lists and searches the served catalog (150 tools) with `query` / `domain` / `read_only` / `limit` filters; the tiered workflow in the tool guide now starts from it. Tool count is 149 → 150 and read-only tools 39 → 40.
- TDQS Phase 2 (SolidWorks): every tool description gains a `Side-effects:` statement and a correct `readOnlyHint` annotation; template-fallback parameter descriptions are replaced with substantive per-tool descriptions (618/618, 0 placeholders/duplicates); the 5 near-duplicate tool clusters gain `Disambiguation:` contrast lines; the tiered discover → probe → read → mutate workflow and the `help` / `export_document` / `import_document` naming exceptions are documented in the tool guide.
- Docs: README quickstart no longer uses `uvx` (the package is not on PyPI — install from source, then run the `cdt-solidworks` console script); `RELEASE_AND_DEPLOYMENT.md` corrects the live Gateway routing claim (live OFF since 2026-12-10) and records that the `v.0.1.3` GitHub Release object is still pending (tag exists).
- Release decision items (not done here): create the GitHub Release object for tag `v.0.1.3`; decide whether to publish the package to PyPI; the discovery/catalog tool for the tool-count pillar is built in this change (see the `system_tool_catalog` entry above).

- Fix `python -m cdt_solidworks.cli` dead start path: add the missing `__main__` guard (both start scripts call this entrypoint) + regression test.
- Lint: ruff gate in CI (`E9` + `F` only); fix 11 findings (unused imports, dead assignment).
- Coverage: `--cov` gate at 70% in CI (Linux job; measured 71% on Linux).
- Deps: lock drift fix, cryptography 50.0.1 -> 50.0.2 (both platforms).
- Docs: add CONTRIBUTING.md and SECURITY.md; ignore `/.venv/` and `/.ruff_cache/` at repo root.
- CI: remove dead one-time `baseline-cleanup.yml` workflow (its trigger condition can no longer fire).

## [0.1.3] — 2026-12-10

- Wire W2 remote runtime (commit aa7ec07): CLI/env remote mode (`CDT_SOLIDWORKS_RUNTIME_MODE=local|remote`, endpoint + token, fail-closed bootstrap pinning workstation session id and agent generation) and workstation agent entry point with `cdt-solidworks-agent` console script.
- API contract remains `0.1.0`; 149 tools unchanged. No native feature or tool registration was changed by this release.

## [0.1.2] — 2026-10-23

- Add OSI-approved MIT License and update repository package metadata.
- Implement dynamic parameter descriptions across all 149 tools (name-based lookup with a template fallback for uncovered parameters; the fallback covered 65% of parameters — replaced by per-tool descriptions in Unreleased below).
- Add ready-to-install MCP client quickstart configurations (Claude Desktop & Cursor) in README.

## [0.1.1] — 2026-10-10

- Documentation maintenance: current stable package 0.1.1 (tag `v.0.1.1`), user-facing installation/release guide and credential-safe rollback instructions.
- API contract remains `0.1.0`. No native feature or tool registration was changed by this release.
- Source release publication is separate from installed provider state and workstation-native verification.

## [0.1.0] — 2026-10-10

- Initial stable CDT product version under the `v.0.x.x` tag policy. Older benchmark, upstream and R&D evidence retains its original source identity.
