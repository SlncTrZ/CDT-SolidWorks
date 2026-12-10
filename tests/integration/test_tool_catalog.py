"""Served-surface tests for the P4 discovery tool ``system_tool_catalog``.

Same in-process harness as ``test_tdqs_metadata.py`` (fake session with an
``api`` attribute so the Toolbox tools register; stub services so the native
lanes register without a SOLIDWORKS session). Calls go through ``tool.fn``,
the same path ``test_composition.py`` uses.
"""

from __future__ import annotations

from cdt_solidworks.integration.runtime import IntegratedProviderRuntime
from cdt_solidworks.integration.server import build_integrated_server
from cdt_solidworks.native.models import ApplicationProbe, NativeCallResult
from cdt_solidworks.platform.observability import SafeObserver
from cdt_solidworks.server.factory import ServerConfig


class _FakeSession:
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


def _catalog_fn():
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
    server = build_integrated_server(ServerConfig(network_mode=False), runtime=runtime)
    tools = {tool.name: tool for tool in server._tool_manager.list_tools()}
    return tools["system_tool_catalog"].fn, tools


def test_catalog_lists_all_150_tools() -> None:
    catalog, tools = _catalog_fn()
    result = catalog(limit=150)
    assert result["total"] == 150
    assert result["returned"] == 150
    names = [entry["name"] for entry in result["tools"]]
    assert names == sorted(names)
    assert set(names) == set(tools)
    entry = next(item for item in result["tools"] if item["name"] == "system_tool_catalog")
    assert entry["domain"] == "system"
    assert entry["read_only"] is True
    assert entry["parameters"] == ["domain", "limit", "query", "read_only"]
    assert entry["summary"]
    assert "part" in result["domains"] and "system" in result["domains"]


def test_catalog_query_filters_by_substring() -> None:
    catalog, _ = _catalog_fn()
    result = catalog(query="SKETCH")
    assert 0 < result["total"] < 150
    assert result["returned"] == result["total"]
    assert "sketch_get" in {entry["name"] for entry in result["tools"]}
    exact = catalog(query="system_tool_catalog")
    assert exact["total"] == 1
    assert exact["tools"][0]["name"] == "system_tool_catalog"


def test_catalog_domain_filter_is_case_insensitive() -> None:
    catalog, _ = _catalog_fn()
    lower = catalog(domain="part", limit=150)
    upper = catalog(domain="PART", limit=150)
    assert lower["total"] == upper["total"] > 0
    assert all(entry["name"].startswith("part_") for entry in lower["tools"])
    assert all(entry["domain"] == "part" for entry in lower["tools"])


def test_catalog_read_only_filter_counts() -> None:
    catalog, _ = _catalog_fn()
    readonly = catalog(read_only=True, limit=150)
    assert readonly["total"] == 40
    assert all(entry["read_only"] is True for entry in readonly["tools"])
    mutating = catalog(read_only=False, limit=150)
    assert mutating["total"] == 110
    assert all(entry["read_only"] is False for entry in mutating["tools"])


def test_catalog_limit_and_no_match() -> None:
    catalog, _ = _catalog_fn()
    assert catalog(limit=2)["returned"] == 2
    assert catalog(limit=2)["total"] == 150
    assert catalog(limit=999)["returned"] == 150
    empty = catalog(query="zzz_no_such_tool")
    assert empty == {"total": 0, "returned": 0, "domains": [], "tools": []}


def test_catalog_entries_match_served_schema() -> None:
    catalog, tools = _catalog_fn()
    result = catalog(limit=150)
    by_name = {entry["name"]: entry for entry in result["tools"]}
    for name in ("document_open", "help", "part_cut_extrude"):
        entry = by_name[name]
        assert set(entry) == {"name", "domain", "read_only", "summary", "parameters"}
        served = tools[name]
        assert entry["parameters"] == sorted(served.parameters["properties"])
        assert entry["read_only"] is served.annotations.read_only_hint
        assert entry["summary"] == served.description.split("\n", 1)[0]
