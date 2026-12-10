"""TDQS metadata regression tests (Phase 2 fix, 2026-12-10).

Every registered tool must carry a Side-effects statement, a Disambiguation
statement, and a correct readOnlyHint annotation, and every parameter must
carry a substantive per-tool description (no template placeholders, no
duplicates). Counts mirror the frozen TDQS rubric (TDQS_ALL6_20261210.md §1).
"""

from __future__ import annotations

import ast
import re
from pathlib import Path

from cdt_solidworks.integration.runtime import IntegratedProviderRuntime
from cdt_solidworks.integration.server import build_integrated_server
from cdt_solidworks.integration.tool_metadata import (
    READ_ONLY_TOOLS,
    TOOL_DISAMBIGUATION,
    TOOL_PARAM_DESCRIPTIONS,
    TOOL_SIDE_EFFECTS,
)
from cdt_solidworks.native.models import ApplicationProbe, NativeCallResult
from cdt_solidworks.platform.observability import SafeObserver
from cdt_solidworks.server.factory import ServerConfig

ROOT = Path(__file__).resolve().parents[2]
_TEMPLATE_RE = re.compile(r"^[A-Z][A-Za-z_ ]+ parameter for [a-z][a-z0-9_]*$")


class _FakeSession:
    # Agent-2 Toolbox registration requires a session with an `api`
    # attribute (native services advertised); no native call is made.
    api = object()

    def __init__(self) -> None:
        self.session_id = "session-1"

    def probe(self, *, version=None, timeout=3.0):
        return NativeCallResult.success(
            ApplicationProbe(
                prog_id="SldWorks.Application",
                registered=True,
                running=True,
                revision="34.0",
                version_year=2026,
            ),
            call_id="probe-1",
            dispatched=True,
        )


class _FakeService:
    pass


class _FakeSketchService(_FakeService):
    service = object()


class _FakePartFeatureService(_FakeService):
    service = object()


def _build_server():
    runtime = IntegratedProviderRuntime(
        allowed_roots=("/tmp",),
        session=_FakeSession(),
        document_service=_FakeService(),
        cad_service=_FakeService(),
        sketch_service=_FakeSketchService(),
        part_feature_service=_FakePartFeatureService(),
        body_service=_FakeService(),
        surface_service=_FakeService(),
        sheetmetal_service=_FakeService(),
        weldment_service=_FakeService(),
        assembly_service=_FakeService(),
        configuration_service=_FakeService(),
        drawing_service=_FakeService(),
        export_service=_FakeService(),
        import_service=_FakeService(),
        evaluation_service=_FakeService(),
        observer=SafeObserver(),
    )
    return build_integrated_server(ServerConfig(network_mode=False), runtime=runtime)


def _registered_tools():
    server = _build_server()
    return {tool.name: tool for tool in server._tool_manager.list_tools()}


def _ast_census():
    tools = {}
    for path in sorted((ROOT / "src").rglob("*.py")):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                continue
            for dec in node.decorator_list:
                if not isinstance(dec, ast.Call):
                    continue
                func = dec.func
                name = (
                    func.attr
                    if isinstance(func, ast.Attribute)
                    else (func.id if isinstance(func, ast.Name) else "")
                )
                if name != "tool":
                    continue
                registered = node.name
                for kw in dec.keywords:
                    if kw.arg == "name" and isinstance(kw.value, ast.Constant):
                        registered = kw.value.value
                params = [
                    arg.arg for arg in node.args.args if arg.arg not in ("self", "cls")
                ]
                tools[registered] = params
    return tools


def test_tool_count_is_150() -> None:
    assert len(_registered_tools()) == 150


def test_every_tool_has_side_effects_disambiguation_and_annotation() -> None:
    tools = _registered_tools()
    assert len(tools) == 150
    assert set(tools) == set(TOOL_SIDE_EFFECTS) == set(TOOL_DISAMBIGUATION)
    assert len(READ_ONLY_TOOLS) == 40
    for name, tool in sorted(tools.items()):
        assert "\nSide-effects:" in tool.description, name
        assert "\nDisambiguation:" in tool.description, name
        assert tool.annotations is not None, name
        assert tool.annotations.read_only_hint is (name in READ_ONLY_TOOLS), name


def test_param_descriptions_substantive_unique_and_complete() -> None:
    tools = _registered_tools()
    seen: dict[str, tuple[str, str]] = {}
    total = 0
    for name, tool in sorted(tools.items()):
        props = tool.parameters.get("properties", {})
        for param, schema in sorted(props.items()):
            total += 1
            desc = schema.get("description", "")
            assert len(desc) >= 20, (name, param)
            assert not _TEMPLATE_RE.match(desc), (name, param, desc)
            assert (name, param) in TOOL_PARAM_DESCRIPTIONS, (name, param)
            assert desc == TOOL_PARAM_DESCRIPTIONS[(name, param)], (name, param)
            assert desc not in seen, (name, param, seen.get(desc))
            seen[desc] = (name, param)
    assert total == 622
    assert len(seen) == 622


def test_metadata_tables_match_ast_census() -> None:
    census = _ast_census()
    assert len(census) == 150
    assert set(census) == set(TOOL_SIDE_EFFECTS) == set(TOOL_DISAMBIGUATION)
    assert READ_ONLY_TOOLS <= set(census)
    census_params = {(tool, param) for tool, params in census.items() for param in params}
    assert len(census_params) == 622
    assert set(TOOL_PARAM_DESCRIPTIONS) == census_params


def test_docs_gate3_fixes() -> None:
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    assert '"uvx"' not in readme
    assert '"command": "cdt-solidworks"' in readme
    release = (ROOT / "docs" / "RELEASE_AND_DEPLOYMENT.md").read_text(encoding="utf-8")
    assert "live Gateway routing is active" not in release
    assert "Live Gateway routing is OFF" in release
    assert "GitHub Release object" in release
    changelog = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
    section_012 = changelog.split("## [0.1.2]")[1].split("## [0.1.1]")[0]
    assert "Grade A" not in section_012
    guide = (ROOT / "docs" / "TOOL_GUIDE.md").read_text(encoding="utf-8")
    packaged = (
        ROOT / "src" / "cdt_solidworks" / "platform" / "PROVIDER_GUIDE.md"
    ).read_text(encoding="utf-8")
    assert guide == packaged
    assert "## Tiered workflow" in guide
    assert "## Naming exceptions" in guide
    for name in ("help", "export_document", "import_document"):
        assert f"`{name}`" in guide
